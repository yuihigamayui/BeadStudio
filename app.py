"""BeadStudio 桌面入口。

打包版从这里启动：选端口 → 起本地服务 → 打开界面。
用户不需要 Python、Node、npm，双击即可。

开发时也可以直接用：`python app.py`（行为与 start.bat 一致）。
"""
from __future__ import annotations

import argparse
import logging
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = 'BeadStudio'
PREFERRED_PORTS = (8000, 8001, 8002)
LOG = logging.getLogger('beadstudio')

APP_DIR = None  # 由 resource_dir() 填充，供判断资源位置


def is_frozen() -> bool:
    return bool(getattr(sys, 'frozen', False))


def resource_dir() -> Path:
    """只读资源根目录：打包后是 _MEIPASS，开发时是仓库根。"""
    global APP_DIR
    if APP_DIR is None:
        base = getattr(sys, '_MEIPASS', None)
        APP_DIR = Path(base) if base else Path(__file__).resolve().parent
    return APP_DIR


def user_dir() -> Path:
    """可写数据目录（数据库、上传图片、日志）。"""
    if os.name == 'nt':
        root = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
    elif sys.platform == 'darwin':
        root = Path.home() / 'Library' / 'Application Support'
    else:
        root = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
    path = root / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def configure_logging(path: Path) -> None:
    handlers: list[logging.Handler] = [logging.FileHandler(path, encoding='utf-8')]
    for stream in (sys.stderr, sys.stdout):
        if stream is not None:
            handlers.append(logging.StreamHandler(stream))
            break
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)-7s %(name)s: %(message)s',
        handlers=handlers,
        force=True,
    )


def bind_node() -> None:
    """把随包携带的 node.exe 加进 PATH，PinDou 转换依赖它。"""
    node_dir = resource_dir() / 'node'
    binary = node_dir / ('node.exe' if os.name == 'nt' else 'node')
    if binary.exists():
        os.environ['PATH'] = str(node_dir) + os.pathsep + os.environ.get('PATH', '')


def pick_port(preferred: tuple[int, ...]) -> int:
    for port in preferred:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(('127.0.0.1', port))
                return port
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


def running_instance(port: int) -> bool:
    """端口上已经有一个 BeadStudio（比如用户重复双击）时复用它的窗口。"""
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/palette', timeout=2) as response:
            return response.status == 200
    except (OSError, ValueError):
        return False


def wait_until_ready(url: str, timeout: float = 90.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url + '/api/palette', timeout=2) as response:
                if response.status == 200:
                    return True
        except (OSError, ValueError):
            pass
        time.sleep(0.2)
    return False


def lan_addresses() -> list[str]:
    """列出本机的局域网 IPv4，用来拼可分享的地址。"""
    found: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.add(info[4][0])
    except OSError:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(('192.0.2.1', 80))  # 不会真的发包，只为拿到默认出口地址
            found.add(probe.getsockname()[0])
    except OSError:
        pass
    return sorted(address for address in found if not address.startswith('127.'))


def open_ui(url: str) -> bool:
    """优先开原生窗口；没有 pywebview 时退回浏览器。返回是否使用了原生窗口。"""
    try:
        import webview  # type: ignore
    except Exception:
        webbrowser.open(url)
        return False
    webview.create_window(
        APP_NAME, url, width=1360, height=900, min_size=(1024, 700), text_select=True,
    )
    webview.start()
    return True


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog=APP_NAME, description='拼豆图纸工作台')
    parser.add_argument('--port', type=int, default=0, help='固定端口，默认自动选择')
    parser.add_argument('--no-browser', action='store_true', help='只起服务，不打开界面')
    parser.add_argument('--data-dir', type=Path, help='覆盖数据目录')
    parser.add_argument('--no-webview', action='store_true', help='强制使用默认浏览器')
    parser.add_argument('--lan', action='store_true',
                        help='监听局域网（0.0.0.0），同网段的人可以用你的 IP 访问')
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    data_root = args.data_dir.resolve() if args.data_dir else user_dir()
    data_root.mkdir(parents=True, exist_ok=True)
    data = data_root / 'data'
    data.mkdir(parents=True, exist_ok=True)

    configure_logging(data_root / 'app.log')
    LOG.info('%s starting (frozen=%s, resources=%s, data=%s)', APP_NAME, is_frozen(), resource_dir(), data_root)

    bind_node()
    os.environ['BEAD_DATA'] = str(data)

    port = args.port or pick_port(PREFERRED_PORTS)
    if running_instance(port) and not args.no_browser:
        LOG.info('already running on port %s, reusing it', port)
        open_ui(f'http://127.0.0.1:{port}')
        return 0

    from backend.main import app  # 必须在 BEAD_DATA/PATH 就绪后导入
    import uvicorn

    host = '0.0.0.0' if args.lan else '127.0.0.1'
    config = uvicorn.Config(
        app, host=host, port=port, log_config=None, access_log=False, lifespan='on',
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name='uvicorn', daemon=True)
    thread.start()

    url = f'http://127.0.0.1:{port}' if host == '127.0.0.1' else (
        f'http://{lan_addresses()[0]}:{port}' if lan_addresses() else f'http://127.0.0.1:{port}')
    if not wait_until_ready(f'http://127.0.0.1:{port}'):
        LOG.error('server did not become ready at %s', url)
        server.should_exit = True
        thread.join(5)
        return 1
    LOG.info('%s ready at %s (host=%s)', APP_NAME, url, host)
    if args.lan:
        others = [f'http://{address}:{port}' for address in lan_addresses()]
        LOG.info('LAN: %s', ', '.join(others) or '未找到局域网地址')
        if not os.environ.get('BEAD_PASSWORD'):
            LOG.warning('局域网模式下没有设置 BEAD_PASSWORD，同网段任何人都能访问和上传')

    if args.no_browser:
        try:
            while thread.is_alive():
                thread.join(1)
        except KeyboardInterrupt:
            server.should_exit = True
        return 0

    if not args.no_webview and open_ui(url):
        server.should_exit = True
        thread.join(10)
        return 0
    try:
        while thread.is_alive():  # 浏览器模式：服务常驻，直到进程被结束
            thread.join(1)
    except KeyboardInterrupt:
        server.should_exit = True
    return 0


if __name__ == '__main__':
    sys.exit(main())
