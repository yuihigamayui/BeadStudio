r"""一次构建全部内置图库（Kenney 素材 + 角色合成 + Twemoji）。

用法：
    python scripts/build_all_galleries.py --kenney tmp\kenney.zip --twemoji tmp\twemoji.zip

产物（都在 backend/blindbox/gallery/）：
    builtin.json.gz             Kenney 动物 / 鱼 / 植物 / 花纹
    builtin-characters.json.gz  角色包三层合成的头像
    builtin-twemoji.json.gz     Twemoji 图标

矩阵用 pack 的紧凑格式存（调色板 + 每格一字节 + base64），上万条也只有几 MB。
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import random
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.blindbox import pack  # noqa: E402
from backend.blindbox.fastconvert import convert  # noqa: E402

ANIMALS = {
    'bear': '小熊', 'buffalo': '水牛', 'chick': '小鸡', 'chicken': '母鸡', 'cow': '奶牛',
    'crocodile': '鳄鱼', 'dog': '小狗', 'duck': '鸭子', 'elephant': '大象', 'frog': '青蛙',
    'giraffe': '长颈鹿', 'goat': '山羊', 'gorilla': '大猩猩', 'hippo': '河马', 'horse': '小马',
    'monkey': '猴子', 'moose': '麋鹿', 'narwhal': '独角鲸', 'owl': '猫头鹰', 'panda': '熊猫',
    'parrot': '鹦鹉', 'penguin': '企鹅', 'pig': '小猪', 'rabbit': '兔子', 'rhino': '犀牛',
    'sloth': '树懒', 'snake': '小蛇', 'walrus': '海象', 'whale': '鲸鱼', 'zebra': '斑马',
}
HAIR_COLORS = {'Black': '黑', 'Blonde': '金', 'Brown 1': '棕', 'Brown 2': '栗',
               'Grey': '灰', 'Red': '红', 'Tan': '浅棕', 'White': '白'}


class Kenney:
    def __init__(self, archive: Path):
        self.zip = zipfile.ZipFile(archive)
        self.names = self.zip.namelist()

    def paths(self, prefix: str, suffix: str = '.png') -> list[str]:
        return [name for name in self.names
                if f'/2d/{prefix}' in name and name.lower().endswith(suffix)]

    def open(self, name: str) -> Image.Image:
        with self.zip.open(name) as handle:
            return Image.open(io.BytesIO(handle.read())).convert('RGBA')


def quality_ok(matrix, colors, size: int, min_colors: int = 3) -> bool:
    beads = sum(1 for row in matrix for cell in row if cell)
    fill = beads / (size * size)
    return len(colors) >= min_colors and 0.10 <= fill <= 0.94


def slab_like(matrix, colors) -> bool:
    """主体把外接矩形填满、颜色又少的，多半是色块/牌子，做图纸没意义。"""
    cells = [(x, y) for y, row in enumerate(matrix) for x, code in enumerate(row) if code]
    if not cells:
        return True
    xs = [x for x, _ in cells]
    ys = [y for _, y in cells]
    area = (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
    return len(cells) / area > 0.92 and len(colors) <= 4


def build(source_entries, out: Path, name: str, label: str) -> int:
    seen: set[str] = set()
    entries = []
    for entry in source_entries:
        signature = hashlib.sha1(
            json.dumps([entry['category'], entry['n'], entry['m']]).encode()).hexdigest()[:16]
        if signature in seen:
            continue
        seen.add(signature)
        entries.append(entry)
    if not entries:
        print(f'{label}: 没有可用条目，跳过')
        return 0
    payload = json.dumps({'version': 2, 'entries': entries}, ensure_ascii=False,
                         separators=(',', ':')).encode('utf-8')
    target = out / f'{name}.json.gz'
    target.write_bytes(gzip.compress(payload, 9))
    print(f'{label}: {len(entries)} 条 -> {target.name} ({target.stat().st_size / 1024:.0f} KB)')
    return len(entries)


def kenney_sprites(bundle: Kenney, sizes: list[int], colors: int):
    jobs = [
        ('animal', bundle.paths('Animal Pack Remastered/Round (outline)/'), lambda stem: ANIMALS.get(stem, stem)),
        ('sea', bundle.paths('Fish Pack/', ), lambda stem: '小鱼'),
        ('plant', bundle.paths('Foliage Pack/', ), lambda stem: '小植物'),
        ('geometry', bundle.paths('Pattern Pack/',), lambda stem: '花纹'),
    ]
    for category, paths, namer in jobs:
        for path in paths:
            if '/Retina/' in path or '@2' in path:
                continue
            if category == 'sea' and ('skeleton' in path or not path.endswith('_outline.png')):
                continue
            if category == 'plant' and '/Leaves/' in path:
                continue
            try:
                image = bundle.open(path)
            except Exception:
                continue
            if min(image.size) < 16:
                continue
            stem = Path(path).stem
            for size in sizes:
                matrix, color_map = convert(image, size, colors)
                if not quality_ok(matrix, color_map, size):
                    continue
                yield pack.make_entry(
                    ident=f'kenney-{category}-{stem}-{size}', title=namer(stem),
                    category=category, size=size, matrix=matrix, colors=color_map,
                    source=f'kenney/{Path(path).parent.name}/{stem}', license='CC0-1.0')


BULK_PACKS: dict[str, list[str]] = {}
BULK_CAP = 900


def kenney_bulk(bundle: Kenney, sizes: list[int], colors: int, cap: int = BULK_CAP):
    for category, packs in BULK_PACKS.items():
        count = 0
        for pack_name in packs:
            if count >= cap:
                break
            prefix = f'2d/{pack_name}/'
            paths = [name for name in bundle.names
                     if prefix in name and name.lower().endswith('.png')
                     and '/Retina/' not in name and '@2' not in name
                     and '/Leaves/' not in name]
            print(f'  {pack_name}: {len(paths)} 张候选')
            for path in paths:
                if count >= cap:
                    break
                try:
                    image = bundle.open(path)
                except Exception:
                    continue
                if min(image.size) < 16 or image.width > 2048 or image.height > 2048:
                    continue
                for size in sizes:
                    matrix, color_map = convert(image, size, colors)
                    if not quality_ok(matrix, color_map, size):
                        continue
                    count += 1
                    yield pack.make_entry(
                        ident=f'kenney-{category}-{Path(path).stem}-{size}',
                        title=Path(path).stem.replace('_', ' ')[:14],
                        category=category, size=size, matrix=matrix, colors=color_map,
                        source=f'kenney/{pack_name}/{Path(path).name}', license='CC0-1.0')


def characters(bundle: Kenney, sizes: list[int], colors: int, limit: int | None = None):
    skins = [name for name in bundle.names
             if '/Character Pack/Skin/' in name and name.endswith('_head.png')]
    faces = bundle.paths('Character Pack/Face/Completes/')
    hairs = [name for name in bundle.names
             if '/Character Pack/Hair/' in name and name.endswith('.png')
             and not name.endswith('@2.png')]
    print(f'  角色素材：皮肤 {len(skins)}，表情 {len(faces)}，发型 {len(hairs)}')

    combos = [(skin, face, hair) for skin in skins for face in faces for hair in hairs]
    random.Random(2027).shuffle(combos)
    if limit:
        combos = combos[:limit]

    for index, (skin, face, hair) in enumerate(combos):
        try:
            head = bundle.open(skin)
            face_image = bundle.open(face)
            wig = bundle.open(hair)
        except Exception:
            continue
        side = 400
        canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
        hx, hy = (side - head.width) // 2, 150
        canvas.alpha_composite(head, (hx, hy))
        canvas.alpha_composite(face_image, (hx + (head.width - face_image.width) // 2,
                                            hy + (head.height - face_image.height) // 2))
        canvas.alpha_composite(wig, (hx + (head.width - wig.width) // 2,
                                     hy - int(head.height * 0.10)))
        bounds = canvas.getbbox()
        if bounds:
            canvas = canvas.crop(bounds)

        color_name = '黑'
        gender = 'Man'
        for folder, label in HAIR_COLORS.items():
            if f'/Hair/{folder}/' in hair:
                color_name = label
                break
        if 'Woman' in Path(hair).name:
            gender = 'Woman'
        title = f'{color_name}发{"小姐姐" if gender == "Woman" else "小哥哥"}'

        for size in sizes:
            matrix, color_map = convert(canvas, size, colors)
            if not quality_ok(matrix, color_map, size, min_colors=4):
                continue
            yield pack.make_entry(
                ident=f'char-{index}-{size}', title=title, category='person', size=size,
                matrix=matrix, colors=color_map,
                source=f'kenney/character-pack/{Path(hair).name}', license='CC0-1.0')


# Unicode 官方分类表，把 emoji 归到题材上
GROUP_TO_CATEGORY = {
    'Animals & Nature': 'animal',
    'Food & Drink': 'food',
    'Travel & Places': 'vehicle',
    'Activities': 'festival',
    'Objects': 'game',
    'People & Body': 'person',
    'Smileys & Emotion': 'person',
    'Symbols': 'geometry',
}
SUBGROUP_OVERRIDES = {
    'plant-flower': 'plant', 'plant-other': 'plant',
    'place-building': 'building', 'place-other': 'building', 'place-map': 'building',
    'game': 'game', 'event': 'festival',
    'transport-air': 'vehicle', 'transport-ground': 'vehicle', 'transport-water': 'vehicle',
}


def emoji_catalog(path: Path) -> dict[str, tuple[str, str]]:
    """解析 emoji-test.txt -> {hexcode: (category, name)}。

    只收单个码点的 emoji：带 ZWJ 的组合、肤色修饰、旗帜在格子图上辨识度太差。
    """
    catalog: dict[str, tuple[str, str]] = {}
    group = ''
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('# group:'):
            group = line.split(':', 1)[1].strip()
            continue
        if line.startswith('# subgroup:'):
            subgroup = line.split(':', 1)[1].strip()
            continue
        if ';' not in line or '#' not in line:
            continue
        code, rest = line.split(';', 1)
        code = code.strip()
        if len(code.split()) != 1:
            continue
        name = rest.split('#', 1)[1].strip().split(' ', 2)[-1]
        category = SUBGROUP_OVERRIDES.get(subgroup) or GROUP_TO_CATEGORY.get(group)
        if category is None or category == 'geometry':
            continue
        catalog[code.replace(' ', '-').lower()] = (category, name[:12])
    return catalog


def twemoji(archive: Path, sizes: list[int], colors: int):
    """只转按题材挑好的那些：Twemoji 没有题材元数据，全量转只能瞎归类。"""
    sys.path.insert(0, str(ROOT / 'scripts'))
    from build_twemoji_gallery import PICKS  # noqa: E402

    wanted = {code: (category, title)
              for category, items in PICKS.items() for code, title in items}
    catalog = emoji_catalog(Path('tmp/emoji-test.txt'))
    for code, (category, name) in catalog.items():
        wanted.setdefault(code, (category, name))
    print(f'  Twemoji: {len(wanted)} 个（含 Unicode 分类的 {len(catalog)} 个）')
    with zipfile.ZipFile(archive) as z:
        available = {Path(name).stem: name for name in z.namelist()
                     if '/assets/72x72/' in name and name.endswith('.png')}
        for code, (category, title) in wanted.items():
            name = available.get(code)
            if name is None:
                print(f'  缺少 {code}')
                continue
            with z.open(name) as handle:
                try:
                    image = Image.open(io.BytesIO(handle.read())).convert('RGBA')
                except Exception:
                    continue
            for size in sizes:
                matrix, color_map = convert(image, size, colors)
                if not quality_ok(matrix, color_map, size) or slab_like(matrix, color_map):
                    continue
                yield pack.make_entry(
                    ident=f'twemoji-{code}-{size}', title=title, category=category,
                    size=size, matrix=matrix, colors=color_map,
                    source=f'twemoji/{code}.png', license='CC-BY-4.0')


def main() -> int:
    try:
        sys.stdout.reconfigure(errors='replace')  # type: ignore[attr-defined]
    except Exception:
        pass
    parser = argparse.ArgumentParser(description='构建全部内置图库')
    parser.add_argument('--kenney', type=Path, required=True)
    parser.add_argument('--twemoji', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=ROOT / 'backend/blindbox/gallery')
    parser.add_argument('--colors', type=int, default=16)
    parser.add_argument('--character-limit', type=int, default=0)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    bundle = Kenney(args.kenney)

    total = 0
    total += build(kenney_sprites(bundle, [48, 58], args.colors), args.out,
                   'builtin', 'Kenney 精选')
    total += build(kenney_bulk(bundle, [48], args.colors), args.out,
                   'builtin-bulk', 'Kenney 批量')
    total += build(characters(bundle, [48, 58], args.colors, args.character_limit or None),
                   args.out, 'builtin-characters', '角色头像')
    total += build(twemoji(args.twemoji, [48, 58, 100], args.colors), args.out,
                   'builtin-twemoji', 'Twemoji')
    print(f'\n合计 {total} 条')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
