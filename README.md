# BeadStudio V3

把图片或文字做成拼豆图纸，生成后可逐格修改、保存和导出。

## 一、启动准备

请先准备以下软件。

- **Python 3.10 或以上版本**，Windows 安装时勾选 **Add Python to PATH**。
- **Node.js 18 或以上版本**，保留默认安装选项，npm 会一并安装。
- Chrome、Edge 等现代浏览器。

## 二、启动步骤

### Windows 64 位

1. 将项目放在本机可写目录，双击 [**start.bat**](start.bat)。
2. 首次启动需要联网安装依赖和构建前端。
3. 浏览器会自动打开，也可以手动访问 **http://127.0.0.1:8000**。
4. 首次打开会进入「审图」，直接看到内置的 [58×58 动漫头像示例](examples/review-sample)。可以立即试编辑和导出。
5. 使用结束后，双击 [**stop.bat**](stop.bat)。

后续直接双击 `start.bat`。如果 8000 端口被占用，可换用 8001。

```powershell
.\start.bat -Port 8001
```

此时访问 **http://127.0.0.1:8001**。启动失败时查看启动窗口提示，服务日志位于 `.runtime/server-error.log`。

### macOS

在项目根目录运行下面的命令，然后打开 `http://127.0.0.1:8000`。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

默认使用 PinDou 细节优化转换，支持 macOS 和 Windows。旧版 PIA 照片转换仅支持 Windows。

「AI 设计」默认用 DeepSeek V4.1 Flash 看图、GPT Image 2.6 Sunburst 生图。按 [API 接入教程](docs/api.md) 配置两把密钥即可。

## 三、流程图简介

```mermaid
flowchart TD
    A[上传图片或输入文字] --> B[AI 分析并绘制底稿]
    B --> C[转换成拼豆图纸]
    H[上传已有底稿] --> C
    C --> D[审图]
    D --> E[保存与导出]
    D --> F[用 AI 修改底稿]
    F --> C
```

- **AI 设计** 可以上传参考图、填写描述，或同时提供两者。选好方板格数（10–100）和 MARD 色数上限，点击「生成图纸」。
- **底稿直转** 可以直接转换已有图案，透明底 PNG 的透明处会留空。生成后自动进入「审图」。
- **审图** 可以对照上传原图和 AI 底稿。点击「编辑」才显示画笔、橡皮擦等工具。图纸可以保存为新版本，导出编号图纸、像素 PNG 和材料清单。
- **用 AI 修改** 在左侧切到「AI 底稿」后可继续提出修改。系统按原规格重转，用户对比前后再决定保存哪一版。

## 四、拼豆盲盒

不知道想拼什么的时候，点顶部「盲盒」，选几个大类（也可以什么都不选），按「开盲盒」。
不满意就按「换一个」或空格键，直到抽到喜欢的；按「就它了」直接进入审图，可以继续编辑、
保存和导出材料清单。

- 图纸来自两处：**参数化生成**（八个分类，每次随机配色和造型，几十毫秒出图）和
  **精选图库**（用 `scripts/blindbox_import.py` 导入自己的图片）。
- 「换一个」会把抽过的签名带回服务端做排除，连续刷新不会重复拿到同一张。
- 抽到的图纸保存成普通图纸版本，和手动生成的完全一样：可编辑、可导出、可保存为新版本。

详见 [盲盒说明](docs/blindbox.md)。

开发接口可打开 `http://127.0.0.1:8000/docs` 查看。想把页面分享给同一局域网的人，用 `start.bat -Lan`；想发公网链接见 [分享与部署](docs/share.md)，想免费部署成别人能打开的网站见 [免费部署](docs/deploy.md)。[旧版 PIA 算法说明](ALGORITHM.md)仍可查阅。
