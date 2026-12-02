"""盲盒编排层：选分类 → 生成/取图库 → 限色 → 出预览 → 入缓存。"""
from __future__ import annotations

import gzip
import hashlib
import json
import random
import secrets
import time
import uuid
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

from backend.blindbox import pack, styles
from backend.blindbox.art import CATEGORIES, PALETTE_WINDOW, Artwork
from backend.blindbox.compose import SUBJECTS, scene
from backend.blindbox.generators import GENERATORS
from backend.blindbox.preview import png_bytes, render

MAX_CACHE = 64
ATTEMPTS = 8


@dataclass
class Draw:
    id: str
    signature: str
    category: str
    title: str
    provider: str
    seed: int
    size: int
    matrix: list[list[str | None]]
    palette: list[dict]
    stats: dict
    preview: bytes
    limit: int | None = None
    style: str = 'classic'
    complexity: int = 2
    created: float = field(default_factory=time.time)

    def public(self, preview_url: str) -> dict:
        return {
            'id': self.id,
            'signature': self.signature,
            'title': self.title,
            'category': self.category,
            'category_label': CATEGORIES.get(self.category, self.category),
            'provider': self.provider,
            'style': self.style,
            'style_label': styles.label_of(self.style),
            'complexity': self.complexity,
            'complexity_label': styles.complexity_label(self.complexity),
            'seed': self.seed,
            'size': self.size,
            'max_colors': self.limit,
            'palette': self.palette,
            'stats': self.stats,
            'preview_url': preview_url,
        }


def _hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip('#')
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _limit(art: Artwork, limit: int | None) -> Artwork:
    """超过色数上限时，把少数色并入最接近的主色。"""
    if limit is None:
        return art
    counts = Counter(code for code, _ in art.cells.values())
    if len(counts) <= limit:
        return art
    keep = [code for code, _ in counts.most_common(limit)]
    hexes = {code: hex_ for code, hex_ in art.cells.values()}
    keep_rgb = {code: _hex_rgb(hexes[code]) for code in keep}
    remap: dict[str, str] = {}
    for code in counts:
        if code in keep_rgb:
            continue
        rgb = _hex_rgb(hexes[code])
        remap[code] = min(keep_rgb, key=lambda other: sum(
            (rgb[i] - keep_rgb[other][i]) ** 2 for i in range(3)))
    cells = {cell: (remap.get(code, code), hexes[remap.get(code, code)])
             for cell, (code, _) in art.cells.items()}
    return Artwork(art.category, art.title, cells, art.size, art.tags)


def _palette_entries(art: Artwork) -> list[dict]:
    from backend.palette import load_palette

    names = dict(zip(load_palette().id, load_palette().name))
    return [
        {'id': code, 'hex': hex_, 'name': names.get(code, code)}
        for code, hex_ in sorted(art.colors().items())
    ]


def _stats(art: Artwork) -> dict:
    beads = len(art.cells)
    return {'colors': len(art.colors()), 'beads': beads, 'fill': round(beads / (art.size ** 2), 3)}


