r"""用 Kenney 的分层角色包批量合成人物图纸。

角色包把「皮肤 / 脸 / 头发 / 衣服 / 裤子 / 鞋」拆成了独立 PNG，这里取
「皮肤头 + 完整表情 + 发型」三层做**头像**——比全身像更适合 48×48 的格子，
五官还能占 2–3 颗豆子，看得清。

用法：
    python scripts/build_character_gallery.py --zip .\kenney.zip --count 48
    python scripts/build_character_gallery.py --pack .\kenney\2d\Character Pack --count 48
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.blindbox.preview import render  # noqa: E402
from backend.generation import Strategy, generate  # noqa: E402
from backend.palette import load_palette  # noqa: E402
from backend.pattern_generator import font  # noqa: E402

SKIN = [
    'Skin/Tint 1/tint1_head.png', 'Skin/Tint 2/tint2_head.png', 'Skin/Tint 3/tint3_head.png',
    'Skin/Tint 4/tint4_head.png', 'Skin/Tint 5/tint5_head.png', 'Skin/Tint 6/tint6_head.png',
    'Skin/Tint 7/tint7_head.png', 'Skin/Tint 8/tint8_head.png',
]
SECONDARY = ['Face/Completes/face1.png', 'Face/Completes/face2.png',
             'Face/Completes/face3.png', 'Face/Completes/face4.png']
HAIR_COLORS = {'Black': '黑', 'Blonde': '金', 'Brown 1': '棕', 'Brown 2': '栗',
               'Grey': '灰', 'Red': '红', 'Tan': '浅棕', 'White': '白'}


def open_pack(path: Path):
    """支持直接读 zip 或解压后的目录。"""
    if path.is_dir():
        root = path
        return lambda name: Image.open(root / name).convert('RGBA')
    archive = zipfile.ZipFile(path)
    prefix = next((name.split('Character Pack/')[0] + 'Character Pack/'
                   for name in archive.namelist() if '/Character Pack/' in name), '')

    def load(name: str) -> Image.Image:
        with archive.open(prefix + name) as handle:
            return Image.open(handle).convert('RGBA')

    return load


def compose(load, skin: str, face: str, hair: str) -> Image.Image:
    head = load(skin)
    face_image = load(face)
    wig = load(hair)
    # 画布留足上方空间：长发会垂到下巴以下，短画布会被裁掉
    side = 400
    canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    hx, hy = (side - head.width) // 2, 150
    canvas.alpha_composite(head, (hx, hy))
    canvas.alpha_composite(face_image, (hx + (head.width - face_image.width) // 2,
                                        hy + (head.height - face_image.height) // 2))
    # 发型按「顶部略高于头顶」对齐：短发放额前，长发自然垂到下巴以下
    wig_y = hy - int(head.height * 0.10)
    canvas.alpha_composite(wig, (hx + (head.width - wig.width) // 2, wig_y))
    # 裁掉四周空白，让头像占满画布（不然转成图纸后主体太小）
    bounds = canvas.getbbox()
    return canvas.crop(bounds) if bounds else canvas


def to_matrix(image: Image.Image, size: int, colors: int):
    matrix, _, _, _ = generate(image, Strategy(algorithm='flat', size=size, colors=colors))
    palette = load_palette().set_index('id')
    used = {code for row in matrix for code in row if code}
    return matrix.tolist(), {code: palette.loc[code, 'hex'] for code in used}


def main() -> int:
    try:
        sys.stdout.reconfigure(errors='replace')  # type: ignore[attr-defined]
    except Exception:
        pass
    parser = argparse.ArgumentParser(description='合成人物图纸并写入内置图库')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--zip', type=Path, help='Kenney 整包 zip')
    group.add_argument('--pack', type=Path, help='解压后的 Character Pack 目录')
    parser.add_argument('--count', type=int, default=48)
    parser.add_argument('--colors', type=int, default=20)
    parser.add_argument('--sizes', default='48,58')
    parser.add_argument('--seed', type=int, default=2027)
    parser.add_argument('--out', type=Path, default=ROOT / 'backend/blindbox/gallery')
    args = parser.parse_args()

    load = open_pack(args.zip or args.pack)
    hairs = []
    colors = list(HAIR_COLORS.items())
    for folder, label in colors:
        for index in range(1, 15):
            for gender in ('Man', 'Woman'):
                name = f'{folder.lower().replace(" ", "")}{gender}{index}.png'
                path = f'Hair/{folder}/{name}'
                try:
                    load(path).close()
                except Exception:
                    continue
                hairs.append((path, label, gender))
    print(f'发型 {len(hairs)} 个，皮肤 {len(SKIN)} 种，表情 {len(SECONDARY)} 种')

    rng = random.Random(args.seed)
    sizes = [int(value) for value in args.sizes.split(',')]
    entries = []
    tiles = []
    for index in range(args.count):
        skin = rng.choice(SKIN)
        face = rng.choice(SECONDARY)
        hair, label, gender = rng.choice(hairs)
        portrait = compose(load, skin, face, hair)
        title = f'{label}发{"小姐姐" if gender == "Woman" else "小哥哥"}'
        for size in sizes:
            matrix, color_map = to_matrix(portrait, size, args.colors)
            beads = sum(1 for row in matrix for cell in row if cell)
            if beads < size * size * 0.15:
                continue
            entries.append({
                'id': f'char-{index}-{size}',
                'title': title,
                'category': 'person',
                'size': size,
                'matrix': matrix,
                'colors': color_map,
                'source': f'kenney/character-pack/{hair} + {skin} + {face}',
                'license': 'CC0-1.0',
            })
        tiles.append((title, to_matrix(portrait, 48, args.colors)[0]))

    args.out.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({'version': 1, 'entries': entries}, ensure_ascii=False,
                         separators=(',', ':')).encode('utf-8')
    target = args.out / 'builtin-characters.json.gz'
    target.write_bytes(gzip.compress(payload, 9))
    print(f'{len(entries)} 条 -> {target} ({target.stat().st_size / 1024:.0f} KB)')

    # 样张
    columns = 8
    cell = 150
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * cell, rows * (cell + 18)), 'white')
    draw = ImageDraw.Draw(sheet)
    palette = load_palette().set_index('id')
    for index, (title, matrix) in enumerate(tiles):
        cells = {(x, y): (code, palette.loc[code, 'hex'])
                 for y, row in enumerate(matrix) for x, code in enumerate(row) if code}
        from backend.blindbox.art import Artwork
        art = Artwork('person', title, cells, len(matrix))
        image = render(art, max(3, cell // max(1, len(matrix)))).convert('RGBA')
        plate = Image.new('RGBA', image.size, (255, 255, 255, 255))
        plate.alpha_composite(image)
        image = plate.convert('RGB').resize((cell - 8, cell - 8), Image.Resampling.LANCZOS)
        x, y = (index % columns) * cell, (index // columns) * (cell + 18)
        sheet.paste(image, (x + 4, y + 4))
        draw.text((x + 5, y + cell - 4), title[:8], fill='#666', font=font(10))
    sheet.save(ROOT / 'tmp' / 'characters.png')
    print('样张 -> tmp/characters.png')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
