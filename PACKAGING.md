# 打包成普通桌面应用

现在启动要装 Python、Node、npm 和一堆 pip 包，对使用者不友好。本目录（以及根目录的 `app.py`、
`BeadStudio.spec`）把它变成「下载安装包 → 双击 → 点图标就用」。

## 产物

| 形态 | 路径 | 说明 |
|---|---|---|
| 安装包 | `release/BeadStudio-<版本>-Setup.exe` | 装到 `%LOCALAPPDATA%\Programs\BeadStudio`，**不需要管理员权限**，带开始菜单和卸载项 |
| 绿色版 | `dist/BeadStudio/BeadStudio.exe` | 整个目录复制即可运行，适合放 U 盘 |

实测体积：不含前端产物和 node 时 `dist/BeadStudio` 为 308 MB，加上 node.exe（93.5 MB）约 **400 MB**；
安装包用 lzma2 压缩后约 120–150 MB。

安装后用户只需要认识一个图标：双击 → 本地服务启动 → 打开窗口（或默认浏览器）→ 出图纸。

## 怎么工作的

```
BeadStudio.exe  (/app.py)
  ├─ 选一个空闲端口（8000/8001/8002，占用了就随机）
  ├─ 把 %LOCALAPPDATA%\BeadStudio\data 设为数据目录（BEAD_DATA）
  ├─ 把随包的 node\node.exe 加进 PATH（PinDou 转换要用）
  ├─ 起 uvicorn（127.0.0.1，只监听本机）
  └─ 等 /api/palette 返回 200 后打开界面
       ├─ 装了 pywebview → 独立窗口（推荐）
       └─ 没装 → 默认浏览器
```

改动的文件只有这些，业务代码一行没动：

| 文件 | 作用 |
|---|---|
| `app.py` | 新的桌面入口：端口、数据目录、日志、node、开窗口 |
| `BeadStudio.spec` | PyInstaller 配置：把前端产物、色卡、提示词、`mapping.dll`、样例、node 都收进包 |
| `packaging/build.ps1` | 一条命令完成「装依赖 → 建前端 → 收 node → 打包 → 生成安装包」 |
| `packaging/BeadStudio.iss` | Inno Setup 安装包脚本（走用户目录，免 UAC） |
| `build.bat` | 双击打包 |
| `.github/workflows/release.yml` | 打 tag 自动出安装包并挂到 Release |

## 为什么原本 `start.bat` 那么重

它把「开发环境」和「运行环境」混在一起了：每个用户都要装 Python、建 venv、装 200 MB 的
numpy/opencv/scipy、装 Node、再用 npm 把前端编译一遍。打包版把这些**在构建机上做一次**，
用户拿到的就只有运行时。

体积换来的确定性（**实测约 400 MB**，和 Electron 应用同一量级）：

| 组件 | 约 |
|---|---|
| Python 运行时 + 标准库 | 25 MB |
| numpy / scipy / scikit-image / opencv-headless | 275 MB |
| node.exe（PinDou 转换） | 94 MB |
| 前端产物 + 色卡 + 样例 | 3 MB |

想再瘦：把 `imageToBeads.js` 的算法用 Python 重写就能去掉 node（省 94 MB），但那是算法改动，
需要和现有输出逐像素比对，不建议和打包一起做。

## 本地构建

```powershell
.\build.bat                      # 全流程
.\build.bat -SkipInstaller       # 只要绿色版，不装 Inno Setup 也能跑
.\build.bat -SkipFrontend        # 前端没改时跳过 npm，省两分钟
```

