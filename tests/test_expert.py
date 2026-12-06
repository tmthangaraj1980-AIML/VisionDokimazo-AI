import pytest
from dataclasses import replace
from generators.expert import generate
from validation.validator import validate
from PIL import Image
@pytest.mark.parametrize('seed',range(42,62))
def test_pair(seed,tmp_path):
    (tmp_path/'images').mkdir();a,b=generate(tmp_path,seed)
    assert a.answer!=b.answer and validate(a,tmp_path) and validate(b,tmp_path)
    assert not validate(replace(a,answer=b.answer),tmp_path)
    assert not validate(replace(a,question='wrong'),tmp_path)
    im=Image.open(tmp_path/a.image);other=Image.open(tmp_path/b.image)
    assert sum(im.getpixel((170+c*50,90+r*50))!=other.getpixel((170+c*50,90+r*50)) for r in range(7) for c in range(7))==1
