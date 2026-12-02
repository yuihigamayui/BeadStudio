"""拼豆盲盒的图纸生成引擎。

设计原则：
1. 所有图都直接按「豆格」作图，不经过高分辨率重采样，保证每一颗豆子都是干净的单色。
2. 颜色一律取自 MARD 色卡本身，因此永远不需要事后做色卡映射，色数天然受控。
3. 随机性只来自传入的 seed，同一 seed 必然复现同一张图，方便分享与复现问题。
"""
from __future__ import annotations

import colorsys
import math
import random
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from backend.palette import load_palette

Cell = tuple[int, int]

# 当前生效的调色板窗口，由 styles 层在调用生成器前设置
PALETTE_WINDOW: ContextVar = ContextVar('bead_palette_window', default=None)
Color = tuple[str, str]  # (MARD 色号, #RRGGBB)

CATEGORIES: dict[str, str] = {
    'animal': '动物',
    'food': '食物',
    'plant': '植物',
    'festival': '节日',
    'building': '建筑',
    'vehicle': '交通',
    'game': '游戏道具',
    'astro': '天文',
    'sea': '海洋',
    'insect': '昆虫',
    'person': '人物',
    'geometry': '几何',
    'scenery': '风景',
    'text': '文字',
}


@dataclass
class Artwork:
    category: str
    title: str
    cells: dict[Cell, Color]
    size: int
    tags: list[str] = field(default_factory=list)

    def matrix(self) -> list[list[str | None]]:
        return [[self.cells[(x, y)][0] if (x, y) in self.cells else None
                 for x in range(self.size)] for y in range(self.size)]

    def colors(self) -> dict[str, str]:
        return {code: hex_ for code, hex_ in self.cells.values()}


@lru_cache(maxsize=1)
def _card() -> tuple[tuple[str, str, float, float, float], ...]:
    """(色号, #hex, 色相 0-360, 饱和度 0-1, 明度 0-1)"""
    rows = []
    for row in load_palette().itertuples():
        hue, sat, val = colorsys.rgb_to_hsv(row.r / 255, row.g / 255, row.b / 255)
        rows.append((row.id, row.hex, hue * 360, sat, val))
    return tuple(rows)


def _pick(rng: random.Random, predicate, fallback=None):
    pool = [entry for entry in _card() if predicate(entry)]
    if pool:
        return rng.choice(pool)
    return fallback


def _nearest_to(rng: random.Random, hue: float, sat: float, val: float):
    """在色卡里找「最接近这个 HSV」的几种豆子，再随机取一个，避免每次都同一颗。"""
    # 接近无彩色的目标（白/灰/黑）不该被色相带偏，所以色相项按目标饱和度加权
    weight = max(sat, 0.12)
    ranked = sorted(
        _card(),
        key=lambda e: (((_hue_gap(e[2], hue) / 180) ** 2) * weight
                       + (e[3] - sat) ** 2 + (e[4] - val) ** 2),
    )
    return rng.choice(ranked[:4])


def _hue_gap(a: float, b: float) -> float:
    gap = abs(a - b) % 360
    return min(gap, 360 - gap)


def _near(hue: float, tolerance: float):
    return lambda entry: _hue_gap(entry[2], hue) <= tolerance


def _dark(entry) -> bool:
    return entry[4] <= 0.30


def _rgb(entry) -> Color:
    return entry[0], entry[1]


