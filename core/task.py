from dataclasses import dataclass, asdict
@dataclass
class Task:
    id: str
    category: str
    difficulty: str
    seed: int
    question: str
    answer: str
    image: str
    metadata: dict
    variant: str = 'original'
    def to_dict(self): return asdict(self)
