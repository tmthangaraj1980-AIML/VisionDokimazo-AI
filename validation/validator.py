from pathlib import Path
from PIL import Image
from generators.base_generator import COLORS
import re
import numpy as np
from scipy.ndimage import label,find_objects

def validate(task,root):
    """Decode the fixed synthetic visual grammar from pixels and question, not metadata."""
    if task.id.startswith("warehouse-"):
        from validation.warehouse import verify
        return verify(task,root)
    try:
        with Image.open(Path(root)/task.image) as src: im=src.convert('RGB')
        if im.size!=(640,480): return False
        def color(x,y):
            pixel=im.getpixel((x,y))
            return min(COLORS,key=lambda k:sum((pixel[i]-int(COLORS[k][1+i*2:3+i*2],16))**2 for i in range(3))) if max(pixel)-min(pixel)>45 else None
        q=task.question
        if task.category=='maze':
            from validation.expert import verify
            return verify(task,im)
        if task.category=='counting':
            from validation.counting import verify_counting
            return verify_counting(task,im)
        if task.category=='spatial':
            match=re.fullmatch(r'Which object is ([12]) position\(s\) to the left of the (red|blue|green|orange) (circle|square) in horizontal order\? Answer color and shape\.',q)
            if not match:return False
            a=np.asarray(im,dtype=np.int32); mask=np.ptp(a,axis=2)>45
            labs,_=label(mask); objects=[]
            for j,sl in enumerate(find_objects(labs),1):
                h,w=labs[sl].shape; ratio=(labs[sl]==j).sum()/(h*w)
                if not (40<=h<=46 and 40<=w<=46):return False
                shape='square' if ratio>.95 else 'circle' if .70<ratio<.85 else None
                if shape is None:return False
                x=(sl[1].start+sl[1].stop)//2;y=(sl[0].start+sl[0].stop)//2
                objects.append((x,color(x,y)+' '+shape))
            names=[v for _,v in sorted(objects)]
            if len(names) not in (3,5,7) or len(set(names))!=len(names):return False
            idx=names.index(match[2]+' '+match[3])-int(match[1])
            if idx<0:return False
            answer=names[idx]
        elif task.category=='chart':
            values={}
            for i,k in enumerate('ABCDE'):
                x=109+i*85; ys=[y for y in range(30,400) if color(x,y)=='blue']
                if not ys:return False
                top=min(ys)
                region=np.asarray(im.crop((x-20,top+2,x+21,399)),dtype=np.int32)
                if (np.ptp(region,axis=2)>45).mean()<.95:return False
                values[k]=round((400-top)/3)
            if q=='Which category has the highest value?':
                winners=[k for k,v in values.items() if v==max(values.values())]
                if len(winners)!=1:return False
                answer=winners[0]
            elif q=='What is the difference between the highest and lowest values?':answer=max(values.values())-min(values.values())
            elif q=='What is the sum of values A, C and E?':answer=sum(values[k] for k in 'ACE')
            else:return False
        elif task.category=='grid':
            if q!='Give the row and column of the red cell, counting from 1 (top left). Answer row,column.':return False
            # Infer dimensions from the outer dark border, not scene metadata.
            dark=lambda x,y:max(im.getpixel((x,y)))<70
            widths=[x for x in range(100,640) if dark(x,45)]
            if not widths:return False
            n=round((max(widths)-100)/65)
            if n not in (3,4,5):return False
            hits=[(i+1,j+1) for i in range(n) for j in range(n) if color(100+j*65+32,45+i*65+32)=='red']
            if len(hits)!=1:return False
            for i in range(n):
                for j in range(n):
                    x=100+j*65;y=45+i*65
                    a=np.asarray(im.crop((x+5,y+5,x+60,y+60)),dtype=np.int32)
                    center=np.array(im.getpixel((x+32,y+32)),dtype=np.int32)
                    if (((a-center)**2).sum(axis=2)<2500).mean()<.95:return False
            answer=','.join(map(str,hits[0]))
        elif task.category=='pattern':
            if q!='The colors repeat periodically. What color replaces the question mark?':return False
            seq=[]
            for i in range(11):
                x=50+i*52
                if max(im.getpixel((x,200)))>=70:break
                v=color(x,224)
                region=np.asarray(im.crop((x-16,205,x+17,244)),dtype=np.int32)
                if v is None:
                    if (region.max(axis=2)<90).sum()<8:return False
                elif (np.ptp(region,axis=2)>45).mean()<.95:return False
                seq.append(v)
            if seq.count(None)!=1:return False
            idx=seq.index(None); answers=set()
            for p in range(2,5):
                if len(seq)<2*p:continue
                groups=[{v for j,v in enumerate(seq) if j%p==k and v is not None} for k in range(p)]
                if all(len(g)==1 for g in groups) and len(set.union(*groups))==p:answers.update(groups[idx%p])
            if len(answers)!=1:return False
            answer=answers.pop()
        else:return False
        return str(answer)==task.answer
    except (OSError,ValueError,KeyError,IndexError,TypeError):return False
