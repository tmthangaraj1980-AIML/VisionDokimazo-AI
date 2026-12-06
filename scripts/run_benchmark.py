"""One-command live benchmark (uses your own key; makes real API calls).

  python -m scripts.run_benchmark --list-models
  python -m scripts.run_benchmark --model gemini:gemini-2.5-flash-lite --per-group 1 --paired
  python -m scripts.run_benchmark --resume            # continue a paused/errored run

Guards: Gemini needs GEMINI_FREE_TIER_CONFIRMED=1 (your own confirmation), the plan is capped by
--max-calls, and a persisted daily budget (MAX_DAILY_CALLS, default 300) applies across runs.
Results: results/live/<run_id>.csv and results/live/LIVE_RESULTS.md. Nothing is simulated.
"""
import argparse, json, os, sys, time
from pathlib import Path
from collections import defaultdict
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parents[1]


def load_plan(root, models, per_group, paired, category, difficulty):
    originals = json.loads((root / 'tasks.json').read_text())
    variants = json.loads((root / 'variants.json').read_text())
    groups = defaultdict(list)
    for t in originals:
        if (not category or t['category'] == category) and (not difficulty or t['difficulty'] == difficulty):
            groups[t['category'], t['difficulty']].append(t)
    selected = [t for g in groups.values() for t in g[:per_group]]  # deterministic: first N seeds per group
    if paired:
        keys = {t['id'] for t in selected}
        selected += [v for v in variants if v['id'].removesuffix('-counterfactual') in keys]
    return [(m, t) for t in selected for m in models]


def write_outputs(runner, root, out):
    from evaluation.report import summarize, to_markdown, majority_baseline
    tasks = json.loads((root / 'tasks.json').read_text())
    out.mkdir(parents=True, exist_ok=True)
    md = to_markdown(summarize(runner.rows), majority_baseline(tasks))
    (out / 'LIVE_RESULTS.md').write_text(md)
    src = runner.folder / (runner.job['run_id'] + '.csv')
    if src.exists():
        (out / src.name).write_bytes(src.read_bytes())
    print(md)
    print(f'Saved {out / "LIVE_RESULTS.md"} and the raw CSV for run {runner.job["run_id"][:8]}')


def main():
    load_dotenv(BASE / '.env')
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='warehouse_dataset')
    ap.add_argument('--model', action='append', help='e.g. gemini:gemini-2.5-flash-lite (repeatable)')
    ap.add_argument('--list-models', action='store_true')
    ap.add_argument('--per-group', type=int, default=1)
    ap.add_argument('--paired', action='store_true', help='include answer-changing counterfactuals')
    ap.add_argument('--category', default='')
    ap.add_argument('--difficulty', default='')
    ap.add_argument('--tokens', type=int, default=2048)
    ap.add_argument('--delay', type=float, default=5)
    ap.add_argument('--max-calls', type=int, default=100)
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--yes', action='store_true', help='skip the confirmation prompt')
    ap.add_argument('--out', default='results/live')
    a = ap.parse_args()
    root = BASE / a.dataset
    from models.providers import available
    from app.reliability import Runner
    if a.list_models:
        models, warnings = available()
        for m in models:
            print(m['id'])
        for w in warnings:
            print('warning:', w, file=sys.stderr)
        return
    runner = Runner(root, BASE / 'results/experiments')
    if a.resume:
        runner.resume()
    else:
        if not a.model:
            ap.error('--model is required (see --list-models)')
        models, _ = available()
        allowed = {m['id'] for m in models if m.get('conditional_free')} | {m['id'] for m in models}
        if not set(a.model) <= allowed:
            ap.error('model not in discovered guarded list; run --list-models')
        plan = load_plan(root, list(dict.fromkeys(a.model)), a.per_group, a.paired, a.category, a.difficulty)
        if not plan:
            ap.error('empty plan')
        if len(plan) > a.max_calls:
            ap.error(f'{len(plan)} planned calls exceeds --max-calls {a.max_calls}')
        print(f'{len(plan)} planned calls (retries may add a few). Gemini billing is not verified by this tool.')
        if not a.yes and input('Type YES to start real API calls: ').strip() != 'YES':
            raise SystemExit('Aborted')
        runner.start(plan, dict(tokens=a.tokens, delay=a.delay, models=a.model))
    while runner.job['state'] == 'running':
        print(f"  {runner.job['done']}/{runner.job['total']}", end='\r')
        time.sleep(1)
    print()
    state = runner.job['state']
    write_outputs(runner, root, BASE / a.out)
    if state != 'complete':
        print(f"Run ended as '{state}': {runner.job.get('error', '')}. Re-run with --resume to retry only the unsettled rows.")
        raise SystemExit(2)


if __name__ == '__main__':
    main()
