import pytest
from app.factory import generate_proof
from evaluation.evaluator import answer_matches
@pytest.mark.parametrize("category,level",[(c,"hard") for c in ("counting","spatial","chart","grid","pattern")]+[("maze","expert")])
def test_factory(category,level):
    d=generate_proof(category,level,142)
    assert all(d[k] for k in ("valid","wrong_answer_rejected","wrong_question_rejected","blank_rejected"))
def test_internal_space():
    assert not answer_matches("1 4","14")
