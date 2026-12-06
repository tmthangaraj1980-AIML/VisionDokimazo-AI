import pytest
from dataclasses import replace
from generators import GENERATORS
from validation.validator import validate
from robustness.variants import variants
from evaluation.evaluator import evaluate
from evaluation.metrics import summarize
@pytest.mark.parametrize('cls',GENERATORS)
@pytest.mark.parametrize('level',['easy','medium','hard'])
def test_valid(cls,level,tmp_path):
    t=cls(42,level).generate(tmp_path);assert validate(t,tmp_path);assert not validate(replace(t,answer='WRONG'),tmp_path)
    assert cls(42,level).generate(tmp_path).to_dict()==t.to_dict()
@pytest.mark.parametrize('cls',GENERATORS)
def test_variants(cls,tmp_path):
    t=cls(42).generate(tmp_path);v=variants(t,tmp_path);assert len(v)==2;assert all(x.answer==t.answer and validate(x,tmp_path) for x in v)
def test_evaluation(tmp_path):
    class Stub:
        def predict(self,image,question):return '5'
    rows=evaluate([dict(id='x',category='counting',difficulty='easy',image='x.png',question='count',answer='5')],tmp_path,Stub());assert summarize(rows)['accuracy_all']==1
