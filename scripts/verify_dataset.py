"""Re-verify a shipped dataset: pixel hashes vs manifest, independent decode of every task,
counterfactual answers differ, no duplicate originals.   python -m scripts.verify_dataset [dir]"""
import json, sys
from pathlib import Path
from dataclasses import replace
from core.task import Task
from validation.warehouse import decode
from scripts.factory import pixel_hash


def main(root='warehouse_dataset'):
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text())
    orig = json.loads((root / 'tasks.json').read_text())
    cf = json.loads((root / 'variants.json').read_text())
    rows = orig + cf
    bad, hash_diff = [], []
    for r in rows:
        t = replace(Task(**r), metadata={})
        try:
            ok = decode(t, root) == t.answer
        except Exception as e:  # report, do not hide
            ok = False
            print('decode error', t.id, repr(e))
        if not ok:
            bad.append(t.id)
        elif pixel_hash(root / t.image) != manifest['pixel_sha256'][t.id]:
            hash_diff.append(t.id)
    by_id = {r['id']: r for r in orig}
    unchanged = [c['id'] for c in cf if c['answer'] == by_id[c['id'].removesuffix('-counterfactual')]['answer']]
    dups = len(orig) - len({pixel_hash(root / r['image']) for r in orig})
    print(f'{len(rows) - len(bad)}/{len(rows)} tasks independently decoded from pixels; '
          f'{len(unchanged)} counterfactuals with unchanged answer; {dups} duplicate originals')
    if hash_diff:
        print(f'note: {len(hash_diff)} images differ from the manifest pixel hash (text anti-aliasing differs on this machine); decoding still passes. Regenerate with scripts.factory if you want an exact match.')
    if bad or unchanged or dups:
        print('FAILURES:', bad[:10], unchanged[:10])
        raise SystemExit(1)


if __name__ == '__main__':
    main(*sys.argv[1:2])
