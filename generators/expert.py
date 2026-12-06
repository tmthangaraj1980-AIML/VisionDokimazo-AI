"""Fixed visual grammar: 7x7 maze, green start, red goal, dark walls."""
from PIL import Image,ImageDraw
from pathlib import Path
from core.task import Task
import random,heapq
N=7; X=145; Y=65; S=50
QUESTION='What is the minimum number of horizontal or vertical moves from the green cell to the red cell, without entering dark cells? Reply with a number.'
def distance(walls):
    q=[(0,0,0)]; seen=set()
    while q:
        d,r,c=heapq.heappop(q)
        if (r,c) in seen:continue
        seen.add((r,c))
        if (r,c)==(6,6):return d
        for a,b in [(r+1,c),(r-1,c),(r,c+1),(r,c-1)]:
            if 0<=a<N and 0<=b<N and (a,b) not in walls:heapq.heappush(q,(d+1,a,b))
def generate(root,seed):
    rng=random.Random(seed); cells=[(r,c) for r in range(N) for c in range(N) if (r,c) not in [(0,0),(6,6)]]
    for _ in range(10000):
        walls=set(rng.sample(cells,17)); a=distance(walls)
        if a is None:continue
        for cell in rng.sample(cells,len(cells)):
            changed=walls^{cell}; b=distance(changed)
            if b is not None and a!=b:break
        else:continue
        break
    else:raise RuntimeError('No pair found')
    out=[]
    for suffix,w,answer in [('original',walls,a),('counterfactual',changed,b)]:
        ident=f'maze-expert-{seed}'+('' if suffix=='original' else '-counterfactual'); rel=f'images/{ident}.png'
        im=Image.new('RGB',(640,480),'white'); draw=ImageDraw.Draw(im)
        for r in range(N):
            for c in range(N):
                fill='#16834b' if (r,c)==(0,0) else '#d03030' if (r,c)==(6,6) else '#303030' if (r,c) in w else '#ffffff'
                draw.rectangle((X+c*S,Y+r*S,X+(c+1)*S,Y+(r+1)*S),fill=fill,outline='black',width=2)
        im.save(Path(root)/rel);out.append(Task(ident,'maze','expert',seed,QUESTION,str(answer),rel,{'pair_id':f'maze-expert-{seed}'},suffix))
    return out
