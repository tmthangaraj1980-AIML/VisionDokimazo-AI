from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import json,csv
app=FastAPI(title='VisionDokimazo AI')
BASE=Path(__file__).resolve().parents[1]; ROOT=BASE/'warehouse_dataset'
app.mount('/images',StaticFiles(directory=ROOT/'images'),name='images')
app.mount('/static',StaticFiles(directory=BASE/'frontend'),name='static')
@app.get('/')
def home(): return FileResponse(BASE/'frontend/guided.html')
@app.get('/lab')
def lab(): return FileResponse(BASE/'frontend/index.html')
@app.get('/api/live-results')
def live_results():
    d=BASE/'results'/'live';f=d/'LIVE_RESULTS.md'
    parts=sorted(d.glob('RESULTS_*.md')) if d.exists() else []
    return {'latest':f.read_text(encoding='utf-8') if f.exists() else '','saved':[{'name':x.name,'text':x.read_text(encoding='utf-8')} for x in parts]}
@app.get('/health')
def health():return {'status':'ok','version':'Final'}
def read(name):return json.loads((ROOT/name).read_text())
@app.get('/tasks')
def tasks(category:str|None=None,limit:int=20):
    if not 1<=limit<=500:raise HTTPException(400,'limit must be 1–500')
    return [{k:v for k,v in t.items() if k not in ('answer','metadata')} for t in read('tasks.json') if category is None or t['category']==category][:limit]
@app.get('/api/catalog')
def catalog():return {'originals':read('tasks.json'),'variants':read('variants.json')}
@app.get('/api/task-image/{task_id}')
def task_image(task_id:str):
    t=next((t for t in read('tasks.json')+read('variants.json') if t['id']==task_id),None)
    if t is None:raise HTTPException(404,'Unknown task')
    path=(ROOT/t['image'].replace('\\','/')).resolve()
    if not path.is_relative_to((ROOT/'images').resolve()) or not path.is_file():raise HTTPException(404,'Image unavailable')
    return FileResponse(path,media_type='image/png',headers={'Cache-Control':'no-store'})
@app.get('/api/results')
def results():
    return runner.rows
@app.get('/api/export/{kind}')
def export(kind:str):
    paths={'tasks':ROOT/'tasks.json','variants':ROOT/'variants.json','results':runner.folder/(runner.job.get('run_id','none')+'.csv')}
    if kind not in paths or not paths[kind].exists():raise HTTPException(404,'Export unavailable')
    return FileResponse(paths[kind],filename=paths[kind].name)

from dotenv import load_dotenv
from evaluation.evaluator import evaluate,save
from evaluation.metrics import summarize
from threading import Lock,Thread
from collections import defaultdict
import os
load_dotenv(BASE/'.env')
lock=Lock(); job={'state':'idle','done':0,'total':0}
@app.get('/api/benchmark/status')
def benchmark_status():return {**runner.job,'delay':runner.config.get('delay'),'mode':runner.config.get('mode','batch'),'configured':bool(os.getenv('OPENROUTER_API_KEY','').strip() or os.getenv('GEMINI_API_KEY','').strip()),'version':'Final'}

from models.gateway import Gateway,discover,is_free
from pydantic import BaseModel,Field
from core.task import Task
from validation.validator import validate
from urllib.error import HTTPError
from models.providers import available
@app.get('/api/gateway/models')
def gateway_models():
    models,warnings=available()
    return {'models':models,'warnings':warnings}

from app.reliability import Runner
runner=Runner(ROOT,BASE/'results/experiments')
class MultiRun(BaseModel):
    models:list[str]=Field(min_length=1,max_length=6)
    per_group:int=Field(default=1,ge=1,le=12)
    paired:bool=False
    free_only:bool=True
    task_id:str|None=None
    category:str=''
    difficulty:str=''
    tokens:int=Field(default=2048,ge=256,le=4096)
    delay:float=Field(default=5,ge=1,le=120)
