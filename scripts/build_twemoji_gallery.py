r"""把 Twemoji 转成拼豆图纸，补进内置图库。

Twemoji 是 CC-BY 4.0（需署名），72×72 的扁平彩色 PNG，正好适合落格子：
形状大、颜色少、透明背景。这里按题材挑了一批常用图标。

用法：
    python scripts/build_twemoji_gallery.py
    python scripts/build_twemoji_gallery.py --sizes 48 --sleep 0.05
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import ssl
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.blindbox.art import Artwork  # noqa: E402
from backend.blindbox.preview import render  # noqa: E402
from backend.generation import Strategy, generate  # noqa: E402
from backend.palette import load_palette  # noqa: E402
from backend.pattern_generator import font  # noqa: E402

CDN = 'https://cdn.jsdelivr.net/gh/jdecked/twemoji@latest/assets/72x72/{code}.png'
CTX = ssl._create_unverified_context()

# 题材 -> [(codepoint, 标题)]
PICKS: dict[str, list[tuple[str, str]]] = {
    'animal': [
        ('1f431', '小猫'), ('1f436', '小狗'), ('1f43c', '熊猫'), ('1f98a', '狐狸'),
        ('1f430', '兔子'), ('1f43b', '小熊'), ('1f438', '青蛙'), ('1f437', '小猪'),
        ('1f435', '猴子'), ('1f42f', '老虎'), ('1f428', '考拉'), ('1f42e', '奶牛'),
        ('1f434', '小马'), ('1f411', '小羊'), ('1f414', '小鸡'), ('1f427', '企鹅'),
        ('1f981', '狮子'), ('1f43a', '小狼'), ('1f984', '独角兽'), ('1f439', '仓鼠'),
    ],
    'food': [
        ('1f34e', '苹果'), ('1f353', '草莓'), ('1f370', '蛋糕'), ('1f369', '甜甜圈'),
        ('1f355', '披萨'), ('1f354', '汉堡'), ('1f35f', '薯条'), ('1f35c', '拉面'),
        ('1f363', '寿司'), ('1f366', '冰淇淋'), ('1f36d', '棒棒糖'), ('1f9c1', '纸杯蛋糕'),
        ('2615', '咖啡'), ('1f9cb', '珍奶'), ('1f349', '西瓜'), ('1f347', '葡萄'),
        ('1f951', '牛油果'), ('1f35e', '面包'), ('1f95e', '松饼'), ('1f36b', '巧克力'),
    ],
    'plant': [
        ('1f338', '樱花'), ('1f33b', '向日葵'), ('1f335', '仙人掌'), ('1f344', '蘑菇'),
        ('1f332', '松树'), ('1f337', '郁金香'), ('1f339', '玫瑰'), ('1f33f', '香草'),
        ('1f341', '枫叶'), ('1f333', '大树'),
    ],
    'festival': [
        ('1f381', '礼物'), ('1f384', '圣诞树'), ('1f383', '南瓜灯'), ('2764', '爱心'),
        ('2b50', '星星'), ('1f389', '彩带'), ('1f388', '气球'), ('1f9e7', '红包'),
        ('1f382', '生日蛋糕'), ('1f56f', '蜡烛'),
    ],
    'vehicle': [
        ('1f697', '小汽车'), ('1f680', '火箭'), ('26f5', '帆船'), ('1f6b2', '自行车'),
        ('1f682', '火车'), ('2708', '飞机'), ('1f68c', '巴士'), ('1f6f5', '踏板车'),
    ],
    'building': [
        ('1f3e0', '小屋'), ('1f3f0', '城堡'), ('26e9', '鸟居'), ('1f5fc', '塔'),
        ('1f3db', '博物馆'), ('1f3ed', '工厂'), ('1f3e5', '医院'), ('1f3eb', '学校'),
    ],
    'game': [
        ('2694', '双剑'), ('1f6e1', '盾牌'), ('1f9ea', '试管'), ('1f48e', '宝石'),
        ('1f5dd', '钥匙'), ('1f3c6', '奖杯'), ('1f3b2', '骰子'), ('1fa99', '金币'),
    ],
    'astro': [
        ('1fa90', '行星'), ('1f319', '月亮'), ('2604', '彗星'), ('1f31f', '星星'),
        ('1f52d', '望远镜'), ('1f6f0', '卫星'), ('2600', '太阳'),
    ],
    'sea': [
        ('1f41f', '小鱼'), ('1f420', '热带鱼'), ('1f419', '章鱼'), ('1f980', '螃蟹'),
        ('1f42c', '海豚'), ('1f433', '鲸鱼'), ('1f41a', '贝壳'), ('1f991', '鱿鱼'),
    ],
    'insect': [
        ('1f98b', '蝴蝶'), ('1f41d', '蜜蜂'), ('1f41e', '瓢虫'), ('1f41c', '蚂蚁'),
        ('1f577', '蜘蛛'), ('1f40c', '蜗牛'),
    ],
    'person': [
        ('1f466', '小男孩'), ('1f467', '小女孩'), ('1f469', '女生'), ('1f468', '男生'),
        ('1f9d1', '人物'), ('1f474', '爷爷'), ('1f475', '奶奶'), ('1f476', '宝宝'),
    ],
    'geometry': [
        ('1f537', '蓝色菱形'), ('1f536', '橙色菱形'), ('1f53a', '红三角'), ('1f7e3', '紫色圆'),
        ('1f7e9', '绿色方块'), ('2b1b', '黑色方块'), ('1f536', '菱形'),
    ],
}


def fetch(code: str) -> bytes | None:
    url = CDN.format(code=code)
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'BeadStudio/1.0'})
            return urllib.request.urlopen(request, timeout=30, context=CTX).read()
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None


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
    parser = argparse.ArgumentParser(description='Twemoji -> 内置图库')
    parser.add_argument('--sizes', default='48,58')
    parser.add_argument('--colors', type=int, default=16)
    parser.add_argument('--sleep', type=float, default=0.08)
    parser.add_argument('--out', type=Path, default=ROOT / 'backend/blindbox/gallery')
    args = parser.parse_args()

    sizes = [int(value) for value in args.sizes.split(',')]
    entries = []
    tiles = []
    for category, picks in PICKS.items():
        for code, title in picks:
            raw = fetch(code)
            if raw is None:
                print(f'  跳过 {category}/{title}（下载失败）')
                continue
            with Image.open(io.BytesIO(raw)) as image:
                rgba = image.convert('RGBA')
                for size in sizes:
                    matrix, colors = to_matrix(rgba, size, args.colors)
                    beads = sum(1 for row in matrix for cell in row if cell)
                    if len(colors) < 2 or beads < size * size * 0.12:
                        continue
                    entries.append({
                        'id': f'twemoji-{category}-{code}-{size}',
                        'title': title,
                        'category': category,
                        'size': size,
                        'matrix': matrix,
                        'colors': colors,
                        'source': f'twemoji/{code}.png',
                        'license': 'CC-BY-4.0',
                    })
                tiles.append((title, to_matrix(rgba, 48, args.colors)[0]))
            print(f'  [OK] {category}/{title}')
            time.sleep(args.sleep)

    args.out.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({'version': 1, 'entries': entries}, ensure_ascii=False,
                         separators=(',', ':')).encode('utf-8')
    target = args.out / 'builtin-twemoji.json.gz'
    target.write_bytes(gzip.compress(payload, 9))
    print(f'\n{len(entries)} 条 -> {target} ({target.stat().st_size / 1024:.0f} KB)')

    columns = 10
    cell = 130
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * cell, rows * (cell + 16)), 'white')
    draw = ImageDraw.Draw(sheet)
    palette = load_palette().set_index('id')
    for index, (title, matrix) in enumerate(tiles):
        cells = {(x, y): (code, palette.loc[code, 'hex'])
                 for y, row in enumerate(matrix) for x, code in enumerate(row) if code}
        art = Artwork('icon', title, cells, len(matrix))
        image = render(art, max(2, cell // max(1, len(matrix)))).convert('RGBA')
        plate = Image.new('RGBA', image.size, (255, 255, 255, 255))
        plate.alpha_composite(image)
        image = plate.convert('RGB').resize((cell - 8, cell - 8), Image.Resampling.LANCZOS)
        x, y = (index % columns) * cell, (index // columns) * (cell + 16)
        sheet.paste(image, (x + 4, y + 4))
        draw.text((x + 5, y + cell - 3), title[:6], fill='#666', font=font(10))
    sheet.save(ROOT / 'tmp' / 'twemoji.png')
    print('样张 -> tmp/twemoji.png')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
