import pytest
from evaluation.evaluator import answer_matches


@pytest.mark.parametrize('resp,exp,ok', [
    ('14', '14', True), ('The answer is: 14', '14', True), ('Answer: 14', '14', True), ('14 steps', '14', True),
    ('14 moves.', '14', True), ('14.0', '14', True), ('14.5', '14', False), ('14 or 18', '14', False),
    ('not 14', '14', False), ('1 4', '14', False), ('14\nbecause the path is long', '14', False),
    ('Reasoning first.\nFinal answer: 14', '14', True), ('−5', '-5', True), ('5', '-5', False),
    ('25 units', '25', True), ('Red.', 'red', True), ('The red package', 'red', True), ('The color is red', 'red', False),
    ('blue', 'red', False), ('motors', 'Motors', True), ('row 2, column 3', '2,3', True), ('(2, 3)', '2,3', True),
    ('2, 3', '2,3', True), ('3,2', '2,3', False), ('2 3', '2,3', False), ('**E**', 'E', True), ('(e)', 'E', True),
    ('', 'red', False), ('zero', '0', False)])
def test_matching(resp, exp, ok):
    assert answer_matches(resp, exp) == ok
