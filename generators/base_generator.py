from abc import ABC, abstractmethod
from pathlib import Path
import random
from PIL import Image, ImageDraw, ImageFont
from core.task import Task
COLORS={'red':'#d03030','blue':'#245ac4','green':'#16834b','orange':'#e78b20'}
def font(size=22):
    try: return ImageFont.truetype('DejaVuSans.ttf',size)
    except OSError: return ImageFont.load_default()
class BaseGenerator(ABC):
    category='base'
    def __init__(self, seed, difficulty='easy'):
        self.seed=seed; self.rng=random.Random(seed); self.difficulty=difficulty
        self.level=['easy','medium','hard'].index(difficulty)
    @abstractmethod
    def scene(self): pass
    def generate(self, root):
        question,answer,meta=self.scene()
        ident=f'{self.category}-{self.difficulty}-{self.seed}'
        path=Path(root)/'images'/f'{ident}.png'; path.parent.mkdir(parents=True,exist_ok=True)
        render(meta).save(path)
        return Task(ident,self.category,self.difficulty,self.seed,question,str(answer),f'images/{ident}.png',meta)
def render(meta):
    im=Image.new('RGB',(640,480),'white'); d=ImageDraw.Draw(im)
    for o in meta.get('objects',[]):
        x,y=o['x'],o['y']; r=o['r']; box=(x-r,y-r,x+r,y+r)
        if o['shape']=='circle': d.ellipse(box,fill=COLORS[o['color']])
        else: d.rectangle(box,fill=COLORS[o['color']])
        if 'label' in o: d.text((x,y+r+6),o['label'],fill='black',font=font(),anchor='mt')
    if 'values' in meta:
        d.line((55,30,55,400,610,400),fill='black',width=2)
        for v in range(0,101,20):
            y=400-v*3; d.line((50,y,610,y),fill='#dddddd'); d.text((45,y),str(v),fill='black',font=font(16),anchor='rm')
        for i,(label,v) in enumerate(meta['values'].items()):
            x=85+i*85; d.rectangle((x,400-v*3,x+48,400),fill=COLORS['blue']); d.text((x+24,420),label,fill='black',font=font(),anchor='mt')
    if 'grid' in meta:
        grid=meta['grid']; n=len(grid); s=min(65,390//n)
        for i,row in enumerate(grid):
            for j,v in enumerate(row):
                x=100+j*s;y=45+i*s;d.rectangle((x,y,x+s,y+s),fill=COLORS[v] if v else 'white',outline='black',width=2)
    if 'sequence' in meta:
        for i,v in enumerate(meta['sequence']):
            x=50+i*52; d.rectangle((x-20,200,x+20,248),outline='black',width=2,fill=COLORS[v] if v else 'white')
            if not v:d.text((x,224),'?',fill='black',font=font(),anchor='mm')
    return im
