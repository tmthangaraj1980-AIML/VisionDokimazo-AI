import pytest
from dataclasses import replace
from generators.counting import CountingGenerator
from validation.validator import validate
from robustness.variants import variants
from PIL import Image,ImageDraw
@pytest.mark.parametrize('seed',range(42,62))
@pytest.mark.parametrize('level',['easy','medium','hard'])
def test_counting(seed,level,tmp_path):
    t=CountingGenerator(seed,level).generate(tmp_path)
    assert validate(t,tmp_path)
    assert not validate(replace(t,answer='wrong'),tmp_path)
    assert not validate(replace(t,question='unrecognized'),tmp_path)
    assert len(variants(t,tmp_path))==2

def test_extra_object(tmp_path):
    t=CountingGenerator(42,'easy').generate(tmp_path)
    p=tmp_path/t.image; im=Image.open(p);ImageDraw.Draw(im).rectangle((5,5,35,35),fill='#245ac4');im.save(p)
    assert not validate(t,tmp_path)
