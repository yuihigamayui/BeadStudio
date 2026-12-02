"""风格轴：同一张图换一套配色和底子，观感差别会比换题材还大。

风格做三件事：
1. 收紧调色板的饱和度/明度窗口（霓虹要艳、水彩要淡）；
2. 换底色，甚至铺一层底纹；
3. 「复古八位」把颜色量化到 8 个固定色，直接变成红白机味。
"""
from __future__ import annotations

import colorsys
import random

from backend.blindbox.art import (
    PALETTE_WINDOW, Artwork, Color, _hue_gap, _nearest_to, _rgb,
)

# label, 调色板窗口 (sat_lo, sat_hi, val_lo, val_hi), 底色 (hue, sat, val) 或 None, 是否量化
STYLES: dict[str, dict] = {
    'classic': {'label': '经典描边', 'window': None, 'background': None, 'quantize': False},
    'minimal': {'label': '极简奶油', 'window': (0.08, 0.48, 0.72, 0.99),
                'background': (45.0, 0.12, 0.98), 'quantize': False},
    'retro': {'label': '复古八位', 'window': (0.55, 1.00, 0.28, 0.95),
              'background': (255.0, 0.28, 0.12), 'quantize': True},
    'neon': {'label': '霓虹夜色', 'window': (0.68, 1.00, 0.55, 1.00),
             'background': (250.0, 0.72, 0.14), 'quantize': False},
    'oriental': {'label': '东方国风', 'window': (0.38, 0.95, 0.28, 0.92),
                 'background': (40.0, 0.10, 0.97), 'quantize': False},
    'pastel': {'label': '水彩柔光', 'window': (0.08, 0.36, 0.80, 1.00),
               'background': (210.0, 0.04, 0.99), 'quantize': False},
}

COMPLEXITIES: dict[int, dict] = {
    1: {'label': '简单', 'colors': 6, 'texture': False},
    2: {'label': '标准', 'colors': 10, 'texture': False},
    3: {'label': '复杂', 'colors': 16, 'texture': True},
}

# 复古八位的固定色盘（按色相取的锚点，最后映射到最接近的真实豆子）
RETRO_ANCHORS = [
    (0.0, 0.85, 0.85), (35.0, 0.95, 0.95), (55.0, 0.80, 0.95), (120.0, 0.80, 0.75),
    (200.0, 0.85, 0.85), (260.0, 0.65, 0.80), (330.0, 0.70, 0.85),
    (0.0, 0.00, 0.20), (0.0, 0.02, 0.97),
]


def background_color(style_key: str, rng: random.Random) -> Color | None:
    info = STYLES.get(style_key, STYLES['classic'])
    target = info.get('background')
    if target is None:
        return None
    hue, sat, val = target
    return _rgb(_nearest_to(rng, hue, sat, val))


def _hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip('#')
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _quantize(cells: dict, rng: random.Random) -> dict:
    """把用到的颜色吸附到锚点上，制造 8-bit 味。

    距离在 HSV 空间算、色相项按饱和度加权：否则「接近白色」会被 RGB 距离拽到黄色锚点。
    """
    anchors = [_rgb(_nearest_to(rng, hue, sat, val)) for hue, sat, val in RETRO_ANCHORS]

    def nearest_index(hue: float, sat: float, val: float) -> int:
        weight = max(sat, 0.12)
        return min(range(len(RETRO_ANCHORS)), key=lambda index: (
            ((_hue_gap(RETRO_ANCHORS[index][0], hue) / 180) ** 2) * weight
            + (RETRO_ANCHORS[index][1] - sat) ** 2
            + (RETRO_ANCHORS[index][2] - val) ** 2))

    mapping: dict[str, Color] = {}
    for code, hex_ in cells.values():
        if code in mapping:
            continue
        red, green, blue = (value / 255 for value in _hex_rgb(hex_))
        hue, sat, val = colorsys.rgb_to_hsv(red, green, blue)
        mapping[code] = anchors[nearest_index(hue * 360, sat, val)]
    return {cell: mapping[code] for cell, (code, _) in cells.items()}



def _chunky(cells: dict, n: int, block: int = 2) -> dict:
    """2×2 取多数色：画面变成粗颗粒的大像素，和「经典」一眼能分开。"""
    out: dict = {}
    for by in range(0, n, block):
        for bx in range(0, n, block):
            window = [cells[(x, y)] for x in range(bx, min(bx + block, n))
                      for y in range(by, min(by + block, n)) if (x, y) in cells]
            if not window:
                continue
            color = max(set(window), key=window.count)
            for x in range(bx, min(bx + block, n)):
                for y in range(by, min(by + block, n)):
                    out[(x, y)] = color
    return out


def _no_outline(cells: dict, n: int) -> dict:
    """去掉最外圈像素：轮廓消失，得到平涂剪影的极简感。"""
    kept = {}
    for (x, y), color in cells.items():
        edge = any((x + dx, y + dy) not in cells
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if not edge:
            kept[(x, y)] = color
    return kept


def _glow(cells: dict, n: int, color: Color) -> dict:
    """在主体外圈补一圈亮色，做出霓虹灯管的溢出感。"""
    out = dict(cells)
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            target = (x + dx, y + dy)
            if 0 <= target[0] < n and 0 <= target[1] < n and target not in cells:
                out.setdefault(target, color)
    return out


def _form(cells: dict, n: int, style_key: str, rng: random.Random) -> dict:
    if style_key == 'retro':
        return _chunky(cells, n, 2)
    if style_key == 'minimal':
        return _no_outline(cells, n)
    if style_key == 'neon':
        return _glow(cells, n, _rgb(_nearest_to(rng, 320.0, 0.95, 1.0)))
    if style_key == 'oriental':
        border = _rgb(_nearest_to(rng, 355.0, 0.75, 0.45))
        out = dict(cells)
        for index in range(n):
            out[(index, 0)] = border
            out[(index, n - 1)] = border
            out[(0, index)] = border
            out[(n - 1, index)] = border
        return out
    return cells


def apply(art: Artwork, style_key: str, complexity: int, rng: random.Random) -> Artwork:
    info = STYLES.get(style_key, STYLES['classic'])
    cells = _form(dict(art.cells), art.size, style_key, rng)
    if info['quantize']:
        cells = _quantize(cells, rng)

    background = background_color(style_key, rng)
    if background is not None:
        n = art.size
        for y in range(n):
            for x in range(n):
                cells.setdefault((x, y), background)
        if COMPLEXITIES.get(complexity, COMPLEXITIES[2])['texture']:
            darker = _rgb(_nearest_to(rng, *STYLES[style_key]['background'][:2],
                                      max(0.05, STYLES[style_key]['background'][2] - 0.12)))
            for y in range(n):
                for x in range(n):
                    if cells[(x, y)] == background and (x + y) % 2 == 0:
                        cells[(x, y)] = darker

    return Artwork(art.category, art.title, cells, art.size, art.tags)


def window_for(style_key: str):
    info = STYLES.get(style_key, STYLES['classic'])
    return info['window']


def color_cap(complexity: int) -> int:
    return COMPLEXITIES.get(complexity, COMPLEXITIES[2])['colors']


def label_of(style_key: str) -> str:
    return STYLES.get(style_key, STYLES['classic'])['label']


def complexity_label(value: int) -> str:
    return COMPLEXITIES.get(value, COMPLEXITIES[2])['label']


__all__ = ['STYLES', 'COMPLEXITIES', 'apply', 'background_color', 'color_cap',
           'complexity_label', 'label_of', 'window_for', 'PALETTE_WINDOW']
