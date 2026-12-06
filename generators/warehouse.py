"""Warehouse visual task factory: seeded generators for six image families.

Every task is an (image, question, answer) triple plus an answer-changing
counterfactual pair. Rendering is deterministic; answers are re-derived from
pixels by validation/warehouse.py without reading task metadata.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from core.task import Task
import random
from collections import deque

GENERATOR_VERSION = 'final-1'
PACKAGE_COLORS = ['red', 'blue', 'green', 'orange', 'purple', 'teal']
COL = {'red': '#c43d42', 'blue': '#2469ae', 'green': '#23845d', 'orange': '#d68a24',
       'purple': '#7a4fa3', 'teal': '#2a9d9f', 'empty': '#ffffff', 'wall': '#343d49'}
PRODUCTS = ['Motors', 'Sensors', 'Valves', 'Cables', 'Relays']
# Background themes are a real visual-variation axis. The validator reads the theme
# from a pixel and rebuilds the exact image, so every theme stays verifiable.
THEMES = [(255, 255, 255), (244, 247, 251), (250, 245, 236), (238, 247, 242)]
CATEGORIES = ('counting', 'spatial', 'chart', 'grid', 'pattern', 'maze')
LEVELS = ('easy', 'medium', 'hard')


def levels_for(category):
    return ('expert',) if category == 'maze' else LEVELS


def font(n):
    return ImageFont.load_default(size=n)


def text(d, xy, s, n=18, anchor='mm'):
    if not getattr(d, 'vd_text', True):
        return
    d.text(xy, s, font=font(n), fill='#172b40', anchor=anchor)


def frame(category, bg, draw_text=True):
    im = Image.new('RGB', (640, 480), bg)
    d = ImageDraw.Draw(im)
    d.vd_text = draw_text
    text(d, (320, 25), {'counting': 'Warehouse inventory audit', 'spatial': 'Shelf positioning audit',
                        'chart': 'Warehouse inventory by product', 'grid': 'Storage rack location',
                        'pattern': 'Packaging line sequence', 'maze': 'Warehouse robot route'}[category], 24)
    return im, d


def box(d, x, y, c):
    d.rectangle((x, y, x + 48, y + 42), fill=COL[c], outline='#172b40', width=2)
    d.line((x + 24, y + 3, x + 24, y + 12), fill='white', width=3)
    d.rectangle((x + 8, y + 28, x + 19, y + 34), fill='white')


def route(g):
    n = len(g)
    start = next((i, j) for i in range(n) for j in range(n) if g[i][j] == 'green')
    end = next((i, j) for i in range(n) for j in range(n) if g[i][j] == 'red')
    q = deque([(start, 0)])
    seen = {start}
    while q:
        (i, j), v = q.popleft()
        if (i, j) == end:
            return v
        for a, b in [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]:
            if 0 <= a < n and 0 <= b < n and g[a][b] != 'wall' and (a, b) not in seen:
                seen.add((a, b))
                q.append(((a, b), v + 1))


def render(cat, s, bg=THEMES[0], draw_text=True):
    im, d = frame(cat, bg, draw_text)
    if cat in ('counting', 'spatial', 'pattern'):
        for i, c in enumerate(s):
            x = 40 + (i % 8) * 72
            y = 100 + (i // 8) * 110
            if c == 'empty':
                d.rectangle((x, y, x + 48, y + 42), outline='#172b40', width=2)
                text(d, (x + 24, y + 21), '?', 25)
            else:
                box(d, x, y, c)
        for row in range((len(s) + 7) // 8):
            d.line((30, 150 + row * 110, 610, 150 + row * 110), fill='#8796a5', width=4)
    elif cat == 'chart':
        text(d, (320, 455), 'Product category / units in stock', 16)
        for v in range(0, 101, 20):
            y = 400 - v * 3
            d.line((65, y, 610, y), fill='#dce3e9')
            text(d, (55, y), str(v), 14, 'rm')
        d.line((65, 95, 65, 400, 610, 400), fill='#172b40', width=2)
        for i, v in enumerate(s):
            x = 85 + i * 105
            d.rectangle((x, 400 - v * 3, x + 52, 399), fill=COL['blue'])
            text(d, (x + 26, 420), PRODUCTS[i], 14)
    else:
        n = len(s)
        size = 48 if cat == 'maze' else 65
        x0 = 150
        y0 = 75
        for i, row in enumerate(s):
            for j, c in enumerate(row):
                x = x0 + j * size
                y = y0 + i * size
                d.rectangle((x, y, x + size, y + size), fill=COL[c], outline='#172b40', width=2)
                if cat == 'grid' and c != 'empty':
                    d.rectangle((x + 8, y + 8, x + size - 8, y + size - 8), outline='white', width=2)
        if cat == 'grid':
            for j in range(n):
                text(d, (x0 + j * size + size // 2, 60), str(j + 1), 15)
            for i in range(n):
                text(d, (130, y0 + i * size + size // 2), str(i + 1), 15)
        else:
            text(d, (320, 440), 'Green: robot   Red: destination   Dark: blocked aisle', 16)
    return im


def _other(rng, pool, avoid):
    return rng.choice([c for c in pool if c != avoid])


def generate(root, cat, level, seed):
    """Return (original, counterfactual) Task objects and write both PNGs under root/images."""
    rng = random.Random(f'{cat}:{level}:{seed}')
    l = ['easy', 'medium', 'hard', 'expert'].index(level)
    theme = rng.randrange(len(THEMES))
    bg = THEMES[theme]
    if cat == 'counting':
        # Difficulty: more packages AND a larger colour palette (more distractor colours).
        pool = PACKAGE_COLORS[:4 + l]
        s = [rng.choice(pool) for _ in range(8 + 4 * l)]
        c = rng.choice(pool)
        q = f'How many {c} packages are on the shelves?'
        a = s.count(c)
        b = s.copy()
        i = rng.randrange(len(s))
        b[i] = c if b[i] != c else _other(rng, pool, c)
        ans = b.count(c)
    elif cat == 'spatial':
        # Difficulty: more shelf slots and a longer left-offset (1, 2, 3 positions).
        n = 4 + l
        step = 1 + l
        s = rng.sample(PACKAGE_COLORS, n)
        idx = rng.randrange(step, n)
        q = f'What color package is {step} position(s) left of the {s[idx]} package?'
        a = s[idx - step]
        b = s.copy()
        j = rng.choice([k for k in range(n) if k not in (idx, idx - step)])
        b[j], b[idx - step] = b[idx - step], b[j]
        ans = b[idx - step]
    elif cat == 'chart':
        # Difficulty is a different reasoning operation: argmax, difference, 3-way sum.
        s = rng.sample(range(10, 100, 5), 5)
        order = sorted(range(5), key=lambda k: -s[k])
        b = s.copy()
        if l == 0:
            q = 'Which product has the most units in stock?'
            a = PRODUCTS[order[0]]
            b[order[0]] = rng.choice(range(10, s[order[1]], 5))
            ans = PRODUCTS[max(range(5), key=lambda k: b[k])]
        elif l == 1:
            i, j = rng.sample(range(5), 2)
            q = f'How many units of {PRODUCTS[i]} minus {PRODUCTS[j]} are in stock?'
            a = s[i] - s[j]
            b[i] = rng.choice([v for v in range(10, 100, 5) if v != s[i]])
            ans = b[i] - b[j]
        else:
            idxs = sorted(rng.sample(range(5), 3))
            names = ', '.join(PRODUCTS[k] for k in idxs[:2]) + ' and ' + PRODUCTS[idxs[2]]
            q = f'What is the total number of units of {names} in stock?'
            a = sum(s[k] for k in idxs)
            k = rng.choice(idxs)
            b[k] = rng.choice([v for v in range(10, 100, 5) if v != s[k]])
            ans = sum(b[m] for m in idxs)
    elif cat == 'grid':
        # Difficulty: larger rack plus more distractor packages.
        n = 3 + min(l, 2)
        s = [['empty'] * n for _ in range(n)]
        cells = [(i, j) for i in range(n) for j in range(n)]
        rng.shuffle(cells)
        ri, rj = cells[0]
        s[ri][rj] = 'red'
        for i, j in cells[1:1 + (2, 4, 6)[l]]:
            s[i][j] = rng.choice(['blue', 'green', 'orange'])
        q = 'Give the row,column of the red package in the storage rack.'
        a = f'{ri + 1},{rj + 1}'
        b = [row.copy() for row in s]
        free = [(i, j) for i, j in cells if s[i][j] == 'empty']
        ni, nj = rng.choice(free)
        b[ri][rj] = 'empty'
        b[ni][nj] = 'red'
        ans = f'{ni + 1},{nj + 1}'
    elif cat == 'pattern':
        # Difficulty: longer period (3,4,5) and a larger colour palette (4,5,6).
        p = 3 + l
        pool = PACKAGE_COLORS[:4 + l]
        unit = [rng.choice(pool) for _ in range(p)]
        while len(set(unit)) < 2 or any(p % d == 0 and unit == unit[:d] * (p // d) for d in range(1, p)):
            unit = [rng.choice(pool) for _ in range(p)]
        s = unit * 3
        idx = rng.randrange(len(s))
        a = s[idx]
        s[idx] = 'empty'
        q = f'The packaging sequence repeats every {p} positions. What color replaces the question mark?'
        b = s.copy()
        ans = _other(rng, pool, a)
        for j in range(idx % p, len(s), p):
            if j != idx:
                b[j] = ans
    else:
        n = 7
        q = ('What is the minimum number of horizontal or vertical moves from the green robot to the red '
             'destination without entering dark cells? Reply with a number.')
        for _ in range(5000):
            density = rng.choice((.2, .25, .3))
            s = [['wall' if rng.random() < density else 'empty' for j in range(n)] for i in range(n)]
            start, end = rng.sample([(i, j) for i in range(n) for j in range(n)], 2)
            s[start[0]][start[1]] = 'green'
            s[end[0]][end[1]] = 'red'
            a = route(s)
            if a is None or a < 6:
                continue
            cells = [(i, j) for i in range(n) for j in range(n) if s[i][j] in ('wall', 'empty')]
            rng.shuffle(cells)
            for i, j in cells:
                b = [row.copy() for row in s]
                b[i][j] = 'wall' if s[i][j] == 'empty' else 'empty'
                ans = route(b)
                if ans is not None and ans != a:
                    break
            else:
                continue
            break
        else:
            raise ValueError('No route pair')
    out = []
    (Path(root) / 'images').mkdir(parents=True, exist_ok=True)
    for variant, scene, answer in [('original', s, a), ('counterfactual', b, ans)]:
        ident = f'warehouse-{cat}-{level}-{seed}' + ('' if variant == 'original' else '-counterfactual')
        rel = f'images/{ident}.png'
        render(cat, scene, bg).save(Path(root) / rel)
        out.append(Task(ident, cat, level, seed, q, str(answer), rel,
                        {'domain': 'warehouse', 'pair_id': ident.removesuffix('-counterfactual'), 'theme': theme},
                        variant))
    return out
