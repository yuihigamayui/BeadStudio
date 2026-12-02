"""场景合成：把多个元素放进同一张图纸。

之前的图都是「一个主体 + 描边」，看起来当然单一。这里补上组合：
同一张图里放 2–3 个主体，再铺天空/地面/海面、气泡、星星、草地这些陪衬。
复杂度直接决定元素数量，而不是只限色数。
"""
from __future__ import annotations

import random

from backend.blindbox.art import Artwork, Canvas, build_palette, disc, ellipse, poly, rect
from backend.blindbox.generators import GENERATORS

GROUND = {'animal', 'plant', 'person', 'insect'}
SEA = {'sea'}
TABLE = {'food'}
STAGE = {'festival', 'game', 'building', 'vehicle'}

ARCHETYPES = {
    'ground': GROUND,
    'sea': SEA,
    'table': TABLE,
    'stage': STAGE,
}

# 复杂度 -> 主体数量
SUBJECTS = {1: 1, 2: 2, 3: 3}
SUB_SCALE = {1: 0.68, 2: 0.54, 3: 0.46}
SLOTS = {
    1: [0.50],
    2: [0.26, 0.74],
    3: [0.18, 0.50, 0.82],
}
BASELINE = {1: 0.74, 2: 0.78, 3: 0.80}


def archetype_of(category: str) -> str | None:
    for name, members in ARCHETYPES.items():
        if category in members:
            return name
    return None


def paste(canvas: Canvas, cells: dict, ox: int, oy: int) -> None:
    for (x, y), color in cells.items():
        target = (x + ox, y + oy)
        if 0 <= target[0] < canvas.n and 0 <= target[1] < canvas.n:
            canvas.cells[target] = color


def _sky(canvas: Canvas, n: int, rng: random.Random, palette: dict) -> float:
    horizon = n * rng.uniform(0.70, 0.78)
    canvas.paint(rect(n, 0, 0, n, horizon), palette['light'])
    for _ in range(rng.randint(1, 3)):
        cx, cy = rng.uniform(n * 0.15, n * 0.85), rng.uniform(n * 0.08, n * 0.30)
        canvas.paint(ellipse(n, cx, cy, n * rng.uniform(0.10, 0.16), n * 0.055), palette['neutral'])
    canvas.paint(disc(n, n * 0.82, n * 0.14, n * 0.055), palette['warm'])
    canvas.paint(rect(n, 0, horizon, n, n), palette['accent'])
    for _ in range(rng.randint(4, 8)):
        gx = rng.uniform(0, n)
        canvas.paint(rect(n, gx, horizon - n * 0.02, gx + max(1, n * 0.02), horizon), palette['main'])
    return horizon


def _sea(canvas: Canvas, n: int, rng: random.Random, palette: dict) -> float:
    bands = 3
    for index in range(bands):
        canvas.paint(rect(n, 0, n * index / bands, n, n * (index + 1) / bands),
                     [palette['light'], palette['neutral'], palette['light']][index])
    canvas.paint(rect(n, 0, n * 0.82, n, n), palette['accent'])
    for _ in range(rng.randint(3, 7)):
        bx, by = rng.uniform(0, n), rng.uniform(0, n * 0.7)
        canvas.paint(disc(n, bx, by, max(1.2, n * rng.uniform(0.012, 0.024))), palette['neutral'])
    return n * 0.82


def _stage(canvas: Canvas, n: int, rng: random.Random, palette: dict) -> float:
    """舞台：暗背景 + 地板 + 两道光，适合节日/道具/建筑这类「陈列」题材。"""
    canvas.paint(rect(n, 0, 0, n, n * 0.74), palette['shade'])
    canvas.paint(rect(n, 0, n * 0.74, n, n), palette['main'])
    canvas.paint(rect(n, 0, n * 0.74, n, n * 0.765), palette['light'])
    for side in (-1, 1):
        canvas.paint(poly(n, [(n / 2 + side * n * 0.10, n * 0.02),
                              (n / 2 + side * n * 0.34, n * 0.72),
                              (n / 2 + side * n * 0.20, n * 0.72)]), palette['accent'])
    for _ in range(rng.randint(5, 9)):
        canvas.paint(disc(n, rng.uniform(0, n), rng.uniform(0, n * 0.6),
                          max(1.0, n * 0.012)), palette['neutral'])
    return n * 0.73


def _table(canvas: Canvas, n: int, rng: random.Random, palette: dict) -> float:
    canvas.paint(rect(n, 0, 0, n, n * 0.72), palette['light'])
    canvas.paint(rect(n, 0, n * 0.72, n, n), palette['shade'])
    canvas.paint(rect(n, 0, n * 0.72, n, n * 0.745), palette['main'])
    return n * 0.72


def scene(category: str, size: int, seed: int, complexity: int,
          background: bool = True) -> Artwork | None:
    """返回组合场景；该题材没有场景模板时返回 None，调用方退回单主体。

    background=False 时不铺天空/海面/桌面，留给风格自己填底色（霓虹、复古）。
    """
    archetype = archetype_of(category)
    if archetype is None:
        return None

    rng = random.Random(seed ^ 0x5EED)
    canvas = Canvas(size)
    anchor = size * BASELINE.get(complexity, 0.74)
    if background:
        if archetype == 'ground':
            palette = build_palette(rng, hue=rng.choice([95.0, 200.0, 35.0]), accent_hue=110.0)
            anchor = _sky(canvas, size, rng, palette)
        elif archetype == 'sea':
            palette = build_palette(rng, hue=205.0, accent_hue=150.0)
            anchor = _sea(canvas, size, rng, palette)
        elif archetype == 'stage':
            palette = build_palette(rng, hue=rng.choice([275.0, 210.0, 350.0]), accent_hue=45.0,
                                    background=True)
            anchor = _stage(canvas, size, rng, palette)
        else:
            palette = build_palette(rng, hue=35.0, accent_hue=200.0)
            anchor = _table(canvas, size, rng, palette)
    else:
        palette = build_palette(rng, hue=rng.choice([210.0, 300.0, 20.0]), accent_hue=110.0)

    count = SUBJECTS.get(complexity, 2)
    sub = max(12, int(size * SUB_SCALE.get(complexity, 0.5)))
    baseline = anchor

    titles = []
    for index, center in enumerate(SLOTS[count][:count]):
        art = GENERATORS[category](random.Random(seed + index * 977), sub)
        titles.append(art.title)
        ox = int(center * size - sub / 2)
        oy = int(baseline - sub)
        paste(canvas, art.cells, ox, oy)

    # 陪衬：复杂度越高，点缀越多
    if complexity >= 3:
        for _ in range(rng.randint(4, 8)):
            dx, dy = rng.uniform(0, size), rng.uniform(0, size * 0.55)
            canvas.paint(disc(size, dx, dy, max(1.0, size * 0.012)), palette['neutral'])
        for _ in range(rng.randint(3, 5)):
            fx = rng.uniform(0, size)
            canvas.paint(disc(size, fx, size * 0.80, max(1.2, size * 0.018)), palette['warm'])
    elif complexity >= 2:
        for _ in range(rng.randint(2, 4)):
            dx, dy = rng.uniform(0, size), rng.uniform(0, size * 0.5)
            canvas.paint(disc(size, dx, dy, max(1.0, size * 0.012)), palette['neutral'])

    title = titles[0] if len(titles) == 1 else f'{titles[0]}和伙伴'
    return Artwork(category, title, canvas.cells, size, tags=['scene', archetype])
