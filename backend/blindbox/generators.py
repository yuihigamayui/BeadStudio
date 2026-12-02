"""八个分类的图纸生成器。

每个生成器只依赖 (rng, size)，输出 Artwork。参数化程度刻意做得高：
同一分类连抽十次，应该十次都不一样，但仍然「一眼看得出是什么」。

颜色一律取自 MARD 色卡；会按题材给语义色相（南瓜是橙的、仙人掌是绿的），
否则随机色相下会出现紫色南瓜这种不该出现的结果。
"""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw, ImageFont

from backend.blindbox.art import (
    Artwork, Canvas, build_palette, disc, ellipse, heart_mask, line, poly, rect, star,
)
from backend.blindbox.naming import title as _title


# ---------------------------------------------------------------- 构图辅助

def _with_badge(subject: Canvas, n: int, colors: dict, rng: random.Random, dots: int = 12) -> Canvas:
    """圆形底卡 + 点状环：让主体像一张贴纸，而不是浮在空白里。"""
    base = Canvas(n)
    center = n / 2
    base.paint(disc(n, center, center, n * 0.465), colors['light'])
    base.paint(disc(n, center, center, n * 0.425), colors['neutral'])
    base.dot_ring(center, center, n * 0.446, colors['accent'], dots, max(1.0, n * 0.014))
    base.overlay(subject)
    return base


def _sparkles(canvas: Canvas, n: int, colors: dict, rng: random.Random, count: int) -> None:
    for _ in range(count):
        angle = rng.uniform(0, math.tau)
        radius = n * rng.uniform(0.32, 0.44)
        canvas.paint(disc(n, n / 2 + math.cos(angle) * radius,
                          n / 2 + math.sin(angle) * radius, max(1.0, n * 0.014)),
                     colors['neutral'])




# ---------------------------------------------------------------- 动物

def animal(rng: random.Random, n: int) -> Artwork:
    hue = rng.uniform(0, 360)
    colors = build_palette(rng, hue=hue)
    canvas = Canvas(n)
    cx, cy = n / 2, n * 0.57
    rx, ry = n * 0.30, n * 0.26
    ears = rng.choice(['round', 'round', 'pointy', 'long'])
    patch = rng.random() < 0.28
    stripes = rng.random() < 0.25

    if ears == 'round':
        for side in (-1, 1):
            canvas.paint(disc(n, cx + side * rx * 0.66, cy - ry * 0.92, n * 0.105), colors['main'])
            canvas.paint(disc(n, cx + side * rx * 0.66, cy - ry * 0.92, n * 0.055), colors['warm'])
        noun = '小熊'
    elif ears == 'pointy':
        for side in (-1, 1):
            points = [
                (cx + side * rx * 0.94, cy - ry * 0.30),
                (cx + side * rx * 0.42, cy - ry * 1.42),
                (cx + side * rx * 0.10, cy - ry * 0.52),
            ]
            canvas.paint(poly(n, points), colors['main'])
            inner = [(cx + side * rx * 0.78, cy - ry * 0.48),
                     (cx + side * rx * 0.45, cy - ry * 1.16),
                     (cx + side * rx * 0.26, cy - ry * 0.56)]
            canvas.paint(poly(n, inner), colors['warm'])
        noun = '小狐狸'
    else:
        for side in (-1, 1):
            canvas.paint(ellipse(n, cx + side * rx * 0.48, cy - ry * 1.30, n * 0.075, n * 0.22),
                         colors['main'])
            canvas.paint(ellipse(n, cx + side * rx * 0.48, cy - ry * 1.30, n * 0.032, n * 0.15),
                         colors['warm'])
        noun = '小兔'

    if patch:
        canvas.paint(ellipse(n, cx - rx * 0.40, cy - ry * 0.12, rx * 0.40, ry * 0.46), colors['shade'])
        noun = '小熊猫'

    canvas.paint(ellipse(n, cx, cy, rx, ry), colors['main'])

    if stripes:
        for index in range(3):
            y = cy - ry * 0.78 + index * n * 0.055
            canvas.paint(rect(n, cx - rx * 0.30, y, cx + rx * 0.30, y + max(1, n * 0.025)), colors['shade'])

    canvas.paint(ellipse(n, cx, cy + ry * 0.44, rx * 0.54, ry * 0.30), colors['neutral'])

    style = rng.choice(['dot', 'oval', 'oval', 'sleepy'])
    for side in (-1, 1):
        ex, ey = cx + side * rx * 0.40, cy - ry * 0.10
        if style == 'sleepy':
            canvas.paint(line(n, (ex - n * 0.055, ey), (ex + n * 0.055, ey), max(1, n * 0.035)),
                         colors['outline'])
            continue
        radius = max(1.0, n * (0.052 if style == 'dot' else 0.045))
        canvas.paint(disc(n, ex, ey, radius), colors['outline'])
        if style == 'oval' and radius >= 1.6:
            canvas.paint(disc(n, ex - radius * 0.3, ey - radius * 0.35, max(1.0, radius * 0.35)),
                         colors['neutral'])

    canvas.paint(poly(n, [(cx, cy + ry * 0.30), (cx - n * 0.035, cy + ry * 0.13),
                          (cx + n * 0.035, cy + ry * 0.13)]), colors['outline'])
    for side in (-1, 1):
        canvas.paint(line(n, (cx, cy + ry * 0.30), (cx + side * n * 0.05, cy + ry * 0.48),
                          max(1, n * 0.028)), colors['outline'])
    if rng.random() < 0.7:
        for side in (-1, 1):
            canvas.paint(disc(n, cx + side * rx * 0.72, cy + ry * 0.32, max(1.0, n * 0.055)),
                         colors['warm'])

    canvas.bevel(colors['shade'], colors['light'], target=colors['main'])
    canvas.outline(colors['outline'])
    _sparkles(canvas, n, colors, rng, rng.randint(2, 3))
    if rng.random() < 0.45:
        canvas = _with_badge(canvas, n, colors, rng)
    return Artwork('animal', _title(rng, noun, hue), canvas.cells, n, tags=[noun, style, ears])