def _preview(art: Artwork) -> bytes:
    cell = max(4, 480 // art.size)
    return png_bytes(render(art, cell=cell))


def procedural(category: str, size: int, seed: int, limit: int | None, *,
               style: str = 'classic', complexity: int = 2,
               elements: list | None = None) -> Artwork:
    rng = random.Random(seed)
    token = PALETTE_WINDOW.set(styles.window_for(style))
    try:
        # 复杂度 2/3 时优先组场景（多个主体 + 背景陪衬），没有模板再退回单主体
        painter = styles.STYLES.get(style, styles.STYLES['classic'])
        if style == 'minimal':
            art = None          # 极简就是「一个主体、无场景、无描边」
        elif complexity >= 2:
            art = scene(category, size, seed, complexity,
                        background=painter['background'] is None)
        else:
            art = None
        if art is None:
            art = GENERATORS[category](rng, size)
    finally:
        PALETTE_WINDOW.reset(token)
    art = styles.apply(art, style, complexity, rng)
    return _limit(art, limit)


def from_matrix(matrix, colors: dict[str, str], category: str, title: str, size: int) -> Artwork:
    """图库条目（已有色号矩阵）转成 Artwork。"""
    cells = {}
    for y, row in enumerate(matrix):
        for x, code in enumerate(row):
            if code:
                cells[(x, y)] = (code, colors.get(code, '#CCCCCC'))
    return Artwork(category, title, cells, size, tags=[])


class Gallery:
    """用户自己导入的图库；没有就返回空，盲盒会自动只用参数化生成。"""

    def __init__(self, root):
        # 允许传 callable，这样测试里 monkeypatch 数据目录也能生效
        self._root = root if callable(root) else (lambda: Path(root))

    @property
    def root(self) -> Path:
        return Path(self._root()) / 'blindbox-gallery'

    @property
    def index_path(self) -> Path:
        return self.root / 'index.json'

    _cache: list[dict] | None = None

    @classmethod
    def builtin(cls) -> list[dict]:
        """随仓库分发的外置素材，压缩存放。

        只加载元数据（矩阵留在压缩包里，抽中某一条时才解码），
        因此上万条也不会把内存吃满。支持多个分片文件。
        """
        if cls._cache is not None:
            return cls._cache
        folder = Path(__file__).with_name('gallery')
        entries: list[dict] = []
        for archive in sorted(folder.glob('*.json.gz')):
            try:
                data = json.loads(gzip.decompress(archive.read_bytes()).decode('utf-8'))
            except (OSError, ValueError):
                continue
            entries += [entry for entry in data.get('entries', []) if pack.is_entry(entry)]
        cls._cache = entries
        return entries

    @staticmethod
    def decode(entry: dict) -> tuple[list, dict[str, str]]:
        return pack.decode(entry)

    def load_user(self) -> list[dict]:
        if not self.index_path.exists():
            return []
        try:
            data = json.loads(self.index_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return []
        return [entry for entry in data.get('entries', []) if entry.get('matrix')]

    def load(self) -> list[dict]:
        return self.builtin() + self.load_user()

    def sample(self, categories: list[str], rng: random.Random, count: int) -> list[dict]:
        pool = [entry for entry in self.load()
                if not categories or entry.get('category') in categories]
        rng.shuffle(pool)
        return pool[:count]

    def pick(self, categories: list[str], size: int, rng: random.Random) -> dict | None:
        pool = [entry for entry in self.load()
                if entry.get('size') == size
                and (not categories or entry.get('category') in categories)]
        return rng.choice(pool) if pool else None

    def save(self, entries: list[dict]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        payload = {'version': 1, 'entries': [entry for entry in entries
                                             if not str(entry.get('id', '')).startswith('kenney-')]}
        self.index_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')


class BlindBox:
    def __init__(self, data_root):
        self.gallery = Gallery(data_root)
        self.cache: OrderedDict[str, Draw] = OrderedDict()

    # ---- 抽取 -------------------------------------------------------
    def draw(self, *, categories: list[str], size: int, limit: int | None,
             exclude: list[str], seed: int | None, provider: str,
             style: str = 'classic', complexity: int = 2) -> Draw:
        wanted = [key for key in categories if key in GENERATORS] or list(GENERATORS)
        seed_value = seed if seed is not None else secrets.randbits(32)

        for attempt in range(ATTEMPTS):
            current = (seed_value + attempt * 7919) & 0xFFFFFFFF
            rng = random.Random(current)
            category = rng.choice(wanted)
            art, used_provider = self._make(category, size, current, limit, provider, rng, wanted,
                                            style, complexity)
            signature = hashlib.sha1(
                f'{used_provider}:{art.category}:{current}:{size}:{limit}'.encode()).hexdigest()[:16]
            if signature in exclude and attempt < ATTEMPTS - 1:
                continue
            return self._store(art, used_provider, current, signature, limit, style, complexity)

        art, used_provider = self._make(wanted[0], size, seed_value, limit, provider,
                                        random.Random(seed_value), wanted, style, complexity)
        signature = hashlib.sha1(f'{used_provider}:{seed_value}'.encode()).hexdigest()[:16]
        return self._store(art, used_provider, seed_value, signature, limit, style, complexity)

    def _make(self, category: str, size: int, seed: int, limit: int | None,
              provider: str, rng: random.Random, wanted: list[str],
              style: str = 'classic', complexity: int = 2) -> tuple[Artwork, str]:
        # 复杂度 2/3：优先组场景，元素尽量用图库素材，降级才用生成器画
        if complexity >= 2:
            # 只在自己的题材里取元素：否则 76% 是人物，别的题材也被拼成人
            picked = self.gallery.sample([category], rng, SUBJECTS.get(complexity, 2))
            elements = []
            for entry in picked:
                matrix, colors = self.gallery.decode(entry)
                elements.append({'matrix': matrix, 'colors': colors,
                                 'title': entry.get('title', category),
                                 'category': entry.get('category', category)})
            art = procedural(category, size, seed, limit, style=style, complexity=complexity,
                             elements=elements)
            if art.tags and 'scene' in art.tags:
                return art, ('gallery' if elements else 'procedural')

        if provider in ('auto', 'gallery'):
            entry = self.gallery.pick([category], size, rng)
            if entry is not None:
                matrix, colors = self.gallery.decode(entry)
                art = from_matrix(matrix, colors,
                                  entry.get('category', category), entry.get('title', '图库图纸'),
                                  entry.get('size', size))
                # 图库素材同样套用风格（底色/形态/量化），否则换风格对它们没效果
                art = styles.apply(art, style, complexity, rng)
                return _limit(art, limit), 'gallery'

        return procedural(category, size, seed, limit, style=style,
                          complexity=complexity), 'procedural'

    def _store(self, art: Artwork, provider: str, seed: int, signature: str,
               limit: int | None = None, style: str = 'classic',
               complexity: int = 2) -> Draw:
        draw = Draw(
            id=uuid.uuid4().hex, signature=signature, category=art.category, title=art.title,
            provider=provider, seed=seed, size=art.size, matrix=art.matrix(),
            palette=_palette_entries(art), stats=_stats(art), preview=_preview(art),
            limit=limit, style=style, complexity=complexity,
        )
        self.cache[draw.id] = draw
        self.cache.move_to_end(draw.id)
        while len(self.cache) > MAX_CACHE:
            self.cache.popitem(last=False)
        return draw

    def get(self, ident: str) -> Draw | None:
        draw = self.cache.get(ident)
        if draw is not None:
            self.cache.move_to_end(ident)
        return draw
