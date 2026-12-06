"""Offline validation evidence for the shipped dataset (no API calls).

python -m scripts.validation_report  ->  results/warehouse_validation.json + results/VALIDATION_REPORT.md

Positive check: every original and counterfactual is decoded from pixels + question only.
Negative controls on EVERY task: wrong answer, mismatched question, blank image, one flipped
pixel, and a swapped background theme must all be rejected.
Baselines are non-model floors computed in-sample (not held-out)."""
import json, tempfile, shutil
from collections import Counter, defaultdict
from pathlib import Path
from dataclasses import replace
from PIL import Image
from core.task import Task
from validation.warehouse import decode, verify
from generators.warehouse import THEMES
from evaluation.report import majority_baseline


def other_question(t, tasks):
    return next(x['question'] for x in tasks if x['category'] != t.category)


def main(root='warehouse_dataset', out='results'):
    root, out = Path(root), Path(out)
    orig = json.loads((root / 'tasks.json').read_text())
    cf = json.loads((root / 'variants.json').read_text())
    rows = orig + cf
    manifest = json.loads((root / 'manifest.json').read_text())
    tmp = Path(tempfile.mkdtemp())
    (tmp / 'images').mkdir()
    stats = Counter()
    for r in rows:
        t = replace(Task(**r), metadata={})
        stats['total'] += 1
        stats['decoded_matches_reference'] += decode(t, root) == t.answer
        stats['wrong_answer_rejected'] += not verify(replace(t, answer=t.answer + 'x'), root)
        stats['wrong_question_rejected'] += not verify(replace(t, question=other_question(t, orig)), root)
        src = root / t.image
        im = Image.open(src).convert('RGB')
        dst = tmp / t.image
        Image.new('RGB', im.size, 'white').save(dst)
        stats['blank_rejected'] += not verify(t, tmp)
        px = im.copy()
        px.putpixel((320, 240), tuple(255 - v for v in px.getpixel((320, 240))))
        px.save(dst)
        stats['one_pixel_flip_rejected'] += not verify(t, tmp)
        th = im.copy()
        cur = th.getpixel((1, 1))
        th.putpixel((1, 1), next(c for c in THEMES if c != cur))
        th.save(dst)
        stats['theme_pixel_swap_rejected'] += not verify(t, tmp)
    shutil.rmtree(tmp)
    by_id = {r['id']: r for r in orig}
    cf_changed = sum(c['answer'] != by_id[c['id'].removesuffix('-counterfactual')]['answer'] for c in cf)
    dist = defaultdict(Counter)
    for r in orig:
        dist[r['category']][r['answer']] += 1
    themes = Counter(r['metadata'].get('theme') for r in orig)
    templates = defaultdict(set)
    import re
    for r in orig:
        templates[r['category']].add(re.sub(r'\b(red|blue|green|orange|purple|teal|Motors|Sensors|Valves|Cables|Relays)\b', 'X',
                                            re.sub(r'\b\d\b', 'N', r['question'])))
    levels = Counter(f"{r['category']}/{r['difficulty']}" for r in orig)
    report = dict(dataset=str(root), generator_version=manifest['generator_version'], seed=manifest['seed'],
                  n_per_level=manifest['n_per_level'], originals=len(orig), counterfactuals=len(cf),
                  negative_controls=dict(stats), counterfactual_answer_changed=cf_changed,
                  tasks_per_family_level=dict(levels), background_theme_counts={str(k): v for k, v in themes.items()},
                  question_templates={k: len(v) for k, v in templates.items()},
                  distinct_answers={k: len(v) for k, v in dist.items()},
                  majority_answer_baseline_in_sample=majority_baseline(orig),
                  note='Baselines are in-sample floors, not held-out evaluation. No model results are included.')
    out.mkdir(exist_ok=True)
    (out / 'warehouse_validation.json').write_text(json.dumps(report, indent=2))
    n = stats['total']
    lines = ['# Offline validation report', '',
             f"Dataset `{root}`: {len(orig)} originals + {len(cf)} answer-changing counterfactuals "
             f"(generator `{manifest['generator_version']}`, seed {manifest['seed']}, {manifest['n_per_level']} per level).", '',
             '| Check (all tasks) | Passed |', '|---|---|']
    for k, label in [('decoded_matches_reference', 'Decoded from pixels + question equals reference answer'),
                     ('wrong_answer_rejected', 'Wrong answer rejected'),
                     ('wrong_question_rejected', 'Question from another family rejected'),
                     ('blank_rejected', 'Blank image rejected'),
                     ('one_pixel_flip_rejected', 'Single flipped pixel rejected'),
                     ('theme_pixel_swap_rejected', 'Swapped background-theme pixel rejected')]:
        lines.append(f'| {label} | {stats[k]}/{n} |')
    lines += ['', f'Counterfactual answer differs from original: {cf_changed}/{len(cf)}.', '',
              'Majority-answer baseline (in-sample): ' + ', '.join(f'{k} {v:.0%}' for k, v in report['majority_answer_baseline_in_sample'].items()) + '.',
              '', 'Limits: fixed visual grammar, shared renderer for the exact-reconstruction check, no model scores here.']
    (out / 'VALIDATION_REPORT.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    bad = [k for k in stats if k != 'total' and stats[k] != n]
    if bad or cf_changed != len(cf):
        raise SystemExit(f'FAILED checks: {bad}')


if __name__ == '__main__':
    main()
