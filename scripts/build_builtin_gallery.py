"""从本地素材包构建内置图库（提交进仓库，用户不用联网）。

用法：
    # 1) 先下载 Kenney 的 CC0 素材包（任选其一）
    #    - 官网 https://kenney.nl/assets 点 Download，或
    #    - 镜像 https://github.com/shorepine/kenney 整包 zip
    # 2) 解压后指向目录
    python scripts/build_builtin_gallery.py --sprites .\\kenney\\2d --out backend/blindbox/gallery

素材授权：Kenney 的资源是 CC0，可商用、无需署名；仍在此处记录来源，便于追溯。
"""
from __future__ import annotations

import argparse
import colorsys
import gzip
import json
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.blindbox.art import CATEGORIES  # noqa: E402
from backend.blindbox.catalog import from_matrix  # noqa: E402
from backend.generation import Strategy, generate  # noqa: E402
from backend.palette import load_palette  # noqa: E402

ANIMALS = {
    'bear': '小熊', 'buffalo': '水牛', 'chick': '小鸡', 'chicken': '母鸡', 'cow': '奶牛',
    'crocodile': '鳄鱼', 'dog': '小狗', 'duck': '鸭子', 'elephant': '大象', 'frog': '青蛙',
    'giraffe': '长颈鹿', 'goat': '山羊', 'gorilla': '大猩猩', 'hippo': '河马', 'horse': '小马',
    'monkey': '猴子', 'moose': '麋鹿', 'narwhal': '独角鲸', 'owl': '猫头鹰', 'panda': '熊猫',
    'parrot': '鹦鹉', 'penguin': '企鹅', 'pig': '小猪', 'rabbit': '兔子', 'rhino': '犀牛',
    'sloth': '树懒', 'snake': '小蛇', 'walrus': '海象', 'whale': '鲸鱼', 'zebra': '斑马',
}
FISH_COLORS = {
    'blue': '蓝', 'brown': '棕', 'green': '绿', 'grey': '灰', 'orange': '橙',
    'pink': '粉', 'red': '红', 'yellow': '黄', 'purple': '紫', 'white': '白',
}


def plant_name(image: Image.Image) -> str:
    """按形状猜个小名字，比「像素植物 07」友好一点。"""
    width, height = image.size
    pixels = image.convert('RGBA').resize((32, 32))
    colors = [pixel for pixel in pixels.getdata() if pixel[3] > 128]
    if not colors:
        return '小植物'
    brown = sum(1 for r, g, b, _ in colors if r > g > b and r > 110)
    if width > height * 1.5:
        return '灌木'
    if brown > len(colors) * 0.18:
        return '小树'
    return '小花'


def convert(image: Image.Image, size: int, colors: int) -> tuple[list, dict[str, str]]:
    matrix, _, _, _ = generate(image, Strategy(algorithm='flat', size=size, colors=colors))
    palette = load_palette().set_index('id')
    used = {code for row in matrix for code in row if code}
    return matrix.tolist(), {code: palette.loc[code, 'hex'] for code in used}


def build(sprites: Path, out: Path) -> int:
    entries: list[dict] = []
    sources = [
        ('animal', sprites / 'Animal Pack Remastered' / 'Round (outline)', '*.png', 'kenney/animal-pack'),
        ('sea', sprites / 'Fish Pack', 'fish_*_outline.png', 'kenney/fish-pack'),
        ('plant', sprites / 'Foliage Pack', 'foliagePack_*.png', 'kenney/foliage-pack'),
    ]

    for category, folder, pattern, source in sources:
        if not folder.is_dir():
            print(f'  跳过 {category}: 找不到 {folder}')
            continue
        for path in sorted(folder.glob(pattern)):
            stem = path.stem
            # 灰/白/棕的鱼转化后发灰，看着像一团糊，跳过
            if category == 'sea' and stem.split('_')[1] in {'grey', 'white', 'brown'}:
                continue
            if category == 'animal':
                title = ANIMALS.get(stem)
            elif category == 'sea':
                key = stem.removeprefix('fish_').removesuffix('_outline')
                title = f'{FISH_COLORS.get(key, "")}小鱼' if key in FISH_COLORS else '小鱼'
            else:
                title = None
            with Image.open(path) as raw:
                image = ImageOps.exif_transpose(raw).convert('RGBA')
                if category == 'plant':
                    title = plant_name(image)
                if min(image.size) < 16:
                    continue
                for size in (29, 48):
                    matrix, colors = convert(image, size, 16)
                    beads = sum(1 for row in matrix for cell in row if cell)
                    fill = beads / (size * size)
                    # 太糊/太空/占满整版/几乎无彩色的转换结果都不适合做图纸
                    if len(colors) < 3 or fill < 0.22 or fill > 0.94:
                        continue
                    sats = []
                    for hex_ in set(colors.values()):
                        red, green, blue = (int(hex_[index:index + 2], 16) / 255 for index in (1, 3, 5))
                        sats.append(colorsys.rgb_to_hsv(red, green, blue)[1])
                    if sum(sats) / len(sats) < 0.18:
                        continue
                    entries.append({
                        'id': f'kenney-{category}-{stem}-{size}',
                        'title': f'{title or stem}',
                        'category': category,
                        'size': size,
                        'matrix': matrix,
                        'colors': colors,
                        'source': f'{source}/{path.name}',
                        'license': 'CC0-1.0',
                    })
            print(f'  [OK] {category}/{title}')

    out.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({'version': 1, 'entries': entries}, ensure_ascii=False,
                         separators=(',', ':')).encode('utf-8')
    target = out / 'builtin.json.gz'
    target.write_bytes(gzip.compress(payload, 9))
    print(f'\n{len(entries)} 条（29/48 各一份）-> {target} ({target.stat().st_size / 1024:.0f} KB)')
    (out / 'NOTICE.md').write_text(
        '# 内置图库素材来源\n\n'
        '本目录的 `builtin.json.gz` 由 [Kenney](https://kenney.nl/assets) 的素材转成拼豆图纸，\n'
        '全部素材为 **CC0 1.0**（公有领域贡献，可商用、无需署名）。\n\n'
        '用到的素材包：\n'
        '- Animal Pack Remastered\n- Fish Pack\n- Foliage Pack\n\n'
        '重新生成：\n\n```powershell\n'
        'python scripts/build_builtin_gallery.py --sprites <解压后的 2d 目录>\n'
        '```\n\n'
        f'当前共 {len(entries)} 条（29×29 与 48×48 各一份）。\n',
        encoding='utf-8')
    return len(entries)


def main() -> int:
    parser = argparse.ArgumentParser(description='构建内置盲盒图库')
    parser.add_argument('--sprites', type=Path, required=True, help='Kenney 解压后的 2d 目录')
    parser.add_argument('--out', type=Path, default=ROOT / 'backend/blindbox/gallery')
    args = parser.parse_args()
    if not args.sprites.is_dir():
        parser.error(f'{args.sprites} 不是目录')
    total = build(args.sprites, args.out)
    return 0 if total else 1


if __name__ == '__main__':
    raise SystemExit(main())
