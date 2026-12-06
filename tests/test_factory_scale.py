import json
import pytest
from scripts.factory import build
from scripts import verify_dataset


def test_factory_scales_to_25_per_level_and_reverifies(tmp_path):
    m = build(tmp_path / 'ds', 25, 500, log=lambda *_: None)
    assert m['originals'] == 25 * 16 and m['counterfactuals'] == 25 * 16
    verify_dataset.main(tmp_path / 'ds')


def test_factory_is_repeatable(tmp_path):
    a = build(tmp_path / 'a', 3, 7, log=lambda *_: None)
    b = build(tmp_path / 'b', 3, 7, log=lambda *_: None)
    assert a['pixel_sha256'] == b['pixel_sha256']
    assert json.loads((tmp_path / 'a/tasks.json').read_text()) == json.loads((tmp_path / 'b/tasks.json').read_text())


def test_capacity_error_is_explicit(tmp_path):
    with pytest.raises(ValueError, match='capacity'):
        build(tmp_path / 'c', 5, 1, max_tries=3, log=lambda *_: None)
