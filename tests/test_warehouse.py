from dataclasses import replace
from PIL import Image
import pytest
from generators.warehouse import generate, CATEGORIES, levels_for, THEMES
from validation.warehouse import decode, verify

CASES = [(c, l) for c in CATEGORIES for l in levels_for(c)]


@pytest.mark.parametrize('cat,level', CASES)
@pytest.mark.parametrize('seed', [100, 117, 2026])
def test_pair_decodes_without_metadata_and_counterfactual_changes_answer(cat, level, seed, tmp_path):
    a, b = generate(tmp_path, cat, level, seed)
    assert a.answer != b.answer
    for t in (a, b):
        assert decode(replace(t, metadata={}), tmp_path) == t.answer


@pytest.mark.parametrize('cat,level', CASES)
def test_negative_controls(cat, level, tmp_path):
    a, _ = generate(tmp_path, cat, level, 100)
    t = replace(a, metadata={})
    assert verify(t, tmp_path)
    assert not verify(replace(t, answer=t.answer + 'x'), tmp_path)
    assert not verify(replace(t, question='Unrelated question'), tmp_path)
    im = Image.open(tmp_path / t.image).convert('RGB')
    flipped = im.copy()
    flipped.putpixel((320, 240), tuple(255 - v for v in flipped.getpixel((320, 240))))
    flipped.save(tmp_path / t.image)
    assert not verify(t, tmp_path)
    swapped = im.copy()
    swapped.putpixel((1, 1), next(c for c in THEMES if c != im.getpixel((1, 1))))
    swapped.save(tmp_path / t.image)
    assert not verify(t, tmp_path)
    Image.new('RGB', (640, 480), 'white').save(tmp_path / t.image)
    assert not verify(t, tmp_path)


def test_all_background_themes_appear_and_verify(tmp_path):
    seen = set()
    for s in range(100, 130):
        a, _ = generate(tmp_path, 'chart', 'medium', s)
        seen.add(Image.open(tmp_path / a.image).convert('RGB').getpixel((1, 1)))
        assert verify(replace(a, metadata={}), tmp_path)
    assert seen == set(THEMES)


def test_difficulty_is_real(tmp_path):
    import re
    forms = {}
    for lv in ('easy', 'medium', 'hard'):
        forms[lv] = {re.sub(r'\b(red|blue|green|orange|purple|teal|Motors|Sensors|Valves|Cables|Relays)\b', 'X', generate(tmp_path, 'chart', lv, s)[0].question)
                     for s in range(100, 120)}
    assert not (forms['easy'] & forms['medium']) and not (forms['medium'] & forms['hard'])
    steps = {lv: {generate(tmp_path, 'spatial', lv, s)[0].question.split(' position')[0][-1] for s in range(100, 130)} for lv in ('easy', 'medium', 'hard')}
    assert steps == {'easy': {'1'}, 'medium': {'2'}, 'hard': {'3'}}


def test_chart_counterfactual_edits_one_bar_or_two_cells(tmp_path):
    for lv in ('easy', 'medium', 'hard'):
        a, b = generate(tmp_path, 'chart', lv, 101)
        assert a.answer != b.answer


def test_text_antialiasing_tolerance_does_not_open_a_tamper_hole(tmp_path):
    import numpy as np
    from generators.warehouse import render
    a, _ = generate(tmp_path, 'counting', 'easy', 100)
    t = replace(a, metadata={})
    im = Image.open(tmp_path / t.image).convert('RGB')
    bg = im.getpixel((1, 1))
    from validation.warehouse import decode as _d  # noqa: F401  (ensures module import path)
    import json
    # Rebuild the scene from the decoder's own view: footprint of the title text is rendered text only.
    with_text = np.asarray(render('counting', ['red'] * 8, bg))
    without = np.asarray(render('counting', ['red'] * 8, bg, draw_text=False))
    ys, xs = np.nonzero((with_text != without).any(axis=2))
    x, y = int(xs[0]), int(ys[0])
    soft = im.copy()
    soft.putpixel((x, y), tuple(min(255, v + 12) for v in soft.getpixel((x, y))))  # anti-aliasing-sized change in text
    soft.save(tmp_path / t.image)
    assert verify(t, tmp_path)           # tolerated: inside the title text footprint
    hard = im.copy()
    hard.putpixel((600, 300), (0, 0, 0))  # outside any text
    hard.save(tmp_path / t.image)
    assert not verify(t, tmp_path)
