"""把 Artwork 渲染成可预览的 PNG（圆豆效果，和清单/导出图区分开）。"""
from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw

from backend.blindbox.art import Artwork

PADDING = 12


def render(art: Artwork, cell: int = 14, background: tuple[int, int, int, int] = (255, 255, 255, 0)) -> Image.Image:
    width = art.size * cell + PADDING * 2
    image = Image.new('RGBA', (width, width), background)
    draw = ImageDraw.Draw(image)
    radius = cell * 0.44
    for (x, y), (_, hex_) in art.cells.items():
        cx = PADDING + (x + 0.5) * cell
        cy = PADDING + (y + 0.5) * cell
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=hex_)
    return image


def png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format='PNG', optimize=True)
    return buffer.getvalue()
