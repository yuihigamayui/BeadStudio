"""盲盒 HTTP 接口：开盲盒、换一个、就它了。"""
from __future__ import annotations

import threading
import uuid
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.blindbox.art import CATEGORIES
from backend.blindbox.catalog import BlindBox, from_matrix
from backend.blindbox.styles import COMPLEXITIES, STYLES, color_cap, complexity_label, label_of
from backend.blindbox.preview import png_bytes, render

SIZES = [29, 48, 58, 100]


class DrawRequest(BaseModel):
    categories: list[str] = Field(default_factory=list, max_length=len(CATEGORIES))
    size: int = Field(48, ge=10, le=100)
    colors: int | None = Field(16, ge=4, le=32)
    exclude: list[str] = Field(default_factory=list, max_length=200)
    seed: int | None = Field(None, ge=0, le=2 ** 32 - 1)
    provider: Literal['auto', 'procedural', 'gallery'] = 'auto'
    style: str = 'classic'
    complexity: int = Field(2, ge=1, le=3)


def blindbox_routes(db, get, put, data_directory):
    # 传 callable 而不是调用结果：图库目录要跟着数据目录走（含测试里的 monkeypatch）
    box = BlindBox(data_directory)
    # 上万条元数据第一次解析要一秒多，启动时就热好，别让第一笔请求等
    box.gallery.builtin()
    lock = threading.Lock()

    router = APIRouter(prefix='/api/v1/blindbox', tags=['blindbox'])

    def preview_url(ident: str) -> str:
        return f'/api/v1/blindbox/draws/{ident}/preview.png'

    @router.get('/catalog')
    def catalog():
        entries = box.gallery.load()
        counts: dict[str, int] = {}
        for entry in entries:
            key = entry.get('category')
            counts[key] = counts.get(key, 0) + 1
        return {
            'categories': [
                {'key': key, 'label': label, 'gallery': counts.get(key, 0)}
                for key, label in CATEGORIES.items()
            ],
            'sizes': SIZES,
            'styles': [{'key': key, 'label': info['label']} for key, info in STYLES.items()],
            'complexities': [{'value': value, 'label': info['label'], 'colors': info['colors']}
                             for value, info in COMPLEXITIES.items()],
            'defaults': {'size': 48, 'colors': 16, 'style': 'classic', 'complexity': 2},
            'providers': ['procedural'] + (['gallery'] if entries else []),
            'gallery_entries': len(entries),
            'builtin_entries': len(box.gallery.builtin()),
            'user_entries': len(box.gallery.load_user()),
        }

    @router.post('/draws', status_code=201)
    def draw(body: DrawRequest):
        unknown = [key for key in body.categories if key not in CATEGORIES]
        if unknown:
            raise HTTPException(422, '未知分类：' + '、'.join(unknown))
        if body.style not in STYLES:
            raise HTTPException(422, '未知风格：' + body.style)
        limit = body.colors
        if limit is not None:
            limit = min(limit, color_cap(body.complexity))
        else:
            limit = color_cap(body.complexity)
        with lock:
            result = box.draw(
                categories=body.categories, size=body.size, limit=limit,
                exclude=body.exclude, seed=body.seed, provider=body.provider,
                style=body.style, complexity=body.complexity,
            )
        payload = result.public(preview_url(result.id))
        payload['accept_url'] = f'/api/v1/blindbox/draws/{result.id}/accept'
        return payload

    @router.get('/draws/{ident}/preview.png')
    def preview(ident: str):
        result = box.get(ident)
        if result is None:
            raise HTTPException(410, '这张盲盒已过期，换一个试试')
        return Response(result.preview, media_type='image/png',
                        headers={'Cache-Control': 'no-store'})

    @router.post('/draws/{ident}/accept')
    def accept(ident: str):
        result = box.get(ident)
        if result is None:
            raise HTTPException(410, '这张盲盒已过期，换一个试试')

        colors = {entry['id']: entry['hex'] for entry in result.palette}
        art = from_matrix(result.matrix, colors, result.category, result.title, result.size)
        image = render(art, cell=max(8, 640 // result.size))
        filename = uuid.uuid4().hex + '.png'
        image.save(data_directory() / filename)
        source = put('blindbox', 'image', None, {
            'file': filename, 'width': image.width, 'height': image.height,
            'role': 'blindbox', 'title': result.title, 'category': result.category,
        })

        limit = result.limit
        pattern = put('blindbox', 'pattern', source['id'], {
            'source': source['id'],
            'matrix': result.matrix,
            'title': result.title,
            'strategy': {'algorithm': 'flat', 'size': result.size, 'colors': limit,
                         'fit': 'pad', 'subject_scale': 1},
            'metrics': result.stats,
            'palette': {'id': 'mard', 'max_colors': limit},
            'board': {'cols': result.size, 'rows': result.size, 'margin_cells': 0},
            'blindbox': {
                'title': result.title, 'category': result.category,
                'provider': result.provider, 'seed': result.seed,
                'style': result.style, 'style_label': label_of(result.style),
                'complexity': result.complexity,
                'complexity_label': complexity_label(result.complexity),
                'signature': result.signature,
            },
        })
        return {
            'pattern_version_id': pattern['id'],
            'image_id': source['id'],
            'title': result.title,
            'category': result.category,
            'stats': result.stats,
        }

    return router
