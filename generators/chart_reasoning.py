from .base_generator import BaseGenerator
class ChartGenerator(BaseGenerator):
    category='chart'
    def scene(self):
        self.rng.seed(f"chart:{self.difficulty}:{self.seed}")
        values=dict(zip('ABCDE',self.rng.sample(range(10,100,10),5)))
        if self.level==0: q='Which category has the highest value?'; a=max(values,key=values.get); op='max'
        elif self.level==1: q='What is the difference between the highest and lowest values?'; a=max(values.values())-min(values.values()); op='range'
        else: q='What is the sum of values A, C and E?'; a=sum(values[k] for k in 'ACE'); op='sum'
        return q,a,dict(values=values,op=op)
