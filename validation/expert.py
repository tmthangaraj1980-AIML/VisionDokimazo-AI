from collections import deque
from generators.expert import QUESTION
# Independent BFS reads the rendered cell centers, not generator wall metadata.
def verify(task,im):
    if task.question!=QUESTION:return False
    grid=[]
    for r in range(7):
        row=[]
        for c in range(7):
            p=im.getpixel((170+c*50,90+r*50)); palette={'wall':(48,48,48),'open':(255,255,255),'start':(22,131,75),'goal':(208,48,48)}
            k=min(palette,key=lambda k:sum((a-b)**2 for a,b in zip(p,palette[k])))
            if sum((a-b)**2 for a,b in zip(p,palette[k]))>10000:return False
            region=im.crop((150+c*50,70+r*50,190+c*50,110+r*50))
            import numpy as np
            arr=np.asarray(region,dtype=np.int32)
            if ((arr-np.array(palette[k]))**2).sum(axis=2).__lt__(10000).mean()<.95:return False
            row.append(k)
        grid.append(row)
    starts=[(r,c) for r in range(7) for c in range(7) if grid[r][c]=='start']; goals=[(r,c) for r in range(7) for c in range(7) if grid[r][c]=='goal']
    if len(starts)!=1 or len(goals)!=1:return False
    q=deque([(starts[0],0)]); seen={starts[0]}
    while q:
        (r,c),d=q.popleft()
        if (r,c)==goals[0]:return str(d)==task.answer
        for a,b in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if 0<=a<7 and 0<=b<7 and (a,b) not in seen and grid[a][b]!='wall':seen.add((a,b));q.append(((a,b),d+1))
    return False
