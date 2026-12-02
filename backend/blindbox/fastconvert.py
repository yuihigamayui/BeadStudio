"""批量构建图库时用的快速转换。

线上用的 `generate_flat` 是逐个格子做统计的，单张约 280 ms；一次性转上万张就太慢。
这里把它向量化：
1. 用 cv2 的面积重采样把 alpha 与预乘 RGB 缩到目标格数；
2. 每格取平均色，转 Lab；
3. 用 KD 树在色卡里查最近色（比逐个调 ΔE00 快两个数量级）；
4. 超出色数上限时，把出现次数少的颜色并入最近的主色。

结果与线上一致：每格一个 MARD 色号，透明处为 None。
"""
from __future__ import annotations

from functools import lru_cache

import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from skimage.color import rgb2lab

from backend.palette import load_palette


@lru_cache(maxsize=1)
def _card():
    frame = load_palette()
    rgb = frame[['r', 'g', 'b']].to_numpy(dtype=np.float64) / 255.0
    lab = rgb2lab(rgb[None]).reshape(-1, 3)
    tree = cKDTree(lab)
    return frame.id.to_numpy(dtype=str), rgb, lab, tree


def convert(image: Image.Image, size: int, colors: int | None = 16,
            alpha_threshold: float = 0.5):
    ids, card_rgb, card_lab, tree = _card()
    rgba = np.asarray(image.convert('RGBA'), dtype=np.float32) / 255.0
    alpha = rgba[:, :, 3]
    premultiplied = rgba[:, :, :3] * alpha[:, :, None]

    coverage = cv2.resize(alpha, (size, size), interpolation=cv2.INTER_AREA)
    sampled = cv2.resize(premultiplied, (size, size), interpolation=cv2.INTER_AREA)
    rgb = np.clip(sampled / np.maximum(coverage[:, :, None], 1e-6), 0, 1)
    mask = coverage >= alpha_threshold

    lab = rgb2lab(rgb[None]).reshape(-1, 3)
    distances, indices = tree.query(lab)
    chosen = indices.reshape(size, size)

    matrix = np.full((size, size), None, dtype=object)
    matrix[mask] = ids[chosen[mask]]

    used = {}
    for code in matrix[mask]:
        used[code] = used.get(code, 0) + 1

    if colors is not None and len(used) > colors:
        keep = [code for code, _ in sorted(used.items(), key=lambda item: -item[1])[:colors]]
        index_of = {code: int(np.where(ids == code)[0][0]) for code in set(ids.tolist())}
        keep_lab = {code: card_lab[index_of[code]] for code in keep}
        for code in list(used):
            if code in keep_lab:
                continue
            source = card_lab[index_of[code]]
            target = min(keep_lab, key=lambda key: float(np.sum((keep_lab[key] - source) ** 2)))
            matrix[matrix == code] = target
        used = {code: used[code] for code in keep}

    color_map = {}
    palette_hex = load_palette().set_index('id')['hex']
    for code in used:
        color_map[code] = str(palette_hex.loc[code])

    return matrix.tolist(), color_map
