from models import gateway
from pathlib import Path

def test_discovery(monkeypatch):
    monkeypatch.setattr(gateway,'request',lambda p:{'data':[{'id':'vision','architecture':{'input_modalities':['image'],'output_modalities':['text']}},{'id':'text','architecture':{'input_modalities':['text'],'output_modalities':['text']}}]})
    assert [m['id'] for m in gateway.discover()]==['vision']
def test_payload(monkeypatch,tmp_path):
    p=tmp_path/'a.png';p.write_bytes(b'abc')
    def fake(path,payload):
        assert path=='/chat/completions' and payload['model']=='vision'
        assert payload['messages'][0]['content'][1]['image_url']['url'].endswith('YWJj')
        return {'choices':[{'message':{'content':'12'}}]}
    monkeypatch.setattr(gateway,'request',fake)
    assert gateway.Gateway('vision').predict(p,'question')=='12'
