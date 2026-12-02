# 怎么让别人也能用

页面地址里的 `127.0.0.1` 是**本机回环地址**，它的含义就是「我自己这台电脑」。
把它发给别人，别人的浏览器只会去连他自己的电脑，所以必然打不开。这不是配置错，是地址语义。

要分享，有三条路，按「临时 → 长期」排。

## 一、同一个 Wi-Fi（最快，零成本）

```powershell
.\start.bat -Lan
```

或直接：

```powershell
python app.py --lan
```

启动后终端会打印类似：

```
LAN: http://192.168.1.23:8000
```

把那个 `192.168.x.x` 地址发给在同一路由器下的人即可（你的电脑要一直开着、不睡眠）。

注意事项：

- **Windows 第一次会弹防火墙提示**，要允许「专用网络」；否则别人连不上。
- 默认**没有口令**，同网段任何人都能打开、上传、看到你所有的图纸。分享前先设一个：
  ```powershell
  $env:BEAD_PASSWORD = "你的口令"
  .\start.bat -Lan
  ```
  打开页面时会弹浏览器自带的登录框，用户名随便填，密码是上面这个。
- 大家共用同一份数据（同一个 SQLite、同一个 `data/`），不是多用户系统。

## 二、公网链接，不买服务器（推荐给「发个链接给朋友」）

用 Cloudflare Tunnel 的临时隧道，免费、不用域名、不用改路由器：

```powershell
# 只装一次（Windows：winget 或直接下 cloudflared.exe）
winget install --id Cloudflare.cloudflared

# 先在本机起服务
.\start.bat

# 另开一个终端，建隧道
cloudflared tunnel --url http://localhost:8000
```

它会打印一个 `https://xxxx-xxxx.trycloudflare.com` 的地址，发给谁都能打开。
关掉终端隧道就失效。缺点：地址每次重启都变，速度取决于 Cloudflare 节点。

ngrok 同理：`ngrok http 8000`。

**公开到公网前一定先设 `BEAD_PASSWORD`**，否则等于把上传接口和数据目录挂在互联网上。

## 三、长期部署（有自己的服务器/域名）

应用就是「一个 Python 进程 + 静态前端」，最小部署：

```bash
# 服务器上
git clone <你的仓库> && cd BeadStudio
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
sudo apt install nodejs        # PinDou 转换需要 node
npm ci --prefix frontend && npm run build --prefix frontend
BEAD_PASSWORD=你的口令 python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

前面挂一层 Caddy / Nginx 做 HTTPS：

```
bead.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

要改的地方：

| 问题 | 处理 |
|---|---|
| 端口只监听本机 | 反代连 `127.0.0.1:8000` 即可，不对外暴露 8000 |
| 数据在 `data/` | 挂一个持久卷，别放容器临时目录 |
| 没有账号体系 | 只能靠 `BEAD_PASSWORD` 共享口令；要真正多用户得加账号表 |
| 单进程 SQLite | 小规模够用；并发高会锁库，需要换 Postgres |
| 上传无配额 | 公网部署前建议加大小/数量限制，否则磁盘会被塞满 |

## 一句话建议

- 只是给同一个屋子的人看 → `start.bat -Lan` + 口令；
- 发链接给外地朋友 → Cloudflare Tunnel，记得设口令；
- 想长期挂着当产品 → 服务器 + HTTPS 反代，并且先补上账号体系。
