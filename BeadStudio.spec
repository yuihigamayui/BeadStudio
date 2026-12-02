# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 配置：把后端 + 前端产物 + node + 样例打成一个目录式应用。

用法（在仓库根目录）：
    python -m PyInstaller --noconfirm --clean BeadStudio.spec

产物：dist/BeadStudio/BeadStudio.exe
"""
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve()
datas = []
hiddenimports = []

MISSING = []


def add(relative, dest=None):
    """把仓库里的只读资源放进包内，保持相对路径不变。"""
    source = ROOT / relative
    if source.exists():
        datas.append((str(source), dest or relative.replace('\\', '/')))
    else:
        MISSING.append(relative)


# 前端构建产物、色卡、提示词、vendored 转换器、原生内核、样例
add('frontend/dist')
add('backend/palettes')
add('backend/prompts')
add('backend/vendor')
# 单个文件：dest 必须是"所在目录"，否则 PyInstaller 会建出 mapping.dll\mapping.dll
add('backend/v3/mapping.dll', 'backend/v3')
add('examples')

# node 运行时（PinDou 转换用），由 packaging/build.ps1 复制到 node/
add('node')

hiddenimports += collect_submodules('uvicorn')
hiddenimports += [
    'backend.main',
    'backend.design_workflow',
    'backend.design_model',
    'backend.generation',
    'backend.detail_refine',
    'backend.flat_pattern',
    'backend.pindou_pattern',
    'backend.palette',
    'backend.pattern_generator',
    'backend.review_sample',
    'backend.v3',
    'multipart',
    'multipart.multipart',
    'email.mime.text',
    'email.mime.image',
    'email.mime.multipart',
]

# scikit-image / scipy / opencv 都有 PyInstaller 官方 hooks，不用手动 collect_submodules。
# 这里只补充运行时真正用到的顶层导入，避免 hook 漏掉。
hiddenimports += [
    'skimage.color',
    'skimage.measure',
    'skimage.transform',
    'scipy.ndimage',
    'scipy.special',
    'cv2',
    'pandas',
    'PIL.Image',
    'PIL.ImageFont',
    'PIL.ImageDraw',
]

if MISSING:
    print('WARNING: 以下资源缺失，打包产物会不完整：', ', '.join(MISSING))
    print('         前端需先执行 npm ci + npm run build')

a = Analysis(
    ['app.py'],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        'tkinter', 'matplotlib', 'IPython', 'notebook', 'pytest', 'PyQt5', 'PySide6',
        'setuptools', 'pip', 'wheel',
    ],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='BeadStudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='BeadStudio',
    contents_directory='_internal',
)
