# 让人人都能打开：免费部署

先说结论：**GitHub Pages 跑不了这个站**。它只托管静态文件（HTML/CSS/JS），没有 Python、
没有 SQLite、没有 Node，而 BeadStudio 是「FastAPI 后端 + 前端」的完整应用。
代码放 GitHub 没问题，但要跑起来得用能执行容器/进程的托管。

下面两条都**免费、不用信用卡、不用域名**，代价是：会休眠、数据不持久、公开可见。

## 方案 A：Hugging Face Spaces（推荐，最省事）

1. 注册/登录 [huggingface.co](https://huggingface.co/join)（免费，邮箱即可）。
2. 右上角 **New → Space**：
   - Name：`beadstudio`
   - License：GPL-3.0
   - SDK：**Docker** → **Blank**
   - 可见性：Public
3. 创建后进入 **Files**，**Add file → Upload files**，把仓库整体传上去。
   或者用 Git（推荐，后续好更新）：

   ```powershell
   git clone https://huggingface.co/spaces/<你的用户名>/beadstudio
   # 把你本地的项目文件复制进去，注意保留 .git
   git add -A && git commit -m "init" && git push
   ```

4. 把仓库里的 `deploy/huggingface/README.md` 内容**覆盖到根目录 `README.md`**。
   文件开头那段 `--- ... ---` 是 Space 的元数据（`sdk: docker`、`app_port: 7860`），
   缺了它 Space 不会按 Docker 方式启动。
5. 等 2–5 分钟构建完成，地址是：

   ```
   https://<你的用户名>-beadstudio.hf.space
   ```

这个地址谁都能打开，不用注册。

**注意**

- 免费 Space 会在没人访问时休眠，冷启动约 30–60 秒。
- 磁盘**不持久**：重启/重建后用户上传的图和新图纸会丢（内置样例和一万条盲盒图库是镜像里的，不丢）。
- 公开后任何人共用同一份数据，想加把门就设 `BEAD_PASSWORD`（Settings → Variables and secrets）。

## 方案 B：Render

1. 注册 [render.com](https://render.com)（免费，需要邮箱；有的地区会要卡验证）。
2. **New → Blueprint**，连上你的 GitHub 仓库，它会读到仓库里的 `render.yaml`。
3. 在环境变量里填 `BEAD_PASSWORD`（可选）。
4. 构建完成后地址是 `https://beadstudio-xxxx.onrender.com`。

免费实例 15 分钟无访问会休眠，下次访问冷启动约 50 秒；同样没有持久磁盘。

## 方案 C：自己的服务器（长期、可控）

```bash
git clone <仓库> && cd BeadStudio
docker build -t beadstudio .
docker run -d -p 127.0.0.1:8000:7860 \
  -e BEAD_PASSWORD=你的口令 \
  -v /srv/beadstudio-data:/data \
  --name beadstudio beadstudio
```

前面挂 Caddy 做 HTTPS：

```
bead.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

只有这条路能真正保住数据（挂卷）和稳定在线。

## 三条路的对比

| | Hugging Face | Render | 自建服务器 |
|---|---|---|---|
| 费用 | 免费 | 免费（有限） | 服务器钱 |
| 要账号 | 要（免费） | 要（免费） | 要 |
| 地址 | `xxx.hf.space` | `xxx.onrender.com` | 自己的域名 |
| 休眠 | 会 | 会 | 不会 |
| 数据持久 | 否 | 否 | 是（挂卷） |
| 适合 | 给朋友看、演示 | 演示 | 真用 |

## 公开之前务必做的三件事

1. **设口令**：`BEAD_PASSWORD=...`，否则任何人都能上传、删改你的图纸。
2. **知道数据是共享的**：现在是单用户应用，没有账号隔离，所有人看到同一份数据。
3. **留意配额**：上传接口没有总量限制，公开环境建议先加大小/数量限制，避免磁盘被塞满。