def build_palette(rng: random.Random, *, hue: float | None = None, accent_hue: float | None = None,
                  background: bool = False,
                  window: tuple[float, float, float, float] | None = None) -> dict[str, Color]:
    """按配色和谐规则从色卡里挑一组真实可买的豆子。

    给了 hue 就表示这是「有语义的题材」（草莓要红、仙人掌要绿），此时要求更高的饱和度，
    否则会挑到发灰的棕色。没给 hue 时允许更柔和的马卡龙色。

    window=(饱和度下限, 饱和度上限, 明度下限, 明度上限) 由风格决定：
    霓虹要又亮又艳、水彩要素淡、复古要收窄。
    """
    if window is None:
        window = PALETTE_WINDOW.get()
    base = hue if hue is not None else rng.uniform(0, 360)
    min_sat = 0.45 if hue is not None else 0.30

    def fits(entry) -> bool:
        return window is None or (window[0] <= entry[3] <= window[1]
                                  and window[2] <= entry[4] <= window[3])

    main = _pick(rng, lambda e: fits(e) and 0.28 <= e[4] <= 0.99 and e[3] >= min_sat
                 and _hue_gap(e[2], base) <= 22)
    if main is None:
        main = _nearest_to(rng, base, 0.65, 0.70)

    shade = _pick(rng, lambda e: fits(e) and _hue_gap(e[2], base) <= 34
                  and e[4] <= main[4] - 0.10 and e[3] >= 0.25)
    if shade is None:
        shade = _nearest_to(rng, base, max(0.30, main[3] - 0.05), max(0.15, main[4] - 0.28))

    light = _pick(rng, lambda e: fits(e) and _hue_gap(e[2], base) <= 26
                  and e[4] >= main[4] + 0.12)
    if light is None:
        light = _nearest_to(rng, base, max(0.08, main[3] - 0.30), min(1.0, main[4] + 0.30))

    # 描边用「同一色相的深色」而不是死黑，像素画看起来会精致很多
    outline = _nearest_to(rng, base, 0.62, 0.20)

    def is_accent(entry) -> bool:
        if accent_hue is not None:
            gap_ok = _hue_gap(entry[2], accent_hue) <= 32
        else:
            gap_ok = 110 <= _hue_gap(entry[2], base) <= 250
        return fits(entry) and gap_ok and entry[3] >= 0.34 and entry[4] >= 0.34

    accent = _pick(rng, is_accent) or _nearest_to(rng, base + 180, 0.55, 0.70)
    neutral = _pick(rng, lambda e: e[3] <= 0.20 and e[4] >= 0.82) or _nearest_to(rng, base, 0.05, 0.92)
    warm = _pick(rng, lambda e: (e[2] <= 30 or e[2] >= 330) and e[3] >= 0.24 and e[4] >= 0.72,
                 neutral)
    skin = _pick(rng, lambda e: 15 <= e[2] <= 42 and 0.12 <= e[3] <= 0.46 and 0.72 <= e[4] <= 0.97,
                 neutral)
    colors = {
        'main': _rgb(main), 'shade': _rgb(shade), 'light': _rgb(light),
        'outline': _rgb(outline), 'accent': _rgb(accent), 'neutral': _rgb(neutral),
        'warm': _rgb(warm), 'skin': _rgb(skin),
    }
    if background:
        colors['bg'] = _rgb(_pick(rng, lambda e: e[3] <= 0.26 and e[4] >= 0.90, neutral))
    return colors


class Canvas:
    """按豆格作图。所有图元都对齐到整数格，因此放大后是标准像素画。"""

    def __init__(self, size: int):
        self.n = size
        self.cells: dict[Cell, Color] = {}

    def paint(self, mask, color: Color) -> None:
        for x, y in mask:
            if 0 <= x < self.n and 0 <= y < self.n:
                self.cells[(x, y)] = color

    def clear(self, mask) -> None:
        for x, y in mask:
            self.cells.pop((x, y), None)

    def outline(self, color: Color, width: int = 1) -> None:
        edge = dilate(set(self.cells), width) - set(self.cells)
        self.paint(edge, color)

    def inner_outline(self, color: Color) -> None:
        solid = set(self.cells)
        edge = solid - erode(solid)
        self.paint(edge, color)

    def bevel(self, shadow: Color, light: Color, *, target: Color | None = None) -> None:
        """给实心区域加一层内阴影/内高光。

        这是让「纯色块」变成「有体积的像素画」最省事的一步：
        朝右下开口的格子压暗，朝左上开口的格子提亮，等于给每个形体打了一盏侧光。
        """
        solid = set(self.cells)
        for cell, color in list(self.cells.items()):
            if target is not None and color != target:
                continue
            x, y = cell
            if (x + 1, y) not in solid or (x, y + 1) not in solid:
                self.cells[cell] = shadow
            elif (x - 1, y) not in solid or (x, y - 1) not in solid:
                self.cells[cell] = light

    def spots(self, mask: set[Cell], color: Color, rng: random.Random, count: int,
              radius: float) -> None:
        for _ in range(count):
            cell = rng.choice(sorted(mask)) if mask else None
            if cell is None:
                return
            self.paint(disc(self.n, cell[0] + 0.5, cell[1] + 0.5, radius) & mask, color)

    def dot_ring(self, cx: float, cy: float, radius: float, color: Color, dots: int,
                 size: float) -> None:
        for index in range(dots):
            angle = index * math.tau / dots
            self.paint(disc(self.n, cx + math.cos(angle) * radius,
                            cy + math.sin(angle) * radius, size), color)

    def overlay(self, other: 'Canvas') -> None:
        self.cells.update(other.cells)


