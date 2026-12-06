from .base_generator import BaseGenerator
class GridGenerator(BaseGenerator):
    category='grid'
    def scene(self):
        n=3+self.level; grid=[[self.rng.choice(['blue','green',None]) for _ in range(n)] for _ in range(n)]; r,c=self.rng.randrange(n),self.rng.randrange(n);grid[r][c]='red'
        return 'Give the row and column of the red cell, counting from 1 (top left). Answer row,column.',f'{r+1},{c+1}',dict(grid=grid)
