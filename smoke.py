"""打包产物冒烟测试：起 exe → 调 API → 验证 node / V3 内核 / 导出 / 静态托管。"""
import io
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import httpx
from PIL import Image

ROOT = Path(__file__).resolve().parent
EXE = ROOT / 'dist' / 'BeadStudio' / 'BeadStudio.exe'
PORT = 8792
BASE = f'http://127.0.0.1:{PORT}'
DATA = ROOT / '.smoke'
results = []


def record(name, ok, detail=''):
    results.append((name, ok, detail))
    print(('PASS' if ok else 'FAIL'), name, detail)


def wait_ready(timeout=120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(BASE + '/api/palette', timeout=2) as r:
                if r.status == 200:
                    return True
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.3)
    return False


def main():
    if not EXE.exists():
        print('missing exe:', EXE)
        return 1
    shutil.rmtree(DATA, ignore_errors=True)
    # 静态前端：真实构建会由 npm run build 产出；这里用占位页验证冻结后的路径解析，
    # 必须在进程启动前就位（应用在 import 时判断 frontend/dist 是否存在）。
    dist = EXE.parent / '_internal' / 'frontend' / 'dist'
    dist.mkdir(parents=True, exist_ok=True)
    index = dist / 'index.html'
    if not index.exists():  # 真实构建会覆盖它；这里只是让挂载点存在
        index.write_text('<!doctype html><html><title>ui</title></html>', encoding='utf-8')
    process = subprocess.Popen(
        [str(EXE), '--no-browser', '--port', str(PORT), '--data-dir', str(DATA)],
        cwd=str(EXE.parent), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        ok = wait_ready()
        record('frozen server boots', ok, BASE)
        if not ok:
            return 1

        with httpx.Client(base_url=BASE, timeout=60) as client:
            palette = client.get('/api/palette').json()
            record('palette endpoint', len(palette) == 221, f'{len(palette)} colors')

            buffer = io.BytesIO()
            image = Image.new('RGBA', (96, 96), (0, 0, 0, 0))
            for x in range(20, 76):
                for y in range(20, 76):
                    image.putpixel((x, y), (230, 60, 60, 255))
            image.save(buffer, 'PNG')
            project = client.post('/api/projects', files={'file': ('t.png', buffer.getvalue(), 'image/png')})
            record('upload', project.status_code == 200, str(project.status_code))
            ident = project.json()['id']

            for algorithm, limit in (('pindou', 8), ('pindou_refine', 8), ('V3', 6)):
                response = client.post(
                    f'/api/images/{ident}/convert',
                    json={'algorithm': algorithm, 'size': 29, 'colors': limit},
                )
                if response.status_code != 200:
                    record(f'convert {algorithm}', False, f'{response.status_code} {response.text[:160]!r}')
                    continue
                body = response.json()
                ok = len(body.get('matrix', [])) == 29
                detail = body['metrics'].get('beads') if ok else 'bad matrix'
                record(f'convert {algorithm} (bundled node / dll)', ok, detail)
                if ok and algorithm == 'pindou_refine':
                    pattern = body['id']

            exported = client.get(f'/api/patterns/{pattern}/export/numbered')
            record('numbered export', exported.status_code == 200, f'{len(exported.content)} bytes')
            materials = client.get(f'/api/patterns/{pattern}/export/materials')
            record('materials csv', materials.status_code == 200 and b'id,count' in materials.content)

        # 静态前端：验证冻结后 frontend/dist 路径解析
        with urllib.request.urlopen(BASE + '/', timeout=5) as r:
            body = r.read()
        record('static ui mount', r.status == 200 and b'<title>' in body, f'{len(body)} bytes')
    finally:
        process.terminate()
        try:
            process.wait(15)
        except subprocess.TimeoutExpired:
            process.kill()

    failed = [name for name, ok, _ in results if not ok]
    print('\n', len(results) - len(failed), 'passed,', len(failed), 'failed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
