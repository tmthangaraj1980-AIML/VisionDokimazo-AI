import re,time,csv,json
from urllib.error import HTTPError
from pathlib import Path
from datetime import datetime,timezone

UNITS=r'(?:moves?|steps?|objects?|units?|packages?|cells?|boxes|items?)'
def normalize(s):return re.sub(r'\s+',' ',str(s).strip().lower().rstrip('.'))
def clean_response(response):
    """Whole-response cleanup only: formatting, an explicit 'answer:' label, nothing more."""
    r=str(response).strip().lower().replace('**','').replace('`','').replace('\u2212','-').replace('\u2013','-')
    lines=[x.strip() for x in r.splitlines() if x.strip()]
    labelled=[m[1] for x in lines if (m:=re.fullmatch(r'(?:the\s+)?(?:final\s+)?answer(?:\s+is)?\s*[:\-]?\s*(.+)',x))]
    if len(lines)>1:
        if not labelled:return None
        r=labelled[-1]
    elif labelled:r=labelled[0]
    return re.sub(r'\s+',' ',r).strip().rstrip('.').strip()
def answer_matches(response,expected):
    """Conservative whole-response normalization; never search for the expected answer in prose.
    Accepts formatting (markdown, case, trailing period), an explicit answer label,
    Unicode minus, simple unit words after numbers, and 'row R, column C'."""
    r=clean_response(response)
    if r is None or not r:return False
    e=str(expected).strip().lower()
    if normalize(r)==normalize(e):return True
    if re.fullmatch(r'-?\d+',e):
        m=re.fullmatch(rf'(-?\d+(?:\.0+)?)\s*{UNITS}?',r)
        return bool(m and float(m[1])==int(e))
    if re.fullmatch(r'\d+,\d+',e):
        m=re.fullmatch(r'row\s*(\d+)\s*,?\s*(?:and\s*)?col(?:umn)?\s*(\d+)',r) or re.fullmatch(r'[(\[]?\s*(\d+)\s*,\s*(\d+)\s*[)\]]?',r)
        return bool(m and f'{m[1]},{m[2]}'==e)
    if re.fullmatch(r'[a-z]+',e):
        m=re.fullmatch(r'(?:the\s+)?([a-z]+)(?:\s+packages?)?',r.strip('()[] '))
        return bool(m and m[1]==e)
    if re.fullmatch(r'[a-g]',e):return r.rstrip(')')==e
    return False

def evaluate(tasks,root,model):
    rows=[]
    for t in tasks:
        start=time.monotonic();error='';response=''
        try:response=model.predict(Path(root)/t['image'],t['question']);status='ok' if response.strip() else 'invalid'
        except HTTPError as e:status='error';error=f'HTTP {e.code}'
        except Exception as e:status='error';error=type(e).__name__
        rows.append(dict(id=t['id'],category=t['category'],difficulty=t['difficulty'],variant=t.get('variant','original'),answer=t['answer'],response=response,status=status,error=error,correct=status=='ok' and answer_matches(response,t['answer']),latency=round(time.monotonic()-start,3),model=getattr(model,'model',type(model).__name__),timestamp=datetime.now(timezone.utc).isoformat()))
    return rows
def save(rows,path):
    if not rows:return
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    names=list(rows[0])
    for r in rows[1:]:
        names+=[k for k in r if k not in names]
    with path.open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fieldnames=names,restval='');w.writeheader();w.writerows(rows)
if __name__=='__main__':
    raise SystemExit('Use the guarded dashboard for live evaluation.')