@app.post('/api/gateway/run')
def gateway_run(config:MultiRun):
    allowed={m['id'] for m in gateway_models()['models'] if m.get('conditional_free') or is_free(m)};ids=list(dict.fromkeys(config.models))
    if not set(ids)<=allowed:raise HTTPException(400,'Select discovered free vision models')
    originals=read('tasks.json');variants=read('variants.json');groups=defaultdict(list)
    for t in originals:
        if (not config.category or t['category']==config.category) and (not config.difficulty or t['difficulty']==config.difficulty):groups[t['category'],t['difficulty']].append(t)
    selected=[t for g in groups.values() for t in g[:config.per_group]] if not config.task_id else [t for t in originals+variants if t['id']==config.task_id]
    if config.paired:
        keys={t['id'] for t in selected};selected += [t for t in variants if t['id'].removesuffix('-'+t['variant']) in keys]
    if not config.free_only:raise HTTPException(400,'Guarded mode required')
    if len(selected)*len(ids)>100:raise HTTPException(400,'Maximum 100 planned calls per run; reduce selection')
    if not selected or not all(validate(Task(**t),ROOT) for t in selected):raise HTTPException(422,'No valid tasks selected')
    selected=[{**t,'validation_status':'PASS','mode':'batch'} for t in selected]
    try:runner.start([(m,t) for t in selected for m in ids],config.model_dump())
    except ValueError as e:raise HTTPException(409,str(e))
    return runner.job
@app.post('/api/gateway/stop')
def stop_run():runner.stop.set();return runner.job
@app.post('/api/gateway/resume')
def resume_run():
    allowed={m['id'] for m in gateway_models()['models'] if m.get('conditional_free') or is_free(m)}
    if not set(runner.job.get('models',[]))<=allowed:raise HTTPException(400,'Model no longer free or available')
    try:runner.resume()
    except ValueError as e:raise HTTPException(409,str(e))
    return runner.job
@app.get('/api/history')
def history():return [p.stem for p in sorted(runner.folder.glob('*.csv'),reverse=True)]
@app.get('/api/history/{run_id}')
def history_export(run_id:str):
    import re
    if not re.fullmatch('[a-f0-9]{32}',run_id):raise HTTPException(404)
    p=runner.folder/(run_id+'.csv')
    if not p.exists():raise HTTPException(404)
    return FileResponse(p,filename=p.name)

from app.factory import generate_proof
class FactoryRequest(BaseModel):
    category:str
    difficulty:str
    seed:int=Field(ge=0,le=1000000)
@app.post('/api/factory')
def factory(config:FactoryRequest):
    try:return generate_proof(config.category,config.difficulty,config.seed)
    except ValueError as e:raise HTTPException(400,str(e))

from app.evidence import build as build_evidence,doc_path,live_path
@app.get('/api/evidence')
def evidence():return build_evidence(BASE,runner.folder)
@app.get('/api/file/{group}/{name}')
def evidence_file(group:str,name:str):
    p=doc_path(BASE,name) if group=='docs' else live_path(BASE,name) if group=='live' else None
    if not p:raise HTTPException(404,'File unavailable')
    return FileResponse(p,filename=p.name)

from app.single import prepare as prepare_single,SingleError
class SingleRequest(BaseModel):
    category:str
    difficulty:str
    seed:int=Field(ge=0,le=1000000)
    model:str
    original_sha256:str
    counterfactual_sha256:str
    tokens:int=Field(default=2048,ge=256,le=4096)
@app.post('/api/single/test')
def single_test(config:SingleRequest):
    allowed={m['id'] for m in gateway_models()['models'] if m.get('conditional_free') or is_free(m)}
    if config.model not in allowed:raise HTTPException(400,'Select a discovered free vision model')
    try:tasks,record=prepare_single(BASE,config.category,config.difficulty,config.seed,config.original_sha256,config.counterfactual_sha256)
    except SingleError as e:raise HTTPException(e.status,{'message':e.message,**e.detail})
    cfg={'models':[config.model],'tokens':config.tokens,'delay':2,'mode':'single','paired':True,'free_only':True,'category':config.category,'difficulty':config.difficulty,'seed':config.seed}
    try:runner.start([(config.model,t) for t in tasks],cfg)
    except ValueError as e:raise HTTPException(409,str(e))
    return {**runner.job,'single':{k:record[k] for k in ('key','category','difficulty','seed','validation')}}
@app.get('/api/history/{run_id}/json')
def history_json(run_id:str):
    import re
    if not re.fullmatch('[a-f0-9]{32}',run_id):raise HTTPException(404)
    p=runner.folder/(run_id+'.json')
    if not p.exists():raise HTTPException(404)
    d=json.loads(p.read_text())
    from starlette.responses import JSONResponse
    return JSONResponse({'experiment_id':run_id,'job':d.get('job'),'config':d.get('config'),'rows':d.get('rows')},headers={'Content-Disposition':f'attachment; filename="{run_id}.json"'})