def disc(n: int, cx: float, cy: float, r: float) -> set[Cell]:
    return ellipse(n, cx, cy, r, r)


def ellipse(n: int, cx: float, cy: float, rx: float, ry: float) -> set[Cell]:
    out = set()
    if rx <= 0 or ry <= 0:
        return out
    for y in range(max(0, int(cy - ry) - 1), min(n, int(cy + ry) + 2)):
        for x in range(max(0, int(cx - rx) - 1), min(n, int(cx + rx) + 2)):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                out.add((x, y))
    return out


def rect(n: int, x0: float, y0: float, x1: float, y1: float) -> set[Cell]:
    return {(x, y) for y in range(max(0, int(y0)), min(n, math.ceil(y1)))
            for x in range(max(0, int(x0)), min(n, math.ceil(x1)))}


def poly(n: int, points: list[tuple[float, float]]) -> set[Cell]:
    out = set()
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys)) - 1), min(n, int(max(ys)) + 2)):
        for x in range(max(0, int(min(xs)) - 1), min(n, int(max(xs)) + 2)):
            if _inside(x + 0.5, y + 0.5, points):
                out.add((x, y))
    return out


def _inside(x: float, y: float, points: list[tuple[float, float]]) -> bool:
    inside = False
    count = len(points)
    for i in range(count):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % count]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0:
            inside = not inside
    return inside


def line(n: int, p0: tuple[float, float], p1: tuple[float, float], width: float = 1.0) -> set[Cell]:
    length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    steps = max(1, int(length * 2))
    out = set()
    for index in range(steps + 1):
        t = index / steps
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        out |= disc(n, x, y, width / 2)
    return out


def star(n: int, cx: float, cy: float, outer: float, inner: float,
         points: int = 5, rotation: float = -math.pi / 2) -> set[Cell]:
    vertices = []
    for index in range(points * 2):
        radius = outer if index % 2 == 0 else inner
        angle = rotation + index * math.pi / points
        vertices.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    return poly(n, vertices)


def heart_mask(n: int, cx: float, cy: float, scale: float) -> set[Cell]:
    out = set()
    for y in range(max(0, int(cy - scale) - 1), min(n, int(cy + scale) + 2)):
        for x in range(max(0, int(cx - scale) - 1), min(n, int(cx + scale) + 2)):
            u = (x + 0.5 - cx) / scale
            v = -(y + 0.5 - cy) / scale
            if (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0:
                out.add((x, y))
    return out


def dilate(mask: set[Cell], width: int = 1) -> set[Cell]:
    out = set(mask)
    for _ in range(width):
        growth = set()
        for x, y in out:
            growth |= {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        out |= growth
    return out


def erode(mask: set[Cell], width: int = 1) -> set[Cell]:
    out = set(mask)
    for _ in range(width):
        out = {cell for cell in out if all(neighbor in out for neighbor in (
            (cell[0] - 1, cell[1]), (cell[0] + 1, cell[1]),
            (cell[0], cell[1] - 1), (cell[0], cell[1] + 1)))}
    return out
