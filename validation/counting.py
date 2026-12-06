import re
from collections import Counter
import numpy as np
from PIL import Image
from generators.base_generator import COLORS

def verify_counting(task,im):
    # Decode every colored connected component, independent of scene metadata.
    from scipy.ndimage import label, find_objects
    pixels=np.asarray(im,dtype=np.int32)
    palette=list(COLORS)
    rgb=np.array([[int(COLORS[k][i:i+2],16) for i in (1,3,5)] for k in palette])
    chromatic=np.ptp(pixels,axis=2)>45
    nearest=((pixels[:,:,None,:]-rgb[None,None,:,:])**2).sum(axis=3).argmin(axis=2)
    counts=Counter()
    for i,c in enumerate(palette):
        labels,n=label(chromatic & (nearest==i))
        for j,sl in enumerate(find_objects(labels),1):
            if sl is None:continue
            mask=labels[sl]==j; h,w=mask.shape; area=mask.sum()
            if min(h,w)<25 or max(h,w)>60 or abs(h-w)>2:return False
            ratio=area/(h*w)
            if ratio>.95:s='square'
            elif .70<ratio<.85:s='circle'
            else:return False
            counts[c,s]+=1
    if not counts:return False
    def total(c=None,s=None):return sum(v for (cc,ss),v in counts.items() if (c is None or cc==c) and (s is None or ss==s))
    q=task.question; a=None
    if m:=re.fullmatch(r'How many (red|blue|green) (objects|circles|squares) are present\?',q):a=total(m[1],None if m[2]=='objects' else m[2][:-1])
    elif m:=re.fullmatch(r'How many objects are not (red|blue|green)\?',q):a=total()-total(m[1])
    elif m:=re.fullmatch(r'What is the total number of (red|blue|green) (circle|square)s and (red|blue|green) (circle|square)s\?',q):a=total(m[1],m[2])+total(m[3],m[4]) if m[1]!=m[3] else None
    elif m:=re.fullmatch(r'What is the number of (red|blue|green) (circle|square)s minus the number of (red|blue|green) (circle|square)s\?',q):a=total(m[1],m[2])-total(m[3],m[4])
    elif q=='Which color has the most objects?':
        totals={c:total(c) for c in palette}; winners=[c for c,v in totals.items() if v==max(totals.values())];a=winners[0] if len(winners)==1 else None
    elif q=='What is the number of circles minus the number of squares?':a=total(s='circle')-total(s='square')
    return a is not None and str(a)==task.answer
