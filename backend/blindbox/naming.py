"""图纸标题的取名工具：同一类题材也要有「奶油小猫」「焦糖星星」这种变化。"""
from __future__ import annotations

import random

ADJECTIVES = ['奶油', '薄荷', '焦糖', '樱花', '云朵', '柠檬', '海盐', '蜜桃', '抹茶', '可可',
              '葡萄', '天空', '森林', '古董', '午夜', '蜜糖']

HUE_NAMES = [(20, '红'), (45, '橙'), (70, '黄'), (160, '绿'), (200, '青'), (250, '蓝'),
             (290, '靛'), (330, '紫'), (360, '粉')]


def hue_name(hue: float) -> str:
    for limit, name in HUE_NAMES:
        if hue <= limit:
            return name
    return '彩'


def title(rng: random.Random, noun: str, hue: float | None = None) -> str:
    if hue is not None and rng.random() < 0.6:
        return f'{hue_name(hue)}{noun}'
    return f'{rng.choice(ADJECTIVES)}{noun}'
