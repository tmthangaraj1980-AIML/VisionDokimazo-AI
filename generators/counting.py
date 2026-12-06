from collections import Counter
from .base_generator import BaseGenerator
class CountingGenerator(BaseGenerator):
    category='counting'
    def scene(self):
        n=6+6*self.level
        cells=self.rng.sample([(70+x*100,65+y*90) for x in range(6) for y in range(5)],n)
        objects=[dict(x=x,y=y,r=self.rng.randint(15,28),shape=self.rng.choice(['circle','square']),color=self.rng.choice(['red','blue','green'])) for x,y in cells]
        c,d=self.rng.sample(['red','blue','green'],2); s,t=[self.rng.choice(['circle','square']) for _ in range(2)]
        op=['count'] if self.level==0 else ['count','exclude'] if self.level==1 else ['sum','difference','max_color','shape_difference']
        op=op[self.seed%len(op)]; s=None if self.level==0 else s
        def count(c=None,s=None):return sum((c is None or o['color']==c) and (s is None or o['shape']==s) for o in objects)
        if op=='max_color':
            counts=Counter(o['color'] for o in objects); winners=[k for k,v in counts.items() if v==max(counts.values())]
            if len(winners)!=1:op='shape_difference'
        if op=='count':q=f'How many {c} {s+"s" if s else "objects"} are present?';a=count(c,s)
        elif op=='exclude':q=f'How many objects are not {c}?';a=n-count(c)
        elif op=='sum':q=f'What is the total number of {c} {s}s and {d} {t}s?';a=count(c,s)+count(d,t)
        elif op=='difference':q=f'What is the number of {c} {s}s minus the number of {d} {t}s?';a=count(c,s)-count(d,t)
        elif op=='max_color':q='Which color has the most objects?';a=winners[0]
        else:q='What is the number of circles minus the number of squares?';a=count(s='circle')-count(s='square')
        return q,a,dict(objects=objects,operation=op,target_color=c,target_shape=s,second_color=d,second_shape=t)