# ---------------------------------------------------------------- 食物

def food(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['icecream', 'icecream', 'cupcake', 'strawberry', 'donut'])
    cx = n / 2

    if kind == 'icecream':
        # 蛋筒固定饼干色、冰淇淋球限定在几个甜品味色相，否则容易读成「一棵树」
        colors = build_palette(rng, hue=rng.choice([195.0, 320.0, 20.0, 95.0, 265.0]))
        cone = build_palette(rng, hue=32.0)
        canvas = Canvas(n)
        top, bottom = n * 0.48, n * 0.92
        canvas.paint(poly(n, [(cx - n * 0.19, top), (cx + n * 0.19, top), (cx, bottom)]),
                     cone['shade'])
        canvas.paint(rect(n, cx - n * 0.19, top - n * 0.015, cx + n * 0.19, top + n * 0.02),
                     cone['main'])
        for index in range(3):
            x = cx - n * 0.13 + index * n * 0.10
            canvas.paint(line(n, (x, top + n * 0.05), (x + n * 0.05, bottom - n * 0.04),
                              max(1, n * 0.012)), cone['light'])
        canvas.paint(disc(n, cx, top - n * 0.02, n * 0.20), colors['main'])
        canvas.paint(disc(n, cx + n * 0.05, top - n * 0.15, n * 0.115), colors['accent'])
        canvas.paint(disc(n, cx - n * 0.03, top - n * 0.25, max(1.5, n * 0.032)), colors['warm'])
        noun, hue = '冰淇淋', None
    elif kind == 'cupcake':
        colors = build_palette(rng)
        canvas = Canvas(n)
        top, bottom = n * 0.52, n * 0.90
        canvas.paint(poly(n, [(cx - n * 0.22, top), (cx + n * 0.22, top),
                              (cx + n * 0.15, bottom), (cx - n * 0.15, bottom)]), colors['shade'])
        for index in range(4):
            x = cx - n * 0.16 + index * n * 0.11
            canvas.paint(line(n, (x, top + n * 0.02), (x - n * 0.02, bottom - n * 0.03),
                              max(1, n * 0.012)), colors['light'])
        canvas.paint(ellipse(n, cx, top - n * 0.02, n * 0.25, n * 0.14), colors['main'])
        for index in range(3):
            canvas.paint(disc(n, cx - n * 0.15 + index * n * 0.15, top - n * 0.11, n * 0.075),
                         colors['main'])
        canvas.paint(disc(n, cx + n * 0.07, top - n * 0.22, max(1.5, n * 0.05)), colors['accent'])
        noun, hue = '纸杯蛋糕', None
    elif kind == 'strawberry':
        colors = build_palette(rng, hue=355.0, accent_hue=120.0)
        canvas = Canvas(n)
        canvas.paint(heart_mask(n, cx, n * 0.62, n * 0.27), colors['main'])
        for index in range(7):
            angle = rng.uniform(0, math.tau)
            radius = rng.uniform(0.25, 0.72) * n * 0.22
            canvas.paint(disc(n, cx + math.cos(angle) * radius, n * 0.62 + math.sin(angle) * radius,
                              max(1.0, n * 0.018)), colors['neutral'])
        canvas.paint(poly(n, [(cx, n * 0.24), (cx - n * 0.14, n * 0.36),
                              (cx - n * 0.06, n * 0.32), (cx, n * 0.40),
                              (cx + n * 0.06, n * 0.32), (cx + n * 0.14, n * 0.36)]), colors['accent'])
        noun, hue = '草莓', 355.0
    else:
        colors = build_palette(rng)
        canvas = Canvas(n)
        canvas.paint(disc(n, cx, n * 0.55, n * 0.30), colors['main'])
        canvas.clear(disc(n, cx, n * 0.55, n * 0.115))
        canvas.paint(ellipse(n, cx - n * 0.02, n * 0.42, n * 0.30, n * 0.15), colors['accent'])
        canvas.clear(disc(n, cx, n * 0.55, n * 0.115))
        for index in range(12):
            angle = rng.uniform(0, math.tau)
            radius = rng.uniform(0.16, 0.28) * n
            canvas.paint(disc(n, cx + math.cos(angle) * radius, n * 0.55 + math.sin(angle) * radius,
                              max(1.0, n * 0.015)), colors['light'])
        noun, hue = '甜甜圈', None

    canvas.bevel(colors['shade'], colors['light'], target=colors['main'])
    for _ in range(rng.randint(2, 4)):
        canvas.paint(disc(n, cx + rng.uniform(-0.18, 0.18) * n, n * rng.uniform(0.30, 0.55) * (1 if n else 1),
                          max(1.0, n * 0.013)), colors['neutral'])
    canvas.outline(colors['outline'])
    return Artwork('food', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 植物

def plant(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['flower', 'flower', 'mushroom', 'cactus'])
    cx = n / 2

    if kind == 'flower':
        # 花瓣限定在花色，茎叶固定绿色；否则「一个球加一根杆」会被读成树
        hue = rng.choice([350.0, 5.0, 45.0, 280.0, 320.0, 200.0])
        colors = build_palette(rng, hue=hue, accent_hue=50.0)
        stem = build_palette(rng, hue=125.0)
        canvas = Canvas(n)
        cy = n * 0.36
        petals = rng.choice([5, 6])
        spread = n * 0.205
        radius = n * 0.098
        for index in range(petals):
            angle = -math.pi / 2 + index * math.tau / petals
            px, py = cx + math.cos(angle) * spread, cy + math.sin(angle) * spread
            canvas.paint(disc(n, px, py, radius), colors['main'])
            canvas.paint(disc(n, px, py, radius * 0.55), colors['light'])
        canvas.paint(disc(n, cx, cy, n * 0.085), colors['accent'])
        canvas.paint(line(n, (cx, cy + n * 0.08), (cx, n * 0.88), max(1, n * 0.030)), stem['main'])
        for side in (-1, 1):
            canvas.paint(ellipse(n, cx + side * n * 0.10, n * 0.68, n * 0.075, n * 0.032),
                         stem['main'])
            canvas.paint(ellipse(n, cx + side * n * 0.115, n * 0.68, n * 0.030, n * 0.013),
                         stem['shade'])
        noun, hue = '小花', hue
    elif kind == 'mushroom':
        colors = build_palette(rng, hue=5.0)
        canvas = Canvas(n)
        canvas.paint(ellipse(n, cx, n * 0.42, n * 0.30, n * 0.22), colors['main'])
        canvas.paint(ellipse(n, cx, n * 0.46, n * 0.30, n * 0.10), colors['shade'])
        canvas.paint(rect(n, cx - n * 0.11, n * 0.50, cx + n * 0.11, n * 0.86), colors['neutral'])
        for index in range(rng.randint(3, 5)):
            canvas.paint(disc(n, cx + rng.uniform(-0.19, 0.19) * n,
                              n * 0.32 + rng.uniform(-0.05, 0.07) * n,
                              max(1.2, n * (0.028 + rng.random() * 0.022))), colors['bg']
                             if 'bg' in colors else colors['neutral'])
        noun, hue = '蘑菇', 5.0
    else:
        colors = build_palette(rng, hue=125.0, accent_hue=25.0)
        canvas = Canvas(n)
        canvas.paint(rect(n, cx - n * 0.09, n * 0.22, cx + n * 0.09, n * 0.68), colors['main'])
        canvas.paint(rect(n, cx - n * 0.24, n * 0.38, cx - n * 0.09, n * 0.47), colors['main'])
        canvas.paint(rect(n, cx - n * 0.24, n * 0.38, cx - n * 0.18, n * 0.56), colors['main'])
        canvas.paint(rect(n, cx + n * 0.09, n * 0.50, cx + n * 0.24, n * 0.59), colors['main'])
        canvas.paint(rect(n, cx + n * 0.18, n * 0.50, cx + n * 0.24, n * 0.68), colors['main'])
        for index in range(3):
            x = cx - n * 0.05 + index * n * 0.05
            canvas.paint(rect(n, x, n * 0.26, x + max(1, n * 0.012), n * 0.64), colors['light'])
        canvas.paint(poly(n, [(cx - n * 0.19, n * 0.68), (cx + n * 0.19, n * 0.68),
                              (cx + n * 0.14, n * 0.90), (cx - n * 0.14, n * 0.90)]), colors['accent'])
        canvas.paint(rect(n, cx - n * 0.21, n * 0.66, cx + n * 0.21, n * 0.70), colors['shade'])
        canvas.paint(ellipse(n, cx, n * 0.675, n * 0.17, n * 0.022), colors['shade'])
        canvas.paint(disc(n, cx, n * 0.19, max(1.5, n * 0.045)), colors['warm'])
        noun, hue = '仙人掌', 125.0

    canvas.bevel(stem['shade'] if kind == 'flower' else colors['shade'], colors['light'],
                 target=stem['main'] if kind == 'flower' else colors['main'])
    canvas.outline(colors['outline'])
    return Artwork('plant', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 节日

def festival(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['heart', 'star', 'gift', 'pumpkin'])
    cx = n / 2

    if kind == 'heart':
        colors = build_palette(rng, hue=350.0)
        canvas = Canvas(n)
        canvas.paint(heart_mask(n, cx, n * 0.54, n * 0.34), colors['main'])
        canvas.paint(disc(n, cx - n * 0.14, n * 0.38, max(1.5, n * 0.045)), colors['light'])
        noun, hue = '爱心', 350.0
    elif kind == 'star':
        colors = build_palette(rng, hue=45.0)
        canvas = Canvas(n)
        canvas.paint(star(n, cx, n * 0.52, n * 0.36, n * 0.16, rng.choice([5, 6])), colors['main'])
        canvas.paint(disc(n, cx - n * 0.04, n * 0.44, max(1.0, n * 0.025)), colors['light'])
        noun, hue = '星星', 45.0
    elif kind == 'gift':
        colors = build_palette(rng, hue=355.0, accent_hue=135.0)
        canvas = Canvas(n)
        top, bottom = n * 0.46, n * 0.88
        canvas.paint(rect(n, cx - n * 0.27, top, cx + n * 0.27, bottom), colors['main'])
        canvas.paint(rect(n, cx - n * 0.31, n * 0.36, cx + n * 0.31, top + n * 0.01), colors['shade'])
        canvas.paint(rect(n, cx - n * 0.045, n * 0.36, cx + n * 0.045, bottom), colors['accent'])
        canvas.paint(rect(n, cx - n * 0.27, n * 0.60, cx + n * 0.27, n * 0.65), colors['accent'])
        for side in (-1, 1):
            canvas.paint(ellipse(n, cx + side * n * 0.09, n * 0.33, n * 0.085, n * 0.055), colors['accent'])
        canvas.paint(disc(n, cx, n * 0.34, max(1.5, n * 0.032)), colors['outline'])
        noun, hue = '礼物盒', 355.0
    else:
        colors = build_palette(rng, hue=25.0, accent_hue=125.0)
        canvas = Canvas(n)
        canvas.paint(ellipse(n, cx, n * 0.60, n * 0.30, n * 0.23), colors['main'])
        for side in (-1, 1):
            canvas.paint(ellipse(n, cx + side * n * 0.16, n * 0.60, n * 0.09, n * 0.23), colors['shade'])
        canvas.paint(ellipse(n, cx, n * 0.60, n * 0.29, n * 0.22), colors['main'])
        canvas.paint(rect(n, cx - n * 0.035, n * 0.30, cx + n * 0.035, n * 0.40), colors['accent'])
        for side in (-1, 1):
            canvas.paint(poly(n, [(cx + side * n * 0.06, n * 0.52),
                                  (cx + side * n * 0.19, n * 0.55),
                                  (cx + side * n * 0.06, n * 0.60)]), colors['outline'])
        canvas.paint(line(n, (cx - n * 0.13, n * 0.67), (cx + n * 0.13, n * 0.67),
                          max(1, n * 0.022)), colors['outline'])
        noun, hue = '南瓜灯', 25.0

    if kind == 'star':
        inner = {cell for cell in canvas.cells if canvas.cells[cell] == colors['main']}
        canvas.spots(inner, colors['light'], rng, rng.randint(2, 4), max(1.0, n * 0.016))
    canvas.outline(colors['outline'])
    return Artwork('festival', _title(rng, noun, hue), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 几何

def geometry(rng: random.Random, n: int) -> Artwork:
    kind = rng.choice(['mandala', 'stripes', 'polka', 'checker'])
    colors = build_palette(rng, hue=rng.uniform(0, 360), background=True)
    canvas = Canvas(n)
    cx = n / 2
    canvas.paint(rect(n, 0, 0, n, n), colors['bg'])

    if kind == 'mandala':
        palette = [colors['main'], colors['accent'], colors['light'], colors['shade']]
        rings = rng.randint(3, 4)
        # 从大到小画，否则每一层都会被更大的外圈盖掉
        for index in reversed(range(rings)):
            canvas.paint(disc(n, cx, cx, n * (0.09 + index * 0.075)), palette[index % len(palette)])
        canvas.paint(disc(n, cx, cx, n * 0.05), colors['bg'])
        dots = rng.choice([8, 10, 12])
        ring_radius = n * (0.09 + (rings - 1) * 0.075)
        for index in range(dots):
            angle = index * math.tau / dots
            canvas.paint(disc(n, cx + math.cos(angle) * ring_radius,
                              cx + math.sin(angle) * ring_radius, max(1.0, n * 0.022)),
                         colors['outline'])
        noun = '曼陀罗'
    elif kind == 'stripes':
        step = max(2, int(n / rng.choice([6, 7, 8])))
        palette = [colors['main'], colors['accent'], colors['light']]
        for index in range(-n, 2 * n, step):
            canvas.paint(poly(n, [(index, 0), (index + step, 0),
                                  (index + step - n, n), (index - n, n)]),
                         palette[(index // step) % len(palette)])
        noun = '斜纹'
    elif kind == 'polka':
        canvas.paint(rect(n, 0, 0, n, n), colors['main'])
        step = max(3, int(n / rng.choice([4, 5, 6])))
        radius = step * rng.choice([0.22, 0.28, 0.34])
        for y in range(0, n, step):
            for x in range(0, n, step):
                offset = step / 2 if (y // step) % 2 else 0
                canvas.paint(disc(n, x + offset, y, radius), colors['accent'])
        noun = '圆点'
    else:
        step = max(1, int(n / rng.choice([4, 6, 8, 10])))
        palette = [colors['main'], colors['light']]
        for y in range(0, n, step):
            for x in range(0, n, step):
                canvas.paint(rect(n, x, y, x + step, y + step), palette[((x + y) // step) % 2])
        noun = '棋盘格'

    return Artwork('geometry', _title(rng, noun), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 风景

def scenery(rng: random.Random, n: int) -> Artwork:
    night = rng.random() < 0.42
    colors = build_palette(rng, hue=255.0 if night else 30.0, background=True)
    canvas = Canvas(n)
    horizon = n * rng.uniform(0.58, 0.72)

    if night:
        canvas.paint(rect(n, 0, 0, n, n), colors['shade'])
        canvas.paint(disc(n, n * 0.70, n * 0.22, n * 0.10), colors['neutral'])
        canvas.paint(disc(n, n * 0.74, n * 0.19, n * 0.085), colors['shade'])
        for index in range(rng.randint(5, 9)):
            canvas.paint(disc(n, rng.uniform(n * 0.05, n * 0.95), rng.uniform(n * 0.06, horizon * 0.8),
                              max(0.6, n * 0.009)), colors['neutral'])
        noun = '星空'
    else:
        bands = 5
        palette = [colors['bg'], colors['neutral'], colors['warm'], colors['accent'], colors['light']]
        for index in range(bands):
            canvas.paint(rect(n, 0, horizon * index / bands, n, horizon * (index + 1) / bands + 1),
                         palette[index % len(palette)])
        canvas.paint(disc(n, n * rng.uniform(0.30, 0.70), horizon * 0.40, n * 0.12), colors['accent'])
        noun = '落日'

    canvas.paint(rect(n, 0, horizon, n, n), colors['shade'])
    peaks = rng.randint(2, 3)
    for index in range(peaks):
        width = n / peaks
        left = index * width
        height = n * rng.uniform(0.18, 0.30)
        canvas.paint(poly(n, [(left, horizon + n * 0.02), (left + width / 2, horizon - height),
                              (left + width, horizon + n * 0.02)]), colors['main'])
    for index in range(rng.randint(2, 3)):
        y = horizon + (n - horizon) * (index + 1) / 4
        canvas.paint(rect(n, 0, y, n, y + max(1, n * 0.012)), colors['light'])

    return Artwork('scenery', _title(rng, noun), canvas.cells, n, tags=[noun])


# ---------------------------------------------------------------- 人物

def person(rng: random.Random, n: int) -> Artwork:
    """小人像：姿势 + 表情 + 配饰，比之前的「一个头加肩膀」信息量大得多。"""
    hue = rng.uniform(0, 360)
    clothes = build_palette(rng, hue=hue)
    colors = build_palette(rng, hue=hue)
    hair = build_palette(rng, hue=rng.choice([20.0, 30.0, 350.0, 45.0, 200.0]))
    canvas = Canvas(n)
    cx = n / 2
    head_cy, head_r = n * 0.33, n * 0.175
    pose = rng.choice(['stand', 'wave', 'heart', 'stand'])
    accessory = rng.choice(['none', 'hat', 'scarf', 'headphones', 'bow', 'none'])
    expression = rng.choice(['smile', 'happy', 'wink', 'calm'])

    shoulder_y = head_cy + head_r * 1.15
    torso = poly(n, [(cx - n * 0.185, n * 0.90), (cx - n * 0.135, shoulder_y),
                     (cx + n * 0.135, shoulder_y), (cx + n * 0.185, n * 0.90)])
    canvas.paint(torso, clothes['main'])
    canvas.paint(rect(n, cx - n * 0.05, head_cy + head_r * 0.85,
                      cx + n * 0.05, shoulder_y + n * 0.02), colors['skin'])

    # 手臂：三种姿势
    if pose == 'wave':
        canvas.paint(rect(n, cx + n * 0.16, head_cy - head_r * 0.25,
                          cx + n * 0.225, shoulder_y + n * 0.06), clothes['light'])
        canvas.paint(disc(n, cx + n * 0.19, head_cy - head_r * 0.34, n * 0.038), colors['skin'])
        canvas.paint(rect(n, cx - n * 0.235, shoulder_y, cx - n * 0.185, n * 0.84), clothes['light'])
        canvas.paint(disc(n, cx - n * 0.21, n * 0.86, n * 0.032), colors['skin'])
    elif pose == 'heart':
        for side in (-1, 1):
            canvas.paint(poly(n, [(cx + side * n * 0.16, shoulder_y),
                                  (cx + side * n * 0.21, n * 0.70),
                                  (cx + side * n * 0.05, n * 0.64)]), clothes['shade'])
        canvas.paint(disc(n, cx - n * 0.015, n * 0.66, n * 0.030), colors['warm'])
        canvas.paint(disc(n, cx + n * 0.015, n * 0.66, n * 0.030), colors['warm'])
        canvas.paint(poly(n, [(cx, n * 0.70), (cx - n * 0.035, n * 0.665),
                              (cx + n * 0.035, n * 0.665)]), colors['warm'])
    else:
        for side in (-1, 1):
            canvas.paint(rect(n, cx + side * n * 0.185, shoulder_y + n * 0.02,
                              cx + side * n * 0.235, n * 0.84), clothes['light'])
            canvas.paint(disc(n, cx + side * n * 0.21, n * 0.86, n * 0.032), colors['skin'])

    # 头
    canvas.paint(disc(n, cx, head_cy, head_r), colors['skin'])

    # 头发：帽檐 + 两侧 + 刘海
    canvas.paint(ellipse(n, cx, head_cy - head_r * 0.52, head_r * 1.04, head_r * 0.62), hair['shade'])
    for side in (-1, 1):
        canvas.paint(ellipse(n, cx + side * head_r * 0.95, head_cy + head_r * 0.10,
                             head_r * 0.22, head_r * 0.62), hair['shade'])
    for index in range(rng.randint(2, 4)):
        x = cx - head_r * 0.75 + index * head_r * 0.50
        canvas.paint(rect(n, x, head_cy - head_r * 0.30, x + head_r * 0.34,
                          head_cy - head_r * 0.02), hair['shade'])

    # 表情
    eye_y = head_cy + head_r * 0.05
    for side in (-1, 1):
        ex = cx + side * head_r * 0.40
        if expression == 'happy':
            canvas.paint(line(n, (ex - n * 0.022, eye_y), (ex + n * 0.022, eye_y - n * 0.012),
                              max(1, n * 0.018)), colors['outline'])
        elif expression == 'wink' and side > 0:
            canvas.paint(line(n, (ex - n * 0.020, eye_y), (ex + n * 0.020, eye_y),
                              max(1, n * 0.016)), colors['outline'])
        else:
            canvas.paint(disc(n, ex, eye_y, max(1.2, n * 0.020)), colors['outline'])
            if n >= 40:
                canvas.paint(disc(n, ex - n * 0.006, eye_y - n * 0.008, max(1.0, n * 0.007)),
                             colors['neutral'])
        canvas.paint(disc(n, cx + side * head_r * 0.66, eye_y + head_r * 0.28,
                          max(1.0, n * 0.030)), colors['warm'])

    mouth_y = head_cy + head_r * 0.52
    if expression in ('smile', 'happy'):
        canvas.paint(line(n, (cx - n * 0.035, mouth_y), (cx, mouth_y + n * 0.018),
                          max(1, n * 0.014)), colors['outline'])
        canvas.paint(line(n, (cx, mouth_y + n * 0.018), (cx + n * 0.035, mouth_y),
                          max(1, n * 0.014)), colors['outline'])
    elif expression == 'calm':
        canvas.paint(line(n, (cx - n * 0.030, mouth_y), (cx + n * 0.030, mouth_y),
                          max(1, n * 0.012)), colors['outline'])
    else:
        canvas.paint(disc(n, cx, mouth_y, max(1.0, n * 0.016)), colors['outline'])

    # 配饰
    if accessory == 'hat':
        canvas.paint(ellipse(n, cx, head_cy - head_r * 0.85, head_r * 1.10, head_r * 0.40),
                     clothes['accent'])
        canvas.paint(rect(n, cx - head_r * 1.15, head_cy - head_r * 0.70,
                          cx + head_r * 1.15, head_cy - head_r * 0.58), clothes['shade'])
    elif accessory == 'scarf':
        canvas.paint(rect(n, cx - head_r * 0.85, shoulder_y - n * 0.02,
                          cx + head_r * 0.85, shoulder_y + n * 0.05), clothes['accent'])
    elif accessory == 'headphones':
        canvas.paint(line(n, (cx - head_r * 1.02, head_cy - head_r * 0.20),
                          (cx, head_cy - head_r * 1.12), max(1, n * 0.022)), clothes['shade'])
        canvas.paint(line(n, (cx, head_cy - head_r * 1.12),
                          (cx + head_r * 1.02, head_cy - head_r * 0.20), max(1, n * 0.022)), clothes['shade'])
        for side in (-1, 1):
            canvas.paint(disc(n, cx + side * head_r * 1.0, head_cy + head_r * 0.05,
                              head_r * 0.26), clothes['shade'])
    elif accessory == 'bow':
        canvas.paint(poly(n, [(cx + head_r * 0.55, head_cy - head_r * 0.80),
                              (cx + head_r * 1.15, head_cy - head_r * 1.05),
                              (cx + head_r * 1.15, head_cy - head_r * 0.55)]), colors['warm'])

    canvas.outline(colors['outline'])
    return Artwork('person', _title(rng, '小人像', hue), canvas.cells, n,
                   tags=['person', pose, accessory, expression])


# ---------------------------------------------------------------- 文字

WORDS = ['福', '爱', '心', '猫', '春', '拼豆', '加油', '幸运', 'LOVE', 'HI', 'OK', '星']


def text(rng: random.Random, n: int) -> Artwork:
    from backend.pattern_generator import font

    word = rng.choice(WORDS)
    colors = build_palette(rng)
    canvas = Canvas(n)
    scale = 6
    canvas_px = n * scale
    image = Image.new('L', (canvas_px, canvas_px), 0)
    draw = ImageDraw.Draw(image)
    size_px = int(canvas_px * (0.62 if len(word) == 1 else 0.44))
    try:
        face = font(size_px)
    except Exception:
        face = ImageFont.load_default(size=size_px)
    box = draw.textbbox((0, 0), word, font=face)
    draw.text(((canvas_px - (box[2] - box[0])) / 2 - box[0],
               (canvas_px - (box[3] - box[1])) / 2 - box[1]), word, fill=255, font=face)

    pixels = image.load()
    for y in range(n):
        for x in range(n):
            if pixels[int((x + 0.5) * scale), int((y + 0.5) * scale)] > 96:
                canvas.cells[(x, y)] = colors['main']

    canvas.outline(colors['outline'])
    return Artwork('text', f'「{word}」', canvas.cells, n, tags=[word])


from backend.blindbox.generators_more import (  # noqa: E402  末尾导入，避免循环
    astro, building, game, insect, sea, vehicle,
)

GENERATORS = {
    'animal': animal,
    'food': food,
    'plant': plant,
    'festival': festival,
    'building': building,
    'vehicle': vehicle,
    'game': game,
    'astro': astro,
    'sea': sea,
    'insect': insect,
    'person': person,
    'geometry': geometry,
    'scenery': scenery,
    'text': text,
}
