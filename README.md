<p align="center">
  <img src="frontend/public/favicon.svg" alt="" width="64" height="64">
</p>
<h1 align="center">BeadStudio</h1>
<p align="center">从图片或文字生成可编辑的 MARD 拼豆图纸。</p>
<p align="center">
  <a href="#快速启动">快速启动</a> ·
  <a href="#制作与编辑">制作与编辑</a> ·
  <a href="#api-接入">API 接入</a> ·
  <a href="LICENSE">GPL-3.0</a>
</p>

| 上传原图 | AI 底稿 | 拼豆图纸 |
| :---: | :---: | :---: |
| <img src="examples/anime_avatar.png" width="232" alt="动漫头像原图"> | <img src="examples/review-sample/artwork.png" width="232" alt="去掉背景的动漫头像底稿"> | <img src="docs/review-sample-preview.png" width="232" alt="用 MARD 色号转换的动漫头像拼豆图纸"> |

<p align="center"><sub>内置动漫头像示例 · 58 × 58 格 · 21 色 · 1,871 颗</sub></p>

## 快速启动

需要 **Python 3.10+** 和 **Node.js 18+（含 npm）**。首次安装依赖需要联网。打开 [本机工作台](http://127.0.0.1:8000/) 后，可在「审图」直接编辑和导出上面的示例。

### Windows 64 位

安装 Python 时勾选 **Add Python to PATH**，然后双击 [start.bat](start.bat)。脚本会自动安装依赖、构建前端并打开浏览器。用完双击 [stop.bat](stop.bat)。

若 8000 端口被占用，在 PowerShell 运行 `.\start.bat -Port 8001`。启动失败时可查看 `.runtime/server-error.log`。

### macOS

在仓库根目录运行。用 `Ctrl+C` 停止服务。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## 制作与编辑

### 新建图纸

| 方式 | 适合什么时候用 |
| --- | --- |
| **AI 设计** | 有参考图或文字描述时，先选方板边长和色数上限。AI 绘制底稿，程序转换为拼豆图纸。 |
| **底稿直转** | 已经有满意的图案，上传即可转换。透明 PNG 的透明区域在图纸上留空。 |
| **盲盒** | 没想好拼什么，按题材、风格和复杂度抽一张图纸。 [盲盒说明](docs/blindbox.md) |

默认用 PinDou 细节优化转换，支持 10–100 格的方板。底稿直转、盲盒和手动编辑无需 AI 密钥。旧版 PIA 转换仅支持 Windows。 [PIA 算法说明](ALGORITHM.md)

### 审图、调整与导出

- **调整规格。** 在「编辑 → 调整图纸」改边长、色数或图案大小，在同一画布上实时看效果，也可切回「已保存图纸」对照。裁剪、亮度和对比度在「更多调整」里。
- **改豆格。** 在「编辑 → 改豆格」使用画笔、橡皮擦、填充或批量换色。调整后的图纸可以保存为新版本。
- **继续改底稿。** 选择「AI 底稿」后点「用 AI 修改」，按原规格重转并对比前后。底稿检查给出建议时，可「按建议重画一次」，查看原版与重画版。
- **导出。** 审图时可查看制作难度、每色用量和材料费估算，下载编号图纸 PNG、像素 PNG 或材料清单 CSV。

## API 接入

| 用途 | 默认模型 | 环境变量 |
| --- | --- | --- |
| 看图、规划和底稿检查 | DeepSeek Flash（`deepseek-flash`） | `DEEPSEEK_API_KEY` |
| 生成和编辑底稿 | GPT Image 2.6 Sunburst（`gpt-image-2.6-sunburst`，经 9527CODE） | `BEAD_9527_API_KEY` |

在启动服务的终端设置密钥，然后启动或重启服务。图纸和底稿保存在本机。使用 AI 时，相关图片与文字会发送给配置的模型服务。

[API 配置与 Python 调用示例](docs/api.md) · [本机接口文档](http://127.0.0.1:8000/docs)

## 仓库导航

| 目录 | 内容 |
| --- | --- |
| [frontend/](frontend) | 新建、盲盒、审图和导出界面 |
| [backend/](backend) | FastAPI 服务、图纸转换与 AI 工作流 |
| [backend/prompts/](backend/prompts) | 分析、生成、修改和检查底稿的提示词 |
| [examples/](examples) | 测试图片和内置示例 |

[局域网分享](docs/share.md) · [部署指南](docs/deploy.md) · [开源许可](LICENSE)
