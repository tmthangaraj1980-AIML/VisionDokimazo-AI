"""Turn raw result rows into the tables a judge needs: accuracy by family / difficulty /
variant, paired counterfactual behaviour, error accounting, and non-model baselines.
Pure functions: no network, no randomness."""
from collections import defaultdict, Counter


def _ok(r):
    return r.get('status') == 'ok'


def _right(r):
    return str(r.get('correct')).lower() == 'true'


def _acc(rows):
    v = [r for r in rows if _ok(r)]
    return {'attempted': len(rows), 'valid': len(v), 'correct': sum(_right(r) for r in v),
            'accuracy_valid': (sum(_right(r) for r in v) / len(v)) if v else None}


def _group(rows, key):
    g = defaultdict(list)
    for r in rows:
        g[key(r)].append(r)
    return {k: _acc(v) for k, v in sorted(g.items())}


def pair_stats(rows):
    """Pairs (original, counterfactual) where BOTH responses are valid."""
    by = {r['id']: r for r in rows}
    pairs = both = ocw = owc = 0
    for r in rows:
        if r.get('variant') != 'counterfactual':
            continue
        o = by.get(r['id'].removesuffix('-counterfactual'))
        if not o or not _ok(o) or not _ok(r):
            continue
        pairs += 1
        both += _right(o) and _right(r)
        ocw += _right(o) and not _right(r)   # got original, missed the edit
        owc += (not _right(o)) and _right(r)
    return {'valid_pairs': pairs, 'both_correct': both, 'original_right_counterfactual_wrong': ocw,
            'original_wrong_counterfactual_right': owc,
            'paired_accuracy': (both / pairs) if pairs else None}


def summarize(rows):
    out = {}
    for model in sorted({r['model'] for r in rows}):
        m = [r for r in rows if r['model'] == model]
        out[model] = {'overall': _acc(m),
                      'status_counts': dict(Counter(r.get('status') for r in m)),
                      'by_category': _group(m, lambda r: r['category']),
                      'by_difficulty': _group(m, lambda r: f"{r['category']}/{r['difficulty']}"),
                      'by_variant': _group(m, lambda r: r.get('variant', 'original')),
                      'pairs': pair_stats(m)}
    return out


def majority_baseline(tasks):
    """Constant most-frequent-answer guess per family (in-sample, a floor to beat)."""
    g = defaultdict(list)
    for t in tasks:
        g[t['category']].append(t['answer'])
    return {k: Counter(v).most_common(1)[0][1] / len(v) for k, v in sorted(g.items())}


def _pct(x):
    return 'n/a' if x is None else f'{100 * x:.0f}%'


def to_markdown(summary, baseline=None, title='Live benchmark results'):
    lines = [f'# {title}', '']
    for model, s in summary.items():
        o = s['overall']
        lines += [f'## {model}', '',
                  f"Attempted {o['attempted']}, valid {o['valid']}, accuracy on valid answers {_pct(o['accuracy_valid'])}. "
                  f"Status counts: {s['status_counts']}.", '',
                  '| Family | Valid | Accuracy | Majority-answer baseline |', '|---|---|---|---|']
        for k, v in s['by_category'].items():
            lines.append(f"| {k} | {v['valid']}/{v['attempted']} | {_pct(v['accuracy_valid'])} | "
                         f"{_pct((baseline or {}).get(k))} |")
        lines += ['', '| Family / level | Valid | Accuracy |', '|---|---|---|']
        for k, v in s['by_difficulty'].items():
            lines.append(f"| {k} | {v['valid']}/{v['attempted']} | {_pct(v['accuracy_valid'])} |")
        p = s['pairs']
        lines += ['', '| Variant | Valid | Accuracy |', '|---|---|---|']
        for k, v in s['by_variant'].items():
            lines.append(f"| {k} | {v['valid']}/{v['attempted']} | {_pct(v['accuracy_valid'])} |")
        lines += ['', f"Counterfactual pairs with two valid answers: {p['valid_pairs']}; both correct "
                      f"{p['both_correct']} (paired accuracy {_pct(p['paired_accuracy'])}); original right but "
                      f"counterfactual wrong {p['original_right_counterfactual_wrong']}.", '']
    lines.append('Small samples: treat differences of a few tasks as noise. Provider errors, empty and truncated '
                 'outputs are excluded from accuracy and counted separately.')
    return '\n'.join(lines) + '\n'