第一次需要：Python 3.10+、Node.js 18+、[Inno Setup 6](https://jrsoftware.org/isdl.php)
（`choco install innosetup`）。后续增量很快。

构建机实测：干净 venv、首次 Analysis 约 3 分 45 秒；增量（只改前端）约 1 分钟。

## 验证状态

`smoke.py` 直接驱动打包后的 exe，覆盖 9 项，全部通过：

```
PASS frozen server boots        本地服务在冻结后可启动
PASS palette endpoint 221 colors 资源（JSON 色卡）路径正确
PASS upload                      用户数据目录可写
PASS convert pindou              随包 node.exe 能跑 PinDou
PASS convert pindou_refine       同上，含细节优化
PASS convert V3                  随包 mapping.dll 能加载
PASS numbered export             编号图纸 PNG
PASS materials csv               材料清单
PASS static ui mount             _internal/frontend/dist 静态托管
```

跑法：`python smoke.py`（需要 `httpx` 和 `Pillow`，用 `.venv` 里的即可）。

**未在本机验证的**：`npm run build`。这台机器的沙箱挡住了 esbuild 启动子进程（`spawn EPERM`），
所以上面用占位 `index.html` 代替了真实前端产物。真实产物由 `build.ps1` / CI 的 `npm run build` 生成，
是一条纯静态挂载路径，风险很低，但**请以 CI 结果为准**。

## 踩过的坑（已在脚本里规避）

1. **必须用干净 venv 构建**。直接在 conda base 环境里跑 PyInstaller，会把 sphinx、cryptography、
   bcrypt、numba 全卷进包里，Analysis 超过 15 分钟、体积翻倍。`build.ps1` 固定用 `.venv`。
2. **`datas` 里放单个文件时，`dest` 必须是它所在的目录**。写成 `backend/v3/mapping.dll` 会打出
   `mapping.dll\mapping.dll` 目录，`ctypes.CDLL` 加载失败、V3 直接 500。正确写法见 `BeadStudio.spec`。
3. **`console=False` 时 `sys.stdout` / `sys.stderr` 是 `None`**，uvicorn 默认日志会写崩。
   `app.py` 把日志重定向到 `%LOCALAPPDATA%\BeadStudio\app.log`，并在 `uvicorn.Config` 里
   `log_config=None`。
4. **`BEAD_DATA` 必须在 `import backend.main` 之前设置**，否则 `main.py` 在模块级就建了错目录。
5. **不要用 `--onefile`**：每次启动解压到临时目录，慢 2–5 秒，且杀软误报率明显更高。

## 发版

```powershell
git tag v3.1.0
git push origin v3.1.0
```

GitHub Actions 会在 windows-latest 上跑：装依赖 → 建前端 → PyInstaller → Inno Setup →
把 `BeadStudio-3.1.0-Setup.exe` 挂到 Release。也支持手动 `workflow_dispatch` 出测试包。

## 用户数据在哪

| 内容 | 位置 |
|---|---|
| 数据库、上传的图、历史版本、日志 | `%LOCALAPPDATA%\BeadStudio\data` |
| 程序本体 | `%LOCALAPPDATA%\Programs\BeadStudio` |

**卸载不会删数据**（图纸是用户资产）。要彻底清理，手动删 `%LOCALAPPDATA%\BeadStudio`。

老用户从 `start.bat` 迁过来时，把仓库里的 `data\` 整个复制到
`%LOCALAPPDATA%\BeadStudio\data` 即可，数据库文件同名。

## 首次运行会被拦吗

- **SmartScreen**：未签名的 exe 第一次会提示「Windows 已保护你的电脑」。点「更多信息 → 仍要运行」。
  正式分发建议买代码签名证书（OV 约 $200/年），签名后不再提示。
- **杀软误报**：PyInstaller 产物偶尔被误判。用 `dist`（目录式）+ 安装包比 `--onefile` 单文件
  误报率低很多，所以这里特意没用 onefile。
- **WebView2**：Win11 自带；Win10 若缺，`app.py` 会自动退回默认浏览器（`pywebview` 探测失败）。

## 已知限制

1. **只出 Windows 包**。`mapping.dll` 是 Windows 原生库，Linux/macOS 需要另编 `.so/.dylib`
   （见评审里的 P0 项）。
2. **无自动更新**。想加可以用 `winsparkle` 或简单做法：启动时请求 GitHub Releases 最新
   `tag_name`，有新版就提示下载。
3. **端口仍是 HTTP**。只监听 127.0.0.1，但本地其它进程/网页仍可访问，建议配合评审里的
   `Origin`/`Host` 校验一起做。
4. 打包版**不包含测试和 `pytest`**，`.venv` 只用于构建，不随包分发。
