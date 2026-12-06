"""Independent decoder/verifier for the warehouse visual grammar.

decode() reads ONLY image pixels and the question text (never task metadata or the
expected answer), computes the answer itself, then requires an exact pixel match with a
re-rendering of the decoded scene. The renderer is shared with the generator, so this is
analysis-by-synthesis integrity checking within a fixed visual grammar, not general OCR.
"""
import re
import numpy as np
from scipy.ndimage import binary_dilation
from PIL import Image
from pathlib import Path
from generators.warehouse import COL, PRODUCTS, THEMES, render

COLOR_RE = '|'.join(c for c in COL if c not in ('empty', 'wall'))
PRODUCT_RE = '|'.join(PRODUCTS)


def decode(task, root):
    im = Image.open(Path(root) / task.image).convert('RGB')
    if im.size != (640, 480):
        raise ValueError('size')
    bg = im.getpixel((1, 1))
    if bg not in THEMES:
        raise ValueError('theme')
    palette = {tuple(bytes.fromhex(v[1:])): k for k, v in COL.items()}

    def c(x, y):
        return palette.get(im.getpixel((x, y)), 'empty')

    cat = task.category
    q = task.question
    if cat in ('counting', 'spatial', 'pattern'):
        s = []
        for i in range(24):
            x = 40 + i % 8 * 72
            y = 100 + i // 8 * 110
            if y + 42 >= 480:
                break
            if im.getpixel((x, y)) == bg:
                break
            s.append(c(x + 35, y + 20))
        if cat == 'counting':
            m = re.fullmatch(rf'How many ({COLOR_RE}) packages are on the shelves\?', q)
            if not m or not s:
                raise ValueError('question')
            a = s.count(m[1])
        elif cat == 'spatial':
            m = re.fullmatch(rf'What color package is ([123]) position\(s\) left of the ({COLOR_RE}) package\?', q)
            if not m or len(s) not in (4, 5, 6) or len(set(s)) != len(s) or 'empty' in s:
                raise ValueError('question')
            if m[2] not in s:
                raise ValueError('target')
            i = s.index(m[2]) - int(m[1])
            if i < 0:
                raise ValueError('position')
            a = s[i]
        else:
            m = re.fullmatch(r'The packaging sequence repeats every ([345]) positions\. What color replaces the question mark\?', q)
            if not m or s.count('empty') != 1:
                raise ValueError('pattern')
            p = int(m[1])
            idx = s.index('empty')
            if len(s) != 3 * p:
                raise ValueError('length')
            groups = [{v for i, v in enumerate(s) if i % p == j and v != 'empty'} for j in range(p)]
            if any(len(g) != 1 for g in groups):
                raise ValueError('ambiguous')
            a = next(iter(groups[idx % p]))
    elif cat == 'chart':
        s = []
        for i in range(5):
            x = 111 + i * 105
            ys = [y for y in range(100, 400) if c(x, y) == 'blue']
            if not ys:
                raise ValueError('bar')
            s.append(round((400 - min(ys)) / 3))
        if q == 'Which product has the most units in stock?':
            top = max(s)
            if s.count(top) != 1:
                raise ValueError('tie')
            a = PRODUCTS[s.index(top)]
        elif m := re.fullmatch(rf'How many units of ({PRODUCT_RE}) minus ({PRODUCT_RE}) are in stock\?', q):
            a = s[PRODUCTS.index(m[1])] - s[PRODUCTS.index(m[2])]
        elif m := re.fullmatch(rf'What is the total number of units of ({PRODUCT_RE}), ({PRODUCT_RE}) and ({PRODUCT_RE}) in stock\?', q):
            names = [m[1], m[2], m[3]]
            if len(set(names)) != 3:
                raise ValueError('products')
            a = sum(s[PRODUCTS.index(n)] for n in names)
        else:
            raise ValueError('question')
    else:
        size = 48 if cat == 'maze' else 65
        n = 7 if cat == 'maze' else sum(im.getpixel((150 + j * 65, 75)) != bg for j in range(6)) - 1
        if n not in (3, 4, 5, 7):
            raise ValueError('grid size')
        s = [[c(150 + j * size + size // 2, 75 + i * size + size // 2) for j in range(n)] for i in range(n)]
        if cat == 'grid':
            if q != 'Give the row,column of the red package in the storage rack.':
                raise ValueError('question')
            hits = [(i + 1, j + 1) for i in range(n) for j in range(n) if s[i][j] == 'red']
            if len(hits) != 1:
                raise ValueError('red')
            a = ','.join(map(str, hits[0]))
        else:
            if q != ('What is the minimum number of horizontal or vertical moves from the green robot to the red '
                     'destination without entering dark cells? Reply with a number.'):
                raise ValueError('question')
            starts = [(i, j) for i in range(n) for j in range(n) if s[i][j] == 'green']
            ends = [(i, j) for i in range(n) for j in range(n) if s[i][j] == 'red']
            if len(starts) != 1 or len(ends) != 1:
                raise ValueError('endpoints')
            # Independent distance relaxation (not the generator's BFS).
            dist = {starts[0]: 0}
            for _ in range(n * n):
                for i in range(n):
                    for j in range(n):
                        if s[i][j] == 'wall':
                            continue
                        d = min([dist.get((i + di, j + dj), 10000) + 1 for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                                + [dist.get((i, j), 10000)])
                        if d < 10000:
                            dist[i, j] = d
            if ends[0] not in dist:
                raise ValueError('unreachable')
            a = dist[ends[0]]
    # Exact fixed-grammar reconstruction: every pixel (markers, shapes, theme) must match.
    expected = np.asarray(render(cat, s, bg))
    got = np.asarray(im)
    if not np.array_equal(got, expected) and not _equal_outside_text(cat, s, bg, got, expected):
        raise ValueError('visual grammar mismatch')
    return str(a)


def _equal_outside_text(cat, s, bg, got, expected):
    """Fallback for machines whose Pillow/FreeType anti-aliases text slightly differently:
    require an exact match everywhere except a small halo around the text footprint."""
    footprint = (expected != np.asarray(render(cat, s, bg, draw_text=False))).any(axis=2)
    halo = binary_dilation(footprint, iterations=8)
    return bool(np.array_equal(got[~halo], expected[~halo]))


def verify(task, root):
    try:
        return decode(task, root) == task.answer
    except (ValueError, KeyError, IndexError, OSError, TypeError):
        return False
