from dataclasses import replace
from pathlib import Path
from PIL import Image,ImageEnhance
from validation.validator import validate

def variants(task,root):
    source=Image.open(Path(root)/task.image).convert('RGB');out=[]
    for name,factor in [('dim',0.85),('contrast',1.15)]:
        ident=task.id+'-'+name;relative='images/'+ident+'.png';im=ImageEnhance.Brightness(source).enhance(factor) if name=='dim' else ImageEnhance.Contrast(source).enhance(factor);im.save(Path(root)/relative)
        # Revalidate each transformed image before accepting it.
        candidate=replace(task,id=ident,image=relative,variant=name)
        if validate(candidate,root):out.append(candidate)
        else:(Path(root)/relative).unlink()
    return out
