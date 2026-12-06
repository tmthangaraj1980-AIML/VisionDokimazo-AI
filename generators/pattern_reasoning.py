from .base_generator import BaseGenerator
class PatternGenerator(BaseGenerator):
    category='pattern'
    def scene(self):
        period=2+self.level
        pattern=self.rng.sample(['red','blue','green','orange'],period)
        length=2*period+self.rng.randrange(period)
        seq=(pattern*3)[:length]; idx=self.rng.randrange(period,length)
        answer=seq[idx];seq[idx]=None
        return 'The colors repeat periodically. What color replaces the question mark?',answer,dict(sequence=seq)
