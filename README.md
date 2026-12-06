# BeadStudio V3

把照片、插画或文字做成可以照着拼的图纸。BeadStudio 用 MARD 色号标记每颗豆子，统计用量。生成后可以调整图纸、逐格编辑，再导出带色号的 PNG 或材料清单。

第一次打开会进入「审图」，可以直接用 [58×58 动漫头像示例](examples/review-sample) 试编辑和导出。示例、底稿直转和盲盒都无需配置 AI 接口。

## 快速启动

准备 **Python 3.10+**、**Node.js 18+（含 npm）** 和 Chrome、Edge 等现代浏览器。首次安装依赖需要联网。启动后访问 [本机工作台](http://127.0.0.1:8000/)。

### Windows 64 位

安装 Python 时勾选 **Add Python to PATH**。解压或克隆仓库到本机可写目录，双击 [start.bat](start.bat)。脚本会安装依赖、构建前端并打开浏览器。用完双击 [stop.bat](stop.bat)。

8000 端口被占用时，在 PowerShell 运行 `.\start.bat -Port 8001`，然后访问 [8001 端口](http://127.0.0.1:8001/)。启动失败可查看 `.runtime/server-error.log`。

### macOS

在仓库根目录运行以下命令。服务启动后，用 `Ctrl+C` 停止。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

默认的 PinDou 细节优化转换支持 Windows 和 macOS。旧版 PIA 照片转换仅支持 Windows。[PIA 算法说明](ALGORITHM.md)

## 做一张图纸

| 入口 | 怎么用 |
| --- | --- |
| **AI 设计** | 上传参考图片、输入想拼的内容，或者两者都填。选好方板边长（10–100 格）和色数上限后生成。AI 会分析输入并画一张底稿，程序再把它转换成拼豆图纸。 |
| **底稿直转** | 已经有满意的图片时，上传后直接转换。透明 PNG 的透明区域会在图纸上留空。 |
| **盲盒** | 想找灵感时，按题材、风格和复杂度抽图。喜欢就点「就它了，去编辑」。 |

盲盒从内置图库或程序生成的图案中出图。[盲盒说明](docs/blindbox.md)

## 审图、修改和导出

1. **对照原图。** 左边可查看上传原图或 AI 底稿，中间查看拼豆图纸。
2. **调整整张图纸。** 点「编辑 → 调整图纸」，改边长、色数或图案大小，结果会在画布上实时更新。可以切到「已保存图纸」对比原版，也可以在「更多调整」里裁剪底稿、调亮度和对比度。满意后点「保存调整后的图纸」。
3. **手动改豆格。** 点「编辑 → 改豆格」，可以画笔上色、擦除、填充或批量换色。查看制作难度和材料用量后，可导出编号图纸 PNG、纯像素 PNG 或材料清单 CSV。

想改画面的内容时，在左侧选「AI 底稿」，点「用 AI 修改」。程序会用改好的底稿按原规格重新转换，你可以对比前后图纸再保存。如果「底稿检查」给出建议，也可以点「按建议重画一次」。系统会再检查一遍，原版和重画版都保留。

## 配置 AI 与调用 API

默认用 **DeepSeek Flash**（`deepseek-flash`）看图和检查底稿，用 **GPT Image 2.6 Sunburst**（`gpt-image-2.6-sunburst`）通过 9527CODE 生图和改图。

在启动服务的终端设置 `DEEPSEEK_API_KEY` 和 `BEAD_9527_API_KEY`，然后从同一个终端启动或重启服务。Windows 和 macOS 的配置命令、上游接口链接及 Python 调用示例都在 [API 接入教程](docs/api.md)。服务启动后可直接打开 [交互式接口文档](http://127.0.0.1:8000/docs)。

图纸和底稿保存在本机数据目录。调用 AI 时，相关图片和文字会发给配置的模型服务。密钥通过服务端环境变量读取。

## 项目目录

| 目录 | 内容 |
| --- | --- |
| [frontend/](frontend) | 新建、盲盒和审图前端 |
| [backend/](backend) | API、AI 工作流、拼豆转换和导出 |
| [backend/prompts/](backend/prompts) | 看图、画底稿、改图和底稿检查的提示词 |
| [examples/](examples) | 示例图片和内置审图案例 |

需要把工作台分享给其他人时，参见 [局域网分享](docs/share.md) 或 [部署指南](docs/deploy.md)。
