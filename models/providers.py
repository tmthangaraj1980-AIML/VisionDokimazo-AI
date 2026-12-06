import os,json,base64,urllib.request,re
from pathlib import Path
from models.gateway import Gateway,discover,is_free

# ListModels exposes generation methods, not reliable image input or billing entitlement.
# Restrict to general-purpose Gemini Flash/Pro families; live image probe is required.
BASE='https://generativelanguage.googleapis.com/v1beta/models'
class GuardError(ValueError):
    """Raised when a billing/safety guard blocks a call; the runner pauses instead of recording an error row."""
def google_models():
    from urllib.parse import urlencode
    models=[]; token=None; seen=set()
    while True:
        params={'pageSize':100}
        if token:params['pageToken']=token
        req=urllib.request.Request(BASE+'?'+urlencode(params),headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']})
        with urllib.request.urlopen(req,timeout=20) as r:data=json.load(r)
        for m in data.get('models',[]):
            name=m.get('name','').removeprefix('models/')
            if not re.fullmatch(r'gemini-\d+(?:\.\d+)?-(?:flash-lite|flash|pro)(?:-[a-z0-9.-]+)?',name):continue
            if any(x in name for x in ('audio','tts','image','live','robot','embedding','computer-use','preview','experimental','exp-')):continue
            if 'generateContent' not in m.get('supportedGenerationMethods',[]):continue
            if name not in models:models.append(name)
        token=data.get('nextPageToken')
        if not token:break
        if token in seen:raise ValueError('Repeated model page token')
        seen.add(token)
    return sorted(models,reverse=True)

def available():
    models=[]; warnings=[]
    if os.getenv('GEMINI_API_KEY','').strip():
        if os.getenv('GEMINI_FREE_TIER_CONFIRMED')=='1':
            try:models.extend({'id':'gemini:'+m,'provider':'gemini','pricing':{},'conditional_free':True} for m in google_models())
            except Exception as e:warnings.append('Gemini model discovery failed: '+type(e).__name__)
            if not models:warnings.append('No eligible Gemini models discovered')
        else:warnings.append('Gemini: confirm unbilled free-tier project in .env before use')
    if os.getenv('OPENROUTER_API_KEY','').strip() and os.getenv('OPENROUTER_ENABLED','0')=='1':
        try:models.extend({**m,'provider':'openrouter'} for m in discover() if is_free(m) and m['id'].endswith(':free'))
        except Exception:warnings.append('OpenRouter discovery unavailable; Gemini can still run')
    return models,warnings

class GoogleVision:
    def __init__(self,model,max_tokens=2048):
        if not re.fullmatch(r'gemini-[a-z0-9.-]+',model) or os.getenv('GEMINI_FREE_TIER_CONFIRMED')!='1':raise GuardError('Gemini free-tier confirmation required')
        self.model=model;self.max_tokens=max_tokens;self.finish_reason=''
    def predict(self,image,question):
        payload={'contents':[{'parts':[{'text':question+' Reply with only the answer.'},{'inline_data':{'mime_type':'image/png','data':base64.b64encode(Path(image).read_bytes()).decode()}}]}],'generationConfig':{'temperature':0,'maxOutputTokens':self.max_tokens}}
        req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/'+self.model+':generateContent',json.dumps(payload).encode(),{'x-goog-api-key':os.environ['GEMINI_API_KEY'],'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=90) as r:data=json.load(r)
        c=(data.get('candidates') or [{}])[0];reason=c.get('finishReason','');self.finish_reason='length' if reason=='MAX_TOKENS' else reason
        return ''.join(p.get('text','') for p in c.get('content',{}).get('parts',[]) if not p.get('thought'))

def adapter(mid,tokens):
    if mid.startswith('gemini:'):return GoogleVision(mid.split(':',1)[1],tokens)
    if os.getenv('OPENROUTER_ENABLED','0')!='1' or not mid.endswith(':free'):raise GuardError('Non-free OpenRouter model blocked')
    return Gateway(mid,max_tokens=tokens)
