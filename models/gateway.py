import os,json,urllib.request,base64
from pathlib import Path
from models.vision_adapter import VisionModel
BASE='https://openrouter.ai/api/v1'
def request(path,payload=None):
    req=urllib.request.Request(BASE+path,data=None if payload is None else json.dumps(payload).encode(),headers={'Authorization':'Bearer '+os.environ['OPENROUTER_API_KEY'],'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=90) as r:return json.load(r)
def discover():
    return [{'id':m['id'],'pricing':m.get('pricing',{})} for m in request('/models')['data'] if 'image' in m.get('architecture',{}).get('input_modalities',[]) and 'text' in m.get('architecture',{}).get('output_modalities',[])]
class Gateway(VisionModel):
    def __init__(self,model,max_tokens=2048):self.model=model;self.max_tokens=max_tokens;self.finish_reason=""
    def predict(self,image,question):
        data=request('/chat/completions',{'model':self.model,'messages':[{'role':'user','content':[{'type':'text','text':question+' Reply with only the answer.'},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(Path(image).read_bytes()).decode()}}]}],'max_tokens':self.max_tokens,'temperature':0})
        choice=data['choices'][0];self.finish_reason=choice.get('finish_reason','');return choice['message'].get('content') or ''


def is_free(model):
    pricing=model.get('pricing',{})
    try:
        return all(k in pricing for k in ('prompt','completion')) and all(float(v)==0 for v in pricing.values() if v is not None) and all(v is not None for v in pricing.values())
    except (ValueError,TypeError):return False
