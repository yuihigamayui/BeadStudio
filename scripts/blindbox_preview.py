"""生成盲盒样张拼版，用来人工检查 8 个分类的出图质量。

用法：
    python scripts/blindbox_preview.py [边长] [每类张数]

输出 blindbox-sheet.png。
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from backend.blindbox.art import CATEGORIES
from backend.blindbox.generators import GENERATORS
from backend.blindbox.preview import render
from backend.pattern_generator import font

SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 29
PER = int(sys.argv[2]) if len(sys.argv) > 2 else 4
CELL = 14
LIMIT = 720


def main() -> None:
    columns = PER
    rows = len(CATEGORIES)
    tile = SIZE * CELL + 24
    label = 26
    sheet = Image.new('RGB', (columns * tile + 90, rows * (tile + label) + 20), 'white')
    draw = ImageDraw.Draw(sheet)
    small = font(15)

    for row, (key, name) in enumerate(CATEGORIES.items()):
        y = 20 + row * (tile + label)
        draw.text((12, y + tile // 2), name, fill='#333', font=font(18))
        for column in range(columns):
            seed = row * 1000 + column
            rng = random.Random(seed)
            art = GENERATORS[key](rng, SIZE)
            image = render(art, CELL).resize((tile - 10, tile - 10), Image.Resampling.LANCZOS)
            sheet.paste(image, (90 + column * tile + 5, y + 5), image)
            draw.text((90 + column * tile + 8, y + tile - 2), art.title[:10], fill='#777', font=small)
            draw.text((90 + column * tile + tile - 26, y + 2),
                      f"{len(art.colors())}色", fill='#aaa', font=small)

    output = Path('blindbox-sheet.png')
    sheet.save(output, optimize=True)
    print('wrote', output.resolve(), sheet.size)


if __name__ == '__main__':
    main()
