"""Single-puzzle test: the puzzle on screen is regenerated, hash-checked, validated, saved, then sent to a model.

Nothing here changes the generator or the validator; it only calls them.
"""
import hashlib, json, shutil
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from generators.warehouse import generate
from validation.warehouse import verify

CATS = ('counting', 'spatial', 'chart', 'grid', 'pattern', 'maze')


class SingleError(Exception):
    def __init__(self, status, message, detail=None):
        super().__init__(message)
        self.status, self.message, self.detail = status, message, detail or {}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def prepare(base, category, difficulty, seed, ui_original_sha, ui_twin_sha):
    """Return (tasks, info). tasks = [original, twin] dicts ready for the Runner (image paths relative to warehouse_dataset)."""
    base = Path(base)
    if category not in CATS or difficulty not in (('expert',) if category == 'maze' else ('easy', 'medium', 'hard')):
        raise SingleError(400, 'Unsupported category/difficulty')
    if not ui_original_sha or not ui_twin_sha:
        raise SingleError(400, 'The image hashes of the puzzle on screen are required. Press Create again.')
    with TemporaryDirectory() as d:
        root = Path(d)
        t, b = generate(root, category, difficulty, seed)
        raw = {x.id: (root / x.image).read_bytes() for x in (t, b)}
        sha = {x.id: sha256_bytes(raw[x.id]) for x in (t, b)}
        if sha[t.id] != ui_original_sha or sha[b.id] != ui_twin_sha:
            raise SingleError(409, 'The picture on screen is not the puzzle that would be tested (SHA-256 mismatch). Press Create again.',
                              dict(screen_original=ui_original_sha, server_original=sha[t.id], screen_twin=ui_twin_sha, server_twin=sha[b.id]))
        ok_o = verify(replace(t, metadata={}), root)
        ok_t = verify(replace(b, metadata={}), root)
        if not (ok_o and ok_t):
            raise SingleError(422, 'Independent validation FAILED, so no AI test was started.', dict(original=ok_o, twin=ok_t))
        if b.question != t.question or b.answer == t.answer:
            raise SingleError(422, 'Twin consistency check failed (same question and a different answer are required).')
        key = f'single-{category}-{difficulty}-{seed}-{sha[t.id][:8]}'
        out = base / 'results' / 'single' / key
        out.mkdir(parents=True, exist_ok=True)
        tasks = []
        for x in (t, b):
            name = f'{x.id}.png'
            (out / name).write_bytes(raw[x.id])
            tasks.append(dict(id=x.id, category=x.category, difficulty=x.difficulty, seed=x.seed, question=x.question,
                              answer=x.answer, variant=x.variant, image=f'../results/single/{key}/{name}',
                              image_ref=f'results/single/{key}/{name}', image_sha256=sha[x.id],
                              validation_status='PASS', mode='single'))
        record = dict(key=key, category=category, difficulty=difficulty, seed=seed, validation=dict(original='PASS', twin='PASS'),
                      tasks=tasks, note='Images are the exact bytes shown on screen; SHA-256 matched before testing.')
        (out / 'task.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    return tasks, record
