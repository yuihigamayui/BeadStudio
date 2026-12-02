from pathlib import Path
import re


def test_chinese_labels():
    root = Path(__file__).parents[1] / 'frontend/src'
    source = '\n'.join(p.read_text(encoding='utf-8') for p in root.glob('*.tsx'))
    for label in ['画笔', '取色', '橡皮擦', '连通填充', '保存为新版本', '材料统计']:
        assert label in source
    # 乱码的可靠标志是替换字符；`??` 是 TypeScript 的空值合并运算符，不能当乱码
    assert '\ufffd' not in source
    assert not re.search(r'\?{3,}', source)
