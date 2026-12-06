from models import providers
import json

def test_discovery_isolated(monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY','fake');monkeypatch.setenv('GEMINI_FREE_TIER_CONFIRMED','1');monkeypatch.setenv('OPENROUTER_API_KEY','fake');monkeypatch.setenv('OPENROUTER_ENABLED','1')
    monkeypatch.setattr(providers,'discover',lambda: (_ for _ in ()).throw(RuntimeError()))
    monkeypatch.setattr(providers,'google_models',lambda:['gemini-3.5-flash-lite','gemini-3.5-flash'])
    models,warnings=providers.available();assert len(models)==2 and warnings

def test_paid_blocked(monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY','fake');monkeypatch.setenv('OPENROUTER_ENABLED','1');monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    monkeypatch.setattr(providers,'discover',lambda:[{'id':'paid','pricing':{'prompt':'0','completion':'0'}},{'id':'vision:free','pricing':{'prompt':'0','completion':'0'}}])
    assert [m['id'] for m in providers.available()[0]]==['vision:free']

def test_google_payload(monkeypatch,tmp_path):
    monkeypatch.setenv('GEMINI_API_KEY','fake');monkeypatch.setenv('GEMINI_FREE_TIER_CONFIRMED','1');p=tmp_path/'x.png';p.write_bytes(b'abc')
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self):return json.dumps({'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'hidden','thought':True},{'text':'3'}]}}]}).encode()
    def fake(req,timeout):
        assert json.loads(req.data)['generationConfig']['maxOutputTokens']==2048
        return Response()
    monkeypatch.setattr(providers.urllib.request,'urlopen',fake)
    assert providers.adapter('gemini:gemini-2.5-flash-lite',2048).predict(p,'Count')=='3'


def test_dynamic_discovery(monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY','fake')
    import io
    def fake(req,timeout):
        assert req.get_header('X-goog-api-key')=='fake'
        return io.BytesIO(json.dumps({'models':[{'name':'models/'+n,'supportedGenerationMethods':['generateContent']} for n in ['gemini-3.5-flash-lite','gemini-3.5-flash-image','gemini-3.5-flash-tts','gemini-3.5-flash-preview','lyria-3']]}).encode())
    monkeypatch.setattr(providers.urllib.request,'urlopen',fake)
    assert providers.google_models()==['gemini-3.5-flash-lite']
