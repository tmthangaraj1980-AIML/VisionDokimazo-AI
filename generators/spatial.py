from .base_generator import BaseGenerator
class SpatialGenerator(BaseGenerator):
    category='spatial'
    def scene(self):
        n=3+self.level*2
        labels=self.rng.sample([(c,s) for c in ('red','blue','green','orange') for s in ('circle','square')],n)
        objects=[dict(x=65+i*80,y=200+self.rng.randint(-25,25),r=22,shape=s,color=c) for i,(c,s) in enumerate(labels)]
        step=2 if self.level==2 else 1; idx=self.rng.randrange(step,n)
        target=' '.join(labels[idx]); answer=' '.join(labels[idx-step])
        return f'Which object is {step} position(s) to the left of the {target} in horizontal order? Answer color and shape.',answer,dict(objects=objects)
