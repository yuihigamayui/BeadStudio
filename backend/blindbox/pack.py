"""图库条目的紧凑编码。

一万条以上再存「二维数组 + 十六进制颜色」会又大又慢：
- 每条 48×48 的二维列表在内存里约 2–3 KB，一万条就是几百 MB；
- JSON 里还会重复写几千次色号。

所以改成：调色板去重 + 每格一个字节 + base64。解压后的索引只留元数据，
真正要用某一条时再解码矩阵。
"""
from __future__ import annotations

import base64


def encode(matrix, colors: dict[str, str]) -> dict:
    codes = sorted(colors)
    order = {code: index + 1 for index, code in enumerate(codes)}
    data = bytes(order.get(cell, 0) if cell else 0 for row in matrix for cell in row)
    return {
        'p': [[code, colors[code]] for code in codes],
        'm': base64.b64encode(data).decode('ascii'),
        'n': len(matrix),
    }


def decode(entry: dict) -> tuple[list, dict[str, str]]:
    """兼容旧格式（直接存 matrix/colors）与新格式（p/m/n）。"""
    if 'matrix' in entry:
        return entry['matrix'], entry.get('colors', {})
    palette = entry['p']
    size = entry['n']
    raw = base64.b64decode(entry['m'])
    matrix = []
    for y in range(size):
        row = []
        base_index = y * size
        for x in range(size):
            value = raw[base_index + x]
            row.append(palette[value - 1][0] if value else None)
        matrix.append(row)
    return matrix, {code: hex_ for code, hex_ in palette}


def make_entry(ident: str, title: str, category: str, size: int, matrix, colors,
               source: str = '', license: str = '') -> dict:
    payload = {
        'id': ident, 'title': title, 'category': category, 'size': size,
        'source': source, 'license': license,
    }
    payload.update(encode(matrix, colors))
    return payload


def is_entry(entry: dict) -> bool:
    return bool(entry.get('matrix') or entry.get('m'))
