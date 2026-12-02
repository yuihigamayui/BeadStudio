"""把本地图片或图片 URL 导入盲盒图库。

用法：
    python scripts/blindbox_import.py 图片1.png 图片2.jpg --category animal --size 48
    python scripts/blindbox_import.py --urls urls.txt --category food --size 29
    python scripts/blindbox_import.py 某目录 --category plant --dry-run

导入时会把图片转成 MARD 色号的图纸矩阵，并把原图复制进
data/blindbox-gallery/images/，之后盲盒就能抽到它们（provider=gallery）。

注意：图库内容会被分发给使用者，请只导入你拥有使用权或已获授权的图片，
并在 entry 里保留来源（--source 或 urls 文件里的备注）。爬取前请先确认
目标站点的 robots.txt 与版权声明。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import uuid
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.blindbox.art import CATEGORIES  # noqa: E402
from backend.blindbox.catalog import Gallery  # noqa: E402
from backend.generation import Strategy, generate  # noqa: E402
from backend.palette import load_palette  # noqa: E402

MAX_BYTES = 20_000_000
IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp'}
# 和 backend/main.py 用同一个数据目录（打包版由 app.py 注入 BEAD_DATA）
DATA_ROOT = Path(os.environ.get('BEAD_DATA', ROOT / 'data'))


def load_image(source: str) -> tuple[Image.Image, str]:
    if source.startswith(('http://', 'https://')):
        request = Request(source, headers={'User-Agent': 'BeadStudio-Importer/1.0'})
        with urlopen(request, timeout=30) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('图片超过 20MB')
        name = Path(urlparse(source).path).name or 'download'
        return Image.open(io.BytesIO(raw)), name
    path = Path(source)
    return Image.open(path), path.name


def iter_zip(zip_path: Path):
    """素材包（例如 Kenney 的 CC0 包）通常是一大堆 png，直接整包导入。"""
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            name = Path(info.filename)
            if info.is_dir() or name.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            if name.name.startswith(('.', '__MACOSX')) or '__MACOSX' in info.filename:
                continue
            if info.file_size > MAX_BYTES:
                continue
            data = archive.read(info)
            try:
                yield Image.open(io.BytesIO(data)), name.stem
            except Exception:
                continue


def iter_sources(targets: list[str]):
    for target in targets:
        try:
            if Path(target).suffix.lower() == '.zip':
                print(f'  解包 {Path(target).name} …')
                yield from iter_zip(Path(target))
            else:
                yield load_image(target)
        except Exception as exc:  # 单个文件坏掉不该中断整批导入
            print(f'  跳过 {target}: {exc}')


def convert(image: Image.Image, size: int, colors: int | None) -> tuple[list, dict[str, str]]:
    """用线上同一套算法转成图纸，保证图库和用户自己生成的结果一致。"""
    strategy = Strategy(algorithm='pindou_refine', size=size, colors=colors, fit='pad')
    try:
        matrix, rgb, _, metrics = generate(image, strategy)
    except RuntimeError:
        strategy = Strategy(algorithm='flat', size=size, colors=colors, fit='pad')
        matrix, rgb, _, metrics = generate(image, strategy)

    palette = load_palette().set_index('id')
    used = {code for row in matrix for code in row if code}
    colors_map = {code: palette.loc[code, 'hex'] for code in used}
    return matrix.tolist(), colors_map


def main() -> int:
    try:  # GBK 控制台下打印特殊符号会崩，宁可显示成问号
        sys.stdout.reconfigure(errors='replace')  # type: ignore[attr-defined]
    except Exception:
        pass
    parser = argparse.ArgumentParser(description='导入盲盒图库')
    parser.add_argument('images', nargs='*', help='图片路径或目录')
    parser.add_argument('--urls', type=Path, help='每行一个图片 URL，# 开头为注释')
    parser.add_argument('--category', required=True, choices=sorted(CATEGORIES))
    parser.add_argument('--size', type=int, default=48, choices=[29, 48, 58, 100])
    parser.add_argument('--colors', type=int, default=16)
    parser.add_argument('--title', help='标题前缀，默认用文件名')
    parser.add_argument('--source', default='', help='来源说明，会写进图库条目')
    parser.add_argument('--grid', help='把整张图切成 NxM 后逐格导入，例如 8x8（适合精灵图集）')
    parser.add_argument('--dry-run', action='store_true', help='只转换不写入')
    args = parser.parse_args()

    targets: list[str] = []
    for item in args.images:
        path = Path(item)
        if path.is_dir():
            targets += [str(child) for child in sorted(path.iterdir())
                        if child.suffix.lower() in IMAGE_SUFFIXES | {'.zip'}]
        else:
            targets.append(item)
    if args.urls:
        for line in args.urls.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if line and not line.startswith('#'):
                targets.append(line)
    if not targets:
        parser.error('没有可导入的图片')

    grid = None
    if args.grid:
        try:
            columns, rows = (int(part) for part in args.grid.lower().split('x'))
            if columns < 1 or rows < 1:
                raise ValueError
        except ValueError:
            parser.error('--grid 需要形如 8x8')
        grid = (columns, rows)

    gallery = Gallery(lambda: DATA_ROOT)
    entries = gallery.load_user()
    existing = {entry.get('signature') for entry in entries}
    images_dir = gallery.root / 'images'
    images_dir.mkdir(parents=True, exist_ok=True)
    added = 0

    def import_one(piece: Image.Image, label: str) -> None:
        nonlocal added
        if piece.width < 8 or piece.height < 8:
            print(f'  跳过 {label}: 太小')
            return
        if piece.getchannel('A').getextrema()[1] < 8:
            return
        matrix, colors = convert(piece, args.size, args.colors)
        signature = f'{args.category}:{args.size}:{json.dumps(matrix)[:120]}'
        if signature in existing:
            print(f'  跳过 {label}: 图库里已有')
            return

        title = f'{args.title} {label}' if args.title else Path(label).stem
        if not args.dry_run:
            stored = images_dir / f'{uuid.uuid4().hex[:12]}.png'
            piece.save(stored)
            entries.append({
                'id': uuid.uuid4().hex,
                'title': title,
                'category': args.category,
                'size': args.size,
                'matrix': matrix,
                'colors': colors,
                'source': args.source or label,
                'file': stored.name,
                'added': date.today().isoformat(),
                'signature': signature,
            })
            existing.add(signature)
        added += 1
        print(f'  [OK] {title} ({args.category} {args.size}×{args.size} {len(colors)}色)')

    for image, name in iter_sources(targets):
        with image:
            try:
                full = ImageOps.exif_transpose(image).convert('RGBA')
            except Exception as exc:
                print(f'  跳过 {name}: {exc}')
                continue
            if grid is None:
                import_one(full, name)
                continue
            columns, rows = grid
            cell_width, cell_height = full.width // columns, full.height // rows
            if cell_width < 8 or cell_height < 8:
                print(f'  跳过 {name}: 切成 {columns}x{rows} 后每格太小')
                continue
            for row in range(rows):
                for column in range(columns):
                    piece = full.crop((column * cell_width, row * cell_height,
                                       (column + 1) * cell_width, (row + 1) * cell_height))
                    import_one(piece, f'{Path(name).stem}-{row}{column}')

    if args.dry_run:
        print(f'\n预演完成：{added} 张可导入（未写入）')
        return 0

    gallery.save(entries)
    print(f'\n已写入 {added} 张，图库共 {len(entries)} 张 -> {gallery.index_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
