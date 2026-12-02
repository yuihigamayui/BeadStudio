"""新增的六类题材：建筑 / 交通 / 游戏道具 / 天文 / 海洋 / 昆虫。

风格和复杂度不在这里处理，由 catalog 层统一套用（见 styles.py）。
"""
from __future__ import annotations

import math
import random

from backend.blindbox.art import (
    Artwork, Canvas, build_palette, disc, ellipse, line, poly, rect, star,
)
from backend.blindbox.naming import title as _title


# ---------------------------------------------------------------- 建筑

def building(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['house', 'castle', 'torii', 'lighthouse'])
    cx = n / 2

    if kind == 'house':
        colors = build_palette(rng, hue=rng.choice([30.0, 20.0, 205.0]), accent_hue=40.0)
        canvas = Canvas(n)
        top, bottom = n * 0.46, n * 0.84
        canvas.paint(rect(n, cx - n * 0.28, top, cx + n * 0.28, bottom), colors['light'])
        canvas.paint(poly(n, [(cx - n * 0.35, top + n * 0.01), (cx, n * 0.18),
                              (cx + n * 0.35, top + n * 0.01)]), colors['main'])
        canvas.paint(rect(n, cx - n * 0.055, n * 0.60, cx + n * 0.055, bottom), colors['shade'])
        for side in (-1, 1):
            canvas.paint(rect(n, cx + side * n * 0.19 - n * 0.06, n * 0.53,
                              cx + side * n * 0.19 + n * 0.06, n * 0.65), colors['accent'])
        canvas.paint(rect(n, cx + n * 0.15, n * 0.22, cx + n * 0.22, n * 0.34), colors['shade'])
        noun, hue = '小屋', None
    elif kind == 'castle':
        colors = build_palette(rng, hue=rng.choice([215.0, 30.0]), accent_hue=355.0)
        canvas = Canvas(n)
        canvas.paint(rect(n, cx - n * 0.20, n * 0.34, cx + n * 0.20, n * 0.84), colors['light'])
        for side in (-1, 1):
            canvas.paint(rect(n, cx + side * n * 0.30 - n * 0.10, n * 0.46,
                              cx + side * n * 0.30 + n * 0.10, n * 0.84), colors['light'])
            for index in range(3):
                x = cx + side * n * 0.30 - n * 0.10 + index * n * 0.075
                canvas.paint(rect(n, x, n * 0.42, x + n * 0.045, n * 0.48), colors['light'])
        for index in range(4):
            x = cx - n * 0.20 + index * n * 0.10
            canvas.paint(rect(n, x, n * 0.30, x + n * 0.06, n * 0.36), colors['light'])
        canvas.paint(poly(n, [(cx, n * 0.10), (cx - n * 0.09, n * 0.30),
                              (cx + n * 0.09, n * 0.30)]), colors['accent'])
        canvas.paint(rect(n, cx - n * 0.04, n * 0.64, cx + n * 0.04, n * 0.84), colors['shade'])
        noun, hue = '城堡', None
    elif kind == 'torii':
        colors = build_palette(rng, hue=355.0)
        canvas = Canvas(n)
        for side in (-1, 1):
            canvas.paint(rect(n, cx + side * n * 0.22 - n * 0.055, n * 0.34,
                              cx + side * n * 0.22 + n * 0.055, n * 0.88), colors['main'])
        canvas.paint(poly(n, [(cx - n * 0.40, n * 0.26), (cx + n * 0.40, n * 0.26),
                              (cx + n * 0.36, n * 0.34), (cx - n * 0.36, n * 0.34)]), colors['main'])
        canvas.paint(rect(n, cx - n * 0.34, n * 0.42, cx + n * 0.34, n * 0.47), colors['main'])
        canvas.paint(rect(n, cx - n * 0.035, n * 0.34, cx + n * 0.035, n * 0.47), colors['shade'])
        noun, hue = '鸟居', 355.0
    else:
        colors = build_palette(rng, hue=205.0, accent_hue=50.0)
        canvas = Canvas(n)
        canvas.paint(poly(n, [(cx - n * 0.17, n * 0.40), (cx + n * 0.17, n * 0.40),
                              (cx + n * 0.11, n * 0.86), (cx - n * 0.11, n * 0.86)]), colors['light'])
        for index in range(3):
            y = n * (0.46 + index * 0.12)
            canvas.paint(rect(n, cx - n * 0.16 + index * n * 0.01, y,
                              cx + n * 0.16 - index * n * 0.01, y + n * 0.055), colors['main'])
        canvas.paint(rect(n, cx - n * 0.13, n * 0.30, cx + n * 0.13, n * 0.41), colors['shade'])
        canvas.paint(rect(n, cx - n * 0.07, n * 0.32, cx + n * 0.07, n * 0.39), colors['accent'])
        canvas.paint(poly(n, [(cx, n * 0.24), (cx + n * 0.20, n * 0.12),
                              (cx + n * 0.13, n * 0.32)]), colors['accent'])
        noun, hue = '灯塔', 205.0

    canvas.outline(colors['outline'])
    return Artwork('building', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 交通

def vehicle(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['car', 'rocket', 'boat'])
    cx = n / 2

    if kind == 'car':
        colors = build_palette(rng, hue=rng.choice([355.0, 210.0, 45.0]))
        canvas = Canvas(n)
        canvas.paint(rect(n, cx - n * 0.32, n * 0.50, cx + n * 0.32, n * 0.70), colors['main'])
        canvas.paint(poly(n, [(cx - n * 0.20, n * 0.50), (cx - n * 0.13, n * 0.36),
                              (cx + n * 0.14, n * 0.36), (cx + n * 0.22, n * 0.50)]), colors['main'])
        canvas.paint(poly(n, [(cx - n * 0.15, n * 0.48), (cx - n * 0.10, n * 0.39),
                              (cx + n * 0.11, n * 0.39), (cx + n * 0.17, n * 0.48)]), colors['light'])
        for side in (-1, 1):
            canvas.paint(disc(n, cx + side * n * 0.19, n * 0.72, n * 0.075), colors['shade'])
            canvas.paint(disc(n, cx + side * n * 0.19, n * 0.72, n * 0.032), colors['neutral'])
        canvas.paint(disc(n, cx + n * 0.30, n * 0.58, n * 0.028), colors['warm'])
        noun, hue = '小汽车', None
    elif kind == 'rocket':
        colors = build_palette(rng, hue=rng.choice([210.0, 355.0, 45.0]), accent_hue=20.0)
        canvas = Canvas(n)
        canvas.paint(poly(n, [(cx, n * 0.10), (cx - n * 0.14, n * 0.44),
                              (cx - n * 0.13, n * 0.70), (cx + n * 0.13, n * 0.70),
                              (cx + n * 0.14, n * 0.44)]), colors['neutral'])
        canvas.paint(disc(n, cx, n * 0.38, n * 0.085), colors['accent'])
        canvas.paint(disc(n, cx, n * 0.38, n * 0.05), colors['shade'])
        for side in (-1, 1):
            canvas.paint(poly(n, [(cx + side * n * 0.13, n * 0.52), (cx + side * n * 0.28, n * 0.74),
                                  (cx + side * n * 0.13, n * 0.70)]), colors['main'])
        canvas.paint(poly(n, [(cx - n * 0.07, n * 0.72), (cx + n * 0.07, n * 0.72),
                              (cx, n * 0.92)]), colors['warm'])
        noun, hue = '火箭', None
    else:
        colors = build_palette(rng, hue=205.0, accent_hue=355.0)
        canvas = Canvas(n)
        canvas.paint(poly(n, [(cx - n * 0.30, n * 0.62), (cx + n * 0.30, n * 0.62),
                              (cx + n * 0.20, n * 0.80), (cx - n * 0.20, n * 0.80)]), colors['shade'])
        canvas.paint(line(n, (cx, n * 0.62), (cx, n * 0.16), max(1, n * 0.025)), colors['shade'])
        canvas.paint(poly(n, [(cx + n * 0.02, n * 0.20), (cx + n * 0.26, n * 0.60),
                              (cx + n * 0.02, n * 0.60)]), colors['neutral'])
        canvas.paint(poly(n, [(cx - n * 0.03, n * 0.26), (cx - n * 0.22, n * 0.60),
                              (cx - n * 0.03, n * 0.60)]), colors['main'])
        canvas.paint(rect(n, cx - n * 0.34, n * 0.82, cx + n * 0.34, n * 0.87), colors['accent'])
        noun, hue = '帆船', 205.0

    canvas.outline(colors['outline'])
    return Artwork('vehicle', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 游戏道具

def game(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['sword', 'shield', 'potion'])
    cx = n / 2

    if kind == 'sword':
        colors = build_palette(rng, hue=210.0, accent_hue=45.0)
        canvas = Canvas(n)
        canvas.paint(poly(n, [(cx, n * 0.06), (cx - n * 0.055, n * 0.16),
                              (cx - n * 0.055, n * 0.60), (cx + n * 0.055, n * 0.60),
                              (cx + n * 0.055, n * 0.16)]), colors['neutral'])
        canvas.paint(rect(n, cx - n * 0.20, n * 0.60, cx + n * 0.20, n * 0.66), colors['accent'])
        canvas.paint(rect(n, cx - n * 0.035, n * 0.66, cx + n * 0.035, n * 0.86), colors['shade'])
        canvas.paint(disc(n, cx, n * 0.90, n * 0.05), colors['accent'])
        noun, hue = '长剑', 210.0
    elif kind == 'shield':
        colors = build_palette(rng, hue=rng.choice([210.0, 355.0, 125.0]), accent_hue=45.0)
        canvas = Canvas(n)
        canvas.paint(poly(n, [(cx - n * 0.26, n * 0.24), (cx + n * 0.26, n * 0.24),
                              (cx + n * 0.26, n * 0.56), (cx, n * 0.88),
                              (cx - n * 0.26, n * 0.56)]), colors['main'])
        canvas.paint(poly(n, [(cx - n * 0.19, n * 0.32), (cx + n * 0.19, n * 0.32),
                              (cx + n * 0.19, n * 0.55), (cx, n * 0.79),
                              (cx - n * 0.19, n * 0.55)]), colors['light'])
        canvas.paint(star(n, cx, n * 0.50, n * 0.13, n * 0.055), colors['accent'])
        noun, hue = '盾牌', None
    else:
        colors = build_palette(rng, hue=rng.choice([125.0, 280.0, 355.0]))
        canvas = Canvas(n)
        canvas.paint(rect(n, cx - n * 0.055, n * 0.18, cx + n * 0.055, n * 0.34), colors['light'])
        canvas.paint(rect(n, cx - n * 0.065, n * 0.14, cx + n * 0.065, n * 0.20), colors['shade'])
        canvas.paint(ellipse(n, cx, n * 0.58, n * 0.22, n * 0.24), colors['main'])
        canvas.paint(ellipse(n, cx, n * 0.64, n * 0.18, n * 0.16), colors['accent'])
        canvas.paint(disc(n, cx - n * 0.08, n * 0.50, max(1.2, n * 0.035)), colors['neutral'])
        canvas.paint(disc(n, cx, n * 0.74, max(1.0, n * 0.018)), colors['neutral'])
        noun, hue = '药水', None

    canvas.outline(colors['outline'])
    return Artwork('game', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 天文

def astro(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['planet', 'moon', 'comet'])
    cx = n / 2

    if kind == 'planet':
        colors = build_palette(rng, hue=rng.uniform(0, 360), background=True)
        canvas = Canvas(n)
        canvas.paint(rect(n, 0, 0, n, n), colors['bg'])
        canvas.paint(ellipse(n, cx, n * 0.52, n * 0.42, n * 0.11), colors['accent'])
        canvas.paint(disc(n, cx, n * 0.52, n * 0.24), colors['main'])
        canvas.paint(disc(n, cx - n * 0.07, n * 0.47, n * 0.06), colors['shade'])
        canvas.paint(disc(n, cx + n * 0.09, n * 0.60, n * 0.045), colors['shade'])
        for index in range(9):
            angle = index * math.tau / 9
            canvas.paint(disc(n, cx + math.cos(angle) * n * 0.40,
                              cx + math.sin(angle) * n * 0.40, max(1.0, n * 0.012)), colors['neutral'])
        noun, hue = '行星', None
    elif kind == 'moon':
        colors = build_palette(rng, hue=250.0, background=True)
        canvas = Canvas(n)
        canvas.paint(rect(n, 0, 0, n, n), colors['shade'])
        canvas.paint(disc(n, cx - n * 0.04, n * 0.46, n * 0.23), colors['neutral'])
        canvas.paint(disc(n, cx + n * 0.13, n * 0.38, n * 0.21), colors['shade'])
        for index in range(rng.randint(5, 8)):
            sx, sy = rng.uniform(n * 0.08, n * 0.92), rng.uniform(n * 0.08, n * 0.86)
            canvas.paint({(int(sx), int(sy)), (int(sx) - 1, int(sy)), (int(sx) + 1, int(sy)),
                          (int(sx), int(sy) - 1), (int(sx), int(sy) + 1)}, colors['light'])
        for index in range(rng.randint(2, 4)):
            canvas.paint(disc(n, rng.uniform(n * 0.1, n * 0.9), rng.uniform(n * 0.1, n * 0.8),
                              max(1.0, n * 0.014)), colors['neutral'])
        noun, hue = '月夜', 250.0
    else:
        colors = build_palette(rng, hue=205.0, accent_hue=45.0, background=True)
        canvas = Canvas(n)
        canvas.paint(rect(n, 0, 0, n, n), colors['bg'])
        canvas.paint(disc(n, n * 0.66, n * 0.30, n * 0.10), colors['neutral'])
        canvas.paint(poly(n, [(n * 0.60, n * 0.34), (n * 0.06, n * 0.60),
                              (n * 0.60, n * 0.26)]), colors['accent'])
        canvas.paint(poly(n, [(n * 0.64, n * 0.30), (n * 0.14, n * 0.52),
                              (n * 0.64, n * 0.24)]), colors['light'])
        for index in range(5):
            canvas.paint(disc(n, rng.uniform(0, n), rng.uniform(0, n * 0.7),
                              max(1.0, n * 0.010)), colors['neutral'])
        noun, hue = '彗星', 205.0

    return Artwork('astro', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 海洋

def sea(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['fish', 'jellyfish', 'shell'])
    cx = n / 2

    if kind == 'fish':
        colors = build_palette(rng, hue=rng.choice([25.0, 200.0, 330.0]), accent_hue=50.0)
        canvas = Canvas(n)
        canvas.paint(ellipse(n, cx - n * 0.02, n * 0.52, n * 0.28, n * 0.19), colors['main'])
        canvas.paint(poly(n, [(cx + n * 0.24, n * 0.52), (cx + n * 0.42, n * 0.36),
                              (cx + n * 0.42, n * 0.68)]), colors['accent'])
        canvas.paint(poly(n, [(cx - n * 0.02, n * 0.34), (cx + n * 0.10, n * 0.18),
                              (cx + n * 0.16, n * 0.36)]), colors['accent'])
        canvas.paint(disc(n, cx - n * 0.16, n * 0.46, max(1.4, n * 0.035)), colors['outline'])
        canvas.paint(disc(n, cx - n * 0.16, n * 0.46, max(1.0, n * 0.016)), colors['neutral'])
        for index in range(3):
            canvas.paint(rect(n, cx + n * 0.02 + index * n * 0.07, n * 0.40,
                              cx + n * 0.05 + index * n * 0.07, n * 0.64), colors['shade'])
        noun, hue = '小鱼', None
    elif kind == 'jellyfish':
        colors = build_palette(rng, hue=rng.choice([285.0, 200.0, 330.0]))
        canvas = Canvas(n)
        canvas.paint(ellipse(n, cx, n * 0.42, n * 0.24, n * 0.20), colors['main'])
        canvas.paint(ellipse(n, cx, n * 0.36, n * 0.18, n * 0.12), colors['light'])
        for index in range(5):
            x = cx - n * 0.18 + index * n * 0.09
            canvas.paint(line(n, (x, n * 0.58), (x + n * 0.02, n * 0.86), max(1, n * 0.022)),
                         colors['accent'])
        noun, hue = '水母', None
    else:
        colors = build_palette(rng, hue=rng.choice([20.0, 330.0]))
        canvas = Canvas(n)
        canvas.paint(poly(n, [(cx, n * 0.80), (cx - n * 0.26, n * 0.38),
                              (cx - n * 0.16, n * 0.20), (cx, n * 0.14),
                              (cx + n * 0.16, n * 0.20), (cx + n * 0.26, n * 0.38)]), colors['main'])
        for index in range(5):
            angle = -math.pi / 2 + (index - 2) * 0.30
            canvas.paint(line(n, (cx, n * 0.80),
                              (cx + math.cos(angle) * n * 0.26, n * 0.80 + math.sin(angle) * n * 0.30),
                              max(1, n * 0.018)), colors['light'])
        canvas.paint(disc(n, cx, n * 0.76, max(1.2, n * 0.03)), colors['accent'])
        noun, hue = '贝壳', None

    canvas.outline(colors['outline'])
    return Artwork('sea', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 昆虫

def insect(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['butterfly', 'bee', 'ladybug'])
    cx = n / 2

    if kind == 'butterfly':
        colors = build_palette(rng, hue=rng.choice([280.0, 200.0, 35.0]), accent_hue=45.0)
        canvas = Canvas(n)
        for side in (-1, 1):
            canvas.paint(ellipse(n, cx + side * n * 0.21, n * 0.36, n * 0.15, n * 0.13), colors['main'])
            canvas.paint(ellipse(n, cx + side * n * 0.18, n * 0.64, n * 0.11, n * 0.10), colors['accent'])
            canvas.paint(disc(n, cx + side * n * 0.21, n * 0.36, max(1.2, n * 0.032)), colors['light'])
            canvas.paint(disc(n, cx + side * n * 0.18, n * 0.64, max(1.0, n * 0.022)), colors['light'])
        canvas.paint(ellipse(n, cx, n * 0.52, n * 0.026, n * 0.25), colors['shade'])
        canvas.paint(disc(n, cx, n * 0.29, max(1.2, n * 0.028)), colors['shade'])
        for side in (-1, 1):
            canvas.paint(line(n, (cx, n * 0.30), (cx + side * n * 0.09, n * 0.16),
                              max(1, n * 0.016)), colors['shade'])
            canvas.paint(disc(n, cx + side * n * 0.09, n * 0.15, max(1.0, n * 0.018)), colors['shade'])
        noun, hue = '蝴蝶', None
    elif kind == 'bee':
        colors = build_palette(rng, hue=45.0, accent_hue=210.0)
        canvas = Canvas(n)
        canvas.paint(ellipse(n, cx, n * 0.58, n * 0.22, n * 0.16), colors['main'])
        for index in range(2):
            canvas.paint(rect(n, cx - n * 0.06 + index * n * 0.12, n * 0.44,
                              cx - n * 0.02 + index * n * 0.12, n * 0.72), colors['outline'])
        canvas.paint(ellipse(n, cx - n * 0.06, n * 0.40, n * 0.10, n * 0.07), colors['light'])
        canvas.paint(ellipse(n, cx + n * 0.08, n * 0.38, n * 0.09, n * 0.06), colors['light'])
        canvas.paint(disc(n, cx + n * 0.20, n * 0.62, max(1.0, n * 0.02)), colors['outline'])
        canvas.paint(line(n, (cx - n * 0.05, n * 0.44), (cx - n * 0.10, n * 0.32),
                          max(1, n * 0.014)), colors['outline'])
        noun, hue = '蜜蜂', 45.0
    else:
        colors = build_palette(rng, hue=355.0, accent_hue=90.0)
        canvas = Canvas(n)
        canvas.paint(ellipse(n, cx, n * 0.56, n * 0.24, n * 0.22), colors['main'])
        canvas.paint(ellipse(n, cx, n * 0.56, n * 0.24, n * 0.10), colors['main'])
        canvas.paint(rect(n, cx - n * 0.005, n * 0.34, cx + n * 0.005, n * 0.78), colors['outline'])
        for cell in [(cx - n * 0.12, n * 0.46), (cx + n * 0.12, n * 0.46),
                     (cx - n * 0.14, n * 0.62), (cx + n * 0.14, n * 0.62)]:
            canvas.paint(disc(n, cell[0], cell[1], max(1.3, n * 0.045)), colors['outline'])
        canvas.paint(ellipse(n, cx, n * 0.30, n * 0.10, n * 0.08), colors['outline'])
        noun, hue = '瓢虫', 355.0

    canvas.outline(colors['outline'])
    return Artwork('insect', _title(rng, noun, hue), canvas.cells, n, tags=[noun])
