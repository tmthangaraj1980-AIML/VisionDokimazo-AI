"""Evidence summary for the guided dashboard: numbers are read from the shipped files, never typed in."""
import csv, json, re
from pathlib import Path

DOCS = {
    'VALIDATION_REPORT.md': ('results', 'VALIDATION_REPORT.md'),
    'warehouse_validation.json': ('results', 'warehouse_validation.json'),
    'manifest.json': ('warehouse_dataset', 'manifest.json'),
    'README.md': ('', 'README.md'),
}
LIVE_NAME = re.compile(r'[A-Za-z0-9_.\- ]{1,120}\.(?:md|csv)')


def _read_json(p):
    try:
        return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception:
        return {}


def _csv_summary(p):
    try:
        with open(p, newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
    except Exception:
        return None
    is_true = lambda r: str(r.get('correct')).lower() == 'true'
    ok = [r for r in rows if r.get('status') == 'ok']
    right = [r for r in ok if is_true(r)]
    models = sorted({r.get('model', '') for r in rows if r.get('model')})
    by_cat = {}
    for r in rows:
        c = by_cat.setdefault(r.get('category', '?'), dict(asked=0, valid=0, correct=0))
        c['asked'] += 1
        if r.get('status') == 'ok':
            c['valid'] += 1
            if is_true(r):
                c['correct'] += 1
    byid = {(r.get('model'), r.get('id')): r for r in rows}  # keyed by model too: a combined CSV may hold several models
    pairs = both = 0
    for (mdl, rid), r in byid.items():
        if rid and rid.endswith('-counterfactual'):
            o = byid.get((mdl, rid[:-len('-counterfactual')]))
            if o and o.get('status') == 'ok' and r.get('status') == 'ok':
                pairs += 1
                if is_true(o) and is_true(r):
                    both += 1
    single = any(r.get('mode') == 'single' for r in rows)
    firsts = {r.get('seed') for r in rows if r.get('seed')}
    out = dict(rows=len(rows), valid=len(ok), correct=len(right), models=models, by_cat=by_cat, pairs=pairs, both=both,
               mode='single' if single else 'batch', seed=(sorted(firsts)[0] if single and firsts else ''))
    if single:
        def verdict(r):
            if not r:
                return 'not run'
            if r.get('status') != 'ok':
                return 'API/provider issue (' + (r.get('error') or r.get('status') or '?') + ')'
            return 'Correct' if is_true(r) else 'Incorrect'
        o = next((r for r in rows if r.get('variant') == 'original'), None)
        t = next((r for r in rows if r.get('variant') == 'counterfactual'), None)
        f = o or t or {}
        out.update(puzzle='%s / %s / seed %s' % (f.get('category', '?'), f.get('difficulty', '?'), f.get('seed', '?')),
                   original=verdict(o), twin=verdict(t))
    return out


def build(base, exp_folder):
    base = Path(base)
    val = _read_json(base / 'results/warehouse_validation.json')
    man = _read_json(base / 'warehouse_dataset/manifest.json')
    tasks = _read_json(base / 'warehouse_dataset/tasks.json') or []
    levels = {}
    for t in tasks:
        k = t['category'] + '/' + t['difficulty']
        levels[k] = levels.get(k, 0) + 1
    live = []
    d = base / 'results/live'
    if d.exists():
        for p in sorted(d.iterdir()):
            if p.is_file() and LIVE_NAME.fullmatch(p.name):
                item = dict(name=p.name, kb=round(p.stat().st_size / 1024, 1))
                if p.suffix == '.csv':
                    item['summary'] = _csv_summary(p)
                live.append(item)
    runs = []
    exp = Path(exp_folder)
    if exp.exists():
        for p in sorted(exp.glob('*.csv'), key=lambda x: x.stat().st_mtime, reverse=True):
            s = _csv_summary(p)
            if s:
                runs.append(dict(run_id=p.stem, **s))
    seen = {}
    for item in live:
        if item['name'].endswith('.csv') and item.get('summary'):
            rid = item['name'][:-4]
            seen[rid] = dict(run_id=rid, url='/api/file/live/' + item['name'], source='live', **item['summary'])
    for r in runs:
        if r['run_id'] not in seen:
            seen[r['run_id']] = dict(r, url='/api/history/' + r['run_id'], json_url='/api/history/' + r['run_id'] + '/json', source='experiments')
    for r in seen.values():
        j = _read_json(exp / (r['run_id'] + '.json')).get('job', {}) if exp.exists() else {}
        r['planned'] = j.get('total') or None
        r['state'] = j.get('state') or ''
        r['historical'] = r['source'] == 'live'
        if r['valid'] == 0:
            r['status'] = 'Failed'
        elif r['state']:
            r['status'] = 'Complete' if r['state'] == 'complete' else 'Partial'
        else:
            r['status'] = 'Complete' if r['valid'] == r['rows'] and r['rows'] >= 16 else 'Partial'  # no job file: tiny runs are partial samples
    evidence_runs = sorted(seen.values(), key=lambda x: (-x['valid'], x['run_id']))
    docs = [n for n, (g, f) in DOCS.items() if (base / g / f).exists()]
    return dict(validation=val, levels=levels, manifest={k: man.get(k) for k in ('generator_version', 'seed', 'n_per_level', 'originals', 'counterfactuals', 'all_independently_decoded')},
                live_files=live, runs=runs, evidence_runs=evidence_runs, docs=docs)


def doc_path(base, name):
    if name not in DOCS:
        return None
    g, f = DOCS[name]
    p = Path(base) / g / f
    return p if p.is_file() else None


def live_path(base, name):
    if not LIVE_NAME.fullmatch(name):
        return None
    p = Path(base) / 'results/live' / name
    return p if p.is_file() else None
