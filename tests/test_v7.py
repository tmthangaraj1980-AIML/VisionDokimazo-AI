import json
from dataclasses import replace
from pathlib import Path
from urllib.error import HTTPError
import pytest
from generators import GENERATORS
from validation.validator import validate
from evaluation.evaluator import answer_matches
from evaluation.metrics import summarize
from app.reliability import Runner

@pytest.mark.parametrize('cls',GENERATORS)
@pytest.mark.parametrize('level',['easy','medium','hard'])
def test_question_and_metadata(cls,level,tmp_path):
    t=cls(142,level).generate(tmp_path)
    assert validate(replace(t,metadata={}),tmp_path)
    assert not validate(replace(t,question='Unrelated question'),tmp_path)
    assert not validate(replace(t,answer='wrong'),tmp_path)

@pytest.mark.parametrize('response,expected,correct', [('14 moves','14',True),('Answer: 14','14',True),('14.0','14',True),('**E**','E',True),('(1, 3)','1,3',True),('14 or 18','14',False),('not 14','14',False),('14.5','14',False)])
def test_match(response,expected,correct):assert answer_matches(response,expected)==correct

def test_metrics():
    assert summarize([{'status':'ok','correct':True},{'status':'error','correct':''}])['accuracy_all']==.5

def test_resume(monkeypatch,tmp_path):
    import app.reliability as mod
    class Stub:
        finish_reason='STOP'
        def predict(self,*a):return '14'
    def blocked(*a):raise HTTPError('https://example.invalid',429,'limit',{},None)
    r=Runner(tmp_path,tmp_path/'runs');r.plan=[('gemini:test',dict(id='x',category='maze',difficulty='expert',answer='14',image='x.png',question='q'))];r.config={'tokens':2048,'delay':0};r.job=dict(state='running',done=0,total=1,run_id='test')
    monkeypatch.setattr(mod,'adapter',blocked);r.work();assert r.job['state']=='paused' and len(r.rows)==1
    monkeypatch.setattr(mod,'adapter',lambda *a:Stub());r.job['state']='running';r.work();assert r.job['done']==1 and len(r.rows)==1 and r.rows[0]['attempts']==2 and r.rows[0]['correct']

def test_corrupt_history(tmp_path):
    (tmp_path/'bad.json').write_text('{');assert Runner(tmp_path,tmp_path).job['state']=='idle'

def test_api():
    pytest.importorskip('fastapi')
    from app.main import health,catalog,task_image,factory,FactoryRequest
    assert health()['version']=='Final';c=catalog();assert len(c['originals'])==192 and len(c['variants'])==192
    assert Path(task_image(c['originals'][0]['id']).path).is_file()
    d=factory(FactoryRequest(category='chart',difficulty='hard',seed=4242))
    assert d['valid'] and d['decoded']==d['answer'] and d['counterfactual']['valid'] and d['counterfactual']['answer']!=d['answer']
