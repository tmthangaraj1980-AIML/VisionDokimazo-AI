"""Repeatable warehouse task factory.

python -m scripts.factory --n-per-level 12 --seed 100 --out warehouse_dataset

For every (family, level) it draws seeds until n unique originals are collected (unique by
sha256 of the rendered pixels), independently decodes every original and counterfactual
from pixels, and writes tasks.json, variants.json and manifest.json (settings, versions,
per-task pixel hashes) so any run can be reproduced and audited.
"""
import argparse, json, hashlib, sys
from pathlib import Path
import PIL
from PIL import Image
from generators.warehouse import generate, CATEGORIES, levels_for, GENERATOR_VERSION
from validation.warehouse import decode
from dataclasses import replace


def pixel_hash(path):
    with Image.open(path) as im:
        return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()


def build(out, n_per_level, seed, max_tries=3000, log=print):
    root = Path(out)
    root.mkdir(parents=True, exist_ok=True)
    originals, variants, hashes, seen = [], [], {}, set()
    for cat in CATEGORIES:
        for level in levels_for(cat):
            s, count, tries = seed, 0, 0
            while count < n_per_level:
                if tries >= max_tries:
                    raise ValueError(f'Scene capacity exceeded for {cat}/{level}: only {count} unique originals '
                                     f'after {tries} seeds. Lower --n-per-level.')
                t, b = generate(root, cat, level, s)
                s += 1
                tries += 1
                h = pixel_hash(root / t.image)
                if h in seen:
                    (root / t.image).unlink()
                    (root / b.image).unlink()
                    continue
                for x in (t, b):
                    got = decode(replace(x, metadata={}), root)
                    if got != x.answer:
                        raise AssertionError(f'{x.id}: decoded {got} != reference {x.answer}')
                    hashes[x.id] = pixel_hash(root / x.image)
                seen.add(h)
                originals.append(t.to_dict())
                variants.append(b.to_dict())
                count += 1
            log(f'  {cat:9}{level:7} {count} unique originals (drew {tries} seeds)')
    for name, rows in (('tasks', originals), ('variants', variants)):
        (root / f'{name}.json').write_text(json.dumps(rows, indent=2))
    keep = {Path(r['image']).name for r in originals + variants}
    for p in (root / 'images').iterdir():  # remove images left from earlier runs
        if p.name not in keep:
            p.unlink()
    manifest = dict(generator_version=GENERATOR_VERSION, seed=seed, n_per_level=n_per_level,
                    originals=len(originals), counterfactuals=len(variants),
                    all_independently_decoded=True, pillow_version=PIL.__version__,
                    python=sys.version.split()[0], pixel_sha256=hashes)
    (root / 'manifest.json').write_text(json.dumps(manifest, indent=1))
    return manifest


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--n-per-level', type=int, default=12)
    p.add_argument('--seed', type=int, default=100)
    p.add_argument('--out', default='warehouse_dataset')
    a = p.parse_args()
    m = build(a.out, a.n_per_level, a.seed)
    print(f"{m['originals']} originals + {m['counterfactuals']} counterfactuals; every task independently decoded "
          f"from pixels; manifest written to {a.out}/manifest.json")


if __name__ == '__main__':
    main()
