from collections import defaultdict
def summarize(rows):
    n=len(rows); valid=[r for r in rows if r['status']=='ok'];return {'attempted':n,'valid':len(valid),'accuracy_all':sum(str(r.get('correct')).lower()=='true' for r in valid)/n if n else None,'accuracy_valid':sum(str(r.get('correct')).lower()=='true' for r in valid)/len(valid) if valid else None,'error_rate':(n-len(valid))/n if n else None}
def grouped(rows,key):
    groups=defaultdict(list)
    for r in rows:groups[r[key]].append(r)
    return {k:summarize(v) for k,v in groups.items()}
