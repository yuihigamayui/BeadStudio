import io
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

import backend.main as main
from backend.blindbox.art import CATEGORIES
from backend.blindbox.generators import GENERATORS


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DATA', tmp_path)
    return TestClient(main.app)


def draw(client, **body):
    payload = {'categories': [], 'size': 29, 'colors': 8, **body}
    response = client.post('/api/v1/blindbox/draws', json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_catalog_lists_every_category(client):
    body = client.get('/api/v1/blindbox/catalog').json()
    assert [entry['key'] for entry in body['categories']] == list(CATEGORIES)
    assert body['sizes'] == [29, 48, 58, 100]
    assert body['builtin_entries'] > 0        # 随包的 CC0 图库
    assert body['user_entries'] == 0


def test_every_generator_produces_a_valid_board():
    for key, generator in GENERATORS.items():
        for size in (10, 29, 100):
            art = generator(__import__('random').Random(7), size)
            matrix = art.matrix()
            assert len(matrix) == size and all(len(row) == size for row in matrix), key
            beads = sum(1 for row in matrix for cell in row if cell)
            assert beads > 0, key
            assert len(art.colors()) <= 13, key


def test_draw_returns_preview_and_respects_color_limit(client):
    body = draw(client, size=29, colors=6)
    assert body['size'] == 29
    assert body['stats']['colors'] <= 6
    assert body['category'] in CATEGORIES
    preview = client.get(body['preview_url'])
    assert preview.status_code == 200
    with Image.open(io.BytesIO(preview.content)) as image:
        image.verify()


def test_same_seed_is_reproducible(client):
    first = draw(client, seed=1234)
    second = draw(client, seed=1234)
    assert first['seed'] == second['seed'] == 1234
    assert first['title'] == second['title']
    assert first['stats'] == second['stats']


def test_excluding_a_signature_yields_a_different_draw(client):
    first = draw(client)
    second = draw(client, exclude=[first['signature']])
    assert second['signature'] != first['signature']


def test_category_filter_is_respected(client):
    for _ in range(3):
        body = draw(client, categories=['plant'])
        assert body['category'] == 'plant'


def test_unknown_category_is_rejected(client):
    response = client.post('/api/v1/blindbox/draws', json={'categories': ['pokemon'], 'size': 29})
    assert response.status_code == 422


def test_accept_creates_editable_and_exportable_version(client):
    body = draw(client, size=29, colors=8)
    accepted = client.post(body['accept_url'])
    assert accepted.status_code == 200, accepted.text
    pattern_id = accepted.json()['pattern_version_id']

    version = client.get('/api/versions/' + pattern_id).json()
    assert version['kind'] == 'pattern'
    assert len(version['matrix']) == 29
    assert version['blindbox']['title'] == body['title']
    assert version['metrics']['colors'] <= 8

    source = client.get('/api/versions/' + version['source']).json()
    assert source['role'] == 'blindbox'
    assert client.get('/api/images/' + source['id']).status_code == 200

    for kind in ('png', 'numbered', 'materials'):
        assert client.get(f'/api/patterns/{pattern_id}/export/{kind}').status_code == 200

    edited = [row[:] for row in version['matrix']]
    edited[0][0] = next(code for row in version['matrix'] for code in row if code)
    saved = client.post(f'/api/patterns/{pattern_id}/save', json={'matrix': edited})
    assert saved.status_code == 200
    assert saved.json()['parent'] == pattern_id


def test_expired_draw_is_gone(client):
    assert client.post('/api/v1/blindbox/draws/nope/accept').status_code == 410
    assert client.get('/api/v1/blindbox/draws/nope/preview.png').status_code == 410


def test_draw_is_fast_enough_for_rerolling(client):
    draw(client)  # 预热：色卡与字体缓存
    start = time.perf_counter()
    for _ in range(5):
        draw(client, size=48)
    per_draw = (time.perf_counter() - start) / 5
    assert per_draw < 0.6, f'{per_draw:.3f}s per draw'


def test_matrix_is_rectangular_and_uses_known_colors(client):
    from backend.palette import load_palette

    body = draw(client, size=48)
    accepted = client.post(body['accept_url']).json()
    matrix = np.asarray(client.get('/api/versions/' + accepted['pattern_version_id']).json()['matrix'],
                        dtype=object)
    assert matrix.shape == (48, 48)
    known = set(load_palette().id)
    assert {cell for cell in matrix.flat if cell} <= known


def test_gallery_entry_is_drawn_when_present(tmp_path, monkeypatch):
    import json

    from backend.palette import load_palette

    monkeypatch.setattr(main, 'DATA', tmp_path)
    palette = load_palette()
    code, hex_ = str(palette.id.iloc[0]), str(palette.hex.iloc[0])
    matrix = [[code if (x + y) % 2 == 0 else None for x in range(29)] for y in range(29)]
    root = tmp_path / 'blindbox-gallery'
    root.mkdir()
    (root / 'index.json').write_text(json.dumps({'version': 1, 'entries': [{
        'id': 'user-1', 'title': '图库样张', 'category': 'festival', 'size': 29,
        'matrix': matrix, 'colors': {code: hex_},
    }]}, ensure_ascii=False), encoding='utf-8')

    client = TestClient(main.app)
    assert client.get('/api/v1/blindbox/catalog').json()['user_entries'] == 1
    # 节日分类没有内置素材，因此只会命中刚写入的用户条目
    # 复杂度 1 才会走「单张图库图」，2/3 会组场景
    body = client.post('/api/v1/blindbox/draws',
                       json={'provider': 'gallery', 'categories': ['festival'],
                             'size': 29, 'complexity': 1}).json()
    assert body['provider'] == 'gallery'
    assert body['title'] == '图库样张'
    assert body['stats']['colors'] == 1


def test_catalog_exposes_styles_and_complexities(client):
    body = client.get('/api/v1/blindbox/catalog').json()
    assert len(body['categories']) == 14
    assert {item['key'] for item in body['styles']} == {
        'classic', 'minimal', 'retro', 'neon', 'oriental', 'pastel'}
    assert [item['value'] for item in body['complexities']] == [1, 2, 3]


def test_style_changes_the_background(client):
    # 用复杂度 1（单主体、无场景）比较底色；复杂度 3 会铺满场景
    plain = draw(client, categories=['animal'], complexity=1, style='classic')
    styled = draw(client, categories=['animal'], complexity=1, style='neon')
    assert plain['style'] == 'classic' and plain['style_label'] == '经典描边'
    assert styled['style_label'] == '霓虹夜色'
    assert styled['stats']['fill'] > 0.95      # 霓虹是满版底色
    assert plain['stats']['fill'] < 0.95       # 经典保留透明孔


def test_complexity_caps_the_color_count(client):
    simple = draw(client, style='classic', complexity=1, colors=24)
    rich = draw(client, style='classic', complexity=3, colors=24)
    assert simple['stats']['colors'] <= 6
    assert rich['stats']['colors'] <= 16
    assert simple['complexity_label'] == '简单'


def test_retro_style_quantizes_to_few_colors(client):
    body = draw(client, style='retro', complexity=3, colors=24)
    assert body['stats']['colors'] <= 9   # 量化到 9 个锚点色


def test_complexity_changes_composition(client):
    single = draw(client, categories=['animal'], complexity=1)
    scene = draw(client, categories=['animal'], complexity=3)
    assert single['stats']['fill'] < 0.9           # 单个主体，留白
    assert scene['stats']['fill'] > 0.95           # 场景铺满（天空+地面）
    assert scene['stats']['beads'] > single['stats']['beads']


def test_styles_change_form_not_only_palette(client):
    classic = draw(client, categories=['animal'], complexity=3, style='classic', colors=24)
    chunky = draw(client, categories=['animal'], complexity=3, style='retro', colors=24)
    minimal = draw(client, categories=['animal'], complexity=3, style='minimal', colors=24)
    # 复古：量化到最多 9 个锚点色
    assert chunky['stats']['colors'] <= 9
    # 复古的块化 + 量化是硬保证；极简不放场景，用色不会多于场景
    assert minimal['stats']['colors'] <= classic['stats']['colors']


def test_random_category_is_uniform(client):
    """不选分类时，每个题材的出现概率应当接近 1/14，而不是被图库数量带偏。"""
    from collections import Counter

    total = 140
    seen = Counter()
    for seed in range(total):
        body = client.post('/api/v1/blindbox/draws',
                           json={'size': 29, 'colors': 8, 'complexity': 2,
                                 'seed': seed, 'exclude': []}).json()
        seen[body['category']] += 1
    expected = total / len(CATEGORIES)
    assert set(seen) == set(CATEGORIES)      # 每个题材都抽得到
    assert max(seen.values()) < expected * 2.2, seen
    assert min(seen.values()) > 0, seen
