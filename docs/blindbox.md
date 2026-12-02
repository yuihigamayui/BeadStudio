# 拼豆盲盒

用户常常「想拼但不知道拼什么」。盲盒把入口从「描述你要什么」改成「抽，抽到满意为止」。

![八个分类的样张](blindbox-samples.png)

（上图由 `scripts/blindbox_preview.py 29 3` 生成，29×29，每类三个随机种子。）

```
选分类（可不选） → 开盲盒 → 看预览 → 换一个 / 就它了 → 进审图编辑导出
```

## 交互约定

| 动作 | 行为 |
|---|---|
| 不选分类 | **14 个题材等概率**抽一个，再在该题材内抽图；图库多寡不影响题材出现概率 |
| 选几个分类 | 只在这些分类里抽，彼此等概率 |
| 换一个 | 带上已抽过的签名，服务端保证不重复 |
| 就它了 | 落成一张普通图纸版本，附带预览图，进入审图 |
| 空格 | 焦点不在输入框/按钮上时，等同「换一个」 |

抽到的东西**不是临时预览**：`accept` 会写入 `versions` 表，带
`strategy` / `palette` / `board` / `blindbox` 元数据，因此保存、编辑、导出、
材料清单、AI 修改（如果底稿允许）全部沿用原有链路。

## 画质：三件事让它不像「色块」

早期的版本被吐槽「太简单」。现在每一张图都经过同一套后处理：

| 手段 | 作用 |
|---|---|
| **同色相深色描边** | 不再用死黑，而是从色卡里挑同色相的深色（例如粉猫配深酒红边），观感立刻从「涂色本」变成「像素画」 |
| **内光影 `bevel`** | 朝右下开口的格子压暗、朝左上开口的提亮，等于给形体打一盏侧光，纯色块就有了体积 |
| **圆形底卡 + 点环**（45% 概率） | 让主体像一张贴纸，而不是浮在空白里；点环用强调色，顺便把画面填满 |

细节也补了一批：盆栽的盆沿与土面、人物领口与发丝高光、节日图案的对比斑点、动物周围的闪光点。

诚实说，**参数化生成的天花板就是「扁平图标」**。要接近社区那种有内部阴影、多色渐变的图纸，必须引入真正的像素素材（见下一节），程序化画法是补不出来的。

## 两块图源

### 1. 参数化生成（默认，`provider=procedural`）

按豆格直接作图，不经过高分辨率重采样，所以每颗豆子都是干净单色：

| 分类 | 生成方式 |
|---|---|
| 动物 | 头型 + 耳型（圆/尖/长）+ 眼型 + 腮红 + 斑纹/眼罩 组合 |
| 食物 | 冰淇淋 / 纸杯蛋糕 / 草莓 / 甜甜圈 |
| 植物 | 小花 / 蘑菇 / 仙人掌 |
| 节日 | 爱心 / 星星 / 礼物盒 / 南瓜灯 |
| 建筑 | 小屋 / 城堡 / 鸟居 / 灯塔 |
| 交通 | 小汽车 / 火箭 / 帆船 |
| 游戏道具 | 长剑 / 盾牌 / 药水 |
| 天文 | 行星（带环）/ 月夜 / 彗星 |
| 海洋 | 小鱼 / 水母 / 贝壳 |
| 昆虫 | 蝴蝶 / 蜜蜂 / 瓢虫 |
| 几何 | 曼陀罗 / 斜纹 / 圆点 / 棋盘格 |
| 风景 | 落日或星空 + 山脊 + 水面 |
| 人物 | 发型 + 脸 + 肩膀的小人像 |
| 文字 | 字体渲染的单字/单词（福、猫、星、LOVE…） |

每个题材内部还有 2–4 种造型变体，配合配色和风格，连抽十几次也不会撞。

### 风格（`style`）：换形态，不只是换颜色

同一张图，风格会改「怎么画」——是否保留场景、有没有描边、像素颗粒大小、有没有边框和光晕：

![六种风格对比（同一题材、同一 seed）](blindbox-styles.png)

| key | 名字 | 形态变化（不只是配色） |
|---|---|---|
| `classic` | 经典描边 | 保留场景 + 同色相深色描边 |
| `minimal` | 极简奶油 | **去掉场景和描边**，只留单主体 + 米白底 |
| `retro` | 复古八位 | **2×2 块化成大像素** + 量化到 9 个锚点色 + 深底 |
| `neon` | 霓虹夜色 | **主体外圈加发光环** + 近黑底 |
| `oriental` | 东方国风 | **整图加一圈朱红边框** + 暖米底 |
| `pastel` | 水彩柔光 | 高明亮低饱和 + 浅底 + 底纹点阵 |

### 复杂度（`complexity`）：决定元素数量，不只是限色

![复杂度 1 / 2 / 3 的构图差异](blindbox-complexity.png)

| 值 | 名字 | 主体数量 | 画面 | 色数上限 |
|---|---|---|---|---|
| 1 | 简单 | 1 个 | 单主体，无场景 | 6 |
| 2 | 标准 | 2 个 | 天空/地面 + 2 个主体 | 10 |
| 3 | 复杂 | 3 个 | 天空/地面 + 3 个主体 + 云/花/点缀 | 16 |

复杂度是真的在改构图：主体数量、背景、点缀都会变，而不是只把色数调高。场景里的主体优先取内置图库素材，
没有素材才用生成器画。

目前有四种场景原型，覆盖 8 个题材：

![不同题材的场景构图](blindbox-scenes.png)

| 原型 | 题材 | 画面 |
|---|---|---|
| 地面 | 动物 / 植物 / 人物 / 昆虫 | 天空 + 云 + 太阳 + 草地 + 2–3 个主体 |
| 海底 | 海洋 | 三层海水 + 气泡 + 海底 |
| 桌面 | 食物 | 桌面 + 2–3 个餐点 |
| 舞台 | 节日 / 游戏道具 / 建筑 / 交通 | 暗背景 + 光束 + 地板 |

人物生成器这轮也重写了：**姿势**（站立 / 挥手 / 比心）、**表情**（微笑 / 开心 / 眨眼 / 平静）、
**配饰**（帽子 / 围巾 / 耳机 / 蝴蝶结）都会随机，不再是一个头加一块身体。

三个轴互相独立：题材决定「画什么」，风格决定「什么味道 + 什么形态」，复杂度决定「几个元素、多满」。
14 × 6 × 3 = 252 种组合。

三条设计约束：

1. **颜色只从 MARD 色卡里挑**，所以不需要事后做色卡映射，色数天然可控；
2. **有语义的题材锁定色相**（草莓必须红、仙人掌必须绿、南瓜必须橙），否则随机色相会产出紫色南瓜；
3. **同一 seed 必然复现同一张图**，方便分享、复现问题、做回归对比。

实测单张耗时：29×29 约 30–60 ms，100×100 约 70 ms —— 这就是「不满意就换」敢做成无成本交互的前提。

### 2. 精选图库（`provider=gallery`）

图库分两层：**随仓库分发的内置素材** + **你自己导入的**。

#### 内置：Kenney CC0 素材

![内置图库抽出来的图纸](blindbox-gallery.png)

`backend/blindbox/gallery/builtin.json.gz` 里是 101 条从 [Kenney](https://kenney.nl/assets)
素材转出来的图纸（29×29 与 48×48 各一份，压缩后 28 KB），全部 **CC0 1.0**，可商用、无需署名。
来源与重建方式记在同目录的 `NOTICE.md`。

覆盖范围（共 **10,489 条**，压缩后 3.9 MB）：

| 题材 | 来源 | 条数 |
|---|---|---|
| 人物 | Character Pack 三层合成（7,864 张脸/尺寸组合）+ Unicode 人物 emoji | 8,016 |
| 游戏道具 | Twemoji（Unicode Objects 分类） | 750 |
| 动物 | Kenney + Twemoji | 390 |
| 交通 | Twemoji | 433 |
| 食物 | Twemoji + Kenney | 371 |
| 文字 | 参数化生成（图库无样本时回落） | 0 |
| 节日 | Twemoji | 174 |
| 植物 | Kenney + Twemoji | 144 |
| 海洋 | Kenney Fish + Twemoji | 64 |
| 建筑 | Twemoji | 120 |
| 天文 / 昆虫 | Twemoji | 27 |

人物占比最高，因为角色包是「皮肤 × 表情 × 发型」组合出来的，同一套参数就能产出几千张不同的脸；
其余题材靠 Kenney 素材包和 Unicode 官方分类表挑选的 Twemoji 铺开。

```powershell
python scripts/build_character_gallery.py --zip .\kenney.zip --count 48
```

`auto` 模式下这些题材会优先抽内置图库，其余题材继续用参数化生成。

重新生成（想换素材包时）：

```powershell
# 下载 Kenney 整包：https://github.com/shorepine/kenney 或官网逐个下载
python scripts/build_builtin_gallery.py --sprites .\kenney\2d
```

构建时会自动丢掉「太糊 / 太空 / 占满整版 / 几乎无彩色」的转换结果，所以不是每张素材都会进库。

#### 自己的图库

图库放在 `data/blindbox-gallery/`，用脚本导入：

```powershell
# 本地图片或整个目录
python scripts/blindbox_import.py .\pics\*.png --category animal --size 29
python scripts/blindbox_import.py .\pics --category food --size 48 --source "自绘素材"

# 素材包 zip（Kenney / OpenGameArt 下载下来就是 zip），整包导入
python scripts/blindbox_import.py .\kenney_animal.zip --category animal --size 48 --source "Kenney CC0"

# 精灵图集：先切成 8x8 网格再逐格导入
python scripts/blindbox_import.py .\atlas.png --category food --size 48 --grid 8x8

# 从 URL 列表导入（每行一个，# 开头是注释）
python scripts/blindbox_import.py --urls urls.txt --category plant --size 48

# 先预演，不写盘
python scripts/blindbox_import.py .\pics --category animal --dry-run
```

导入时用**线上同一套算法**（`pindou_refine`，失败回退 `flat`）转成矩阵，原图会复制进
`data/blindbox-gallery/images/` 便于追溯。图库有内容后，`/catalog` 的
`providers` 会多出 `gallery`，盲盒在 `auto` 模式下会优先抽图库。

全透明格会被跳过，重复图案会按矩阵签名去重，所以整包灌进去也不会出现一堆一模一样的卡。

## 素材从哪来（授权）

| 来源 | 授权 | 怎么用 |
|---|---|---|
| [Kenney](https://kenney.nl/assets) | **CC0**（可商用、无需署名） | 网页点 Download 拿 zip → 上面那条 `--category …` 命令。已确认其素材页标注 CC0 |
| [OpenGameArt](https://opengameart.org/) | 混合，筛 CC0 | 直接下载文件后同样走导入脚本 |
| [itch.io](https://itch.io/game-assets/free) | 逐包看 | 选 CC0 / CC-BY 的包，CC-BY 记得在 `--source` 里写署名 |
| 精灵图集（各种 atlas） | 看原数据集 | 用 `--grid NxM` 切片 |

**为什么没有内置第三方图片**：仓库里现在图库是空的。素材要么需要你在浏览器里点同意/过下载页，
要么授权各不相同；把它打进仓库等于替使用者承担授权责任。

**为什么不去抓小红书 / 拼豆世界**：这两处是用户原创图纸，站点需要登录、有反爬，条款也一般禁止抓取。
「不商用」不等于「可以再分发」——公网分发别人的图仍然侵犯著作权。合规的做法是：

1. 你自己看到喜欢的图纸，保存图片后 `python scripts/blindbox_import.py 图.png --category …`
   （只进你的本地图库，不分发）；
2. 或者联系作者要授权，把授权写进 `--source`；
3. 或者只用 CC0 素材包。

> ⚠️ 图库会被分发给使用者。请只导入你拥有使用权或已获授权的图片，保留 `--source` 来源说明；
> 爬取前确认目标站点 robots.txt 与版权声明。仓库里不带任何第三方图片。

## API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/v1/blindbox/catalog` | 分类、可选尺寸、是否有图库 |
| POST | `/api/v1/blindbox/draws` | 抽一张，返回 `preview_url` 与统计 |
| GET | `/api/v1/blindbox/draws/{id}/preview.png` | 预览图（圆豆效果，透明底） |
| POST | `/api/v1/blindbox/draws/{id}/accept` | 落成图纸版本，返回 `pattern_version_id` |

请求示例：

```json
{
  "categories": ["animal", "food"],
  "size": 48,
  "colors": 12,
  "style": "retro",
  "complexity": 3,
  "exclude": ["a1b2c3d4e5f60718"],
  "provider": "auto",
  "seed": 123456
}
```

- `exclude`：客户端把最近抽到的 `signature` 回传，服务端最多重试 8 次避免重复。
- `seed`：给定后可复现；不给则用随机种子，响应里会带回实际使用的 `seed`。
- `colors`：上限 4–32。超出时会把出现次数少的颜色并入最接近的主色，而不是直接拒绝。

响应节选：

```json
{
  "id": "8f3…", "signature": "1a2b…", "title": "奶油小猫",
  "category": "animal", "category_label": "动物", "provider": "procedural",
  "style": "retro", "style_label": "复古八位",
  "complexity": 3, "complexity_label": "复杂",
  "seed": 987654, "size": 48, "max_colors": 16,
  "palette": [{"id": "F5", "hex": "#E7002F", "name": "MARD F5"}],
  "stats": {"colors": 7, "beads": 1284, "fill": 0.557},
  "preview_url": "/api/v1/blindbox/draws/8f3…/preview.png",
  "accept_url": "/api/v1/blindbox/draws/8f3…/accept"
}
```

抽到的结果在内存缓存里保存最近 64 张；过期后 `accept` / 预览返回 410，前端提示「换一个」。

## 代码结构

| 文件 | 职责 |
|---|---|
| `backend/blindbox/art.py` | 豆格画布、图元、从色卡里挑和谐配色 |
| `backend/blindbox/generators.py` | 原有八个题材的生成器 |
| `backend/blindbox/generators_more.py` | 新增六个题材（建筑/交通/游戏/天文/海洋/昆虫） |
| `backend/blindbox/styles.py` | 风格轴：调色板窗口、底色、量化、复杂度 |
| `backend/blindbox/naming.py` | 标题取名（奶油小猫、焦糖星星…） |
| `backend/blindbox/catalog.py` | 抽取、去重、限色、预览、图库 |
| `backend/blindbox/routes.py` | 四个 HTTP 接口、落版本 |
| `backend/blindbox/preview.py` | 渲染圆豆预览图 |
| `frontend/src/BlindBox.tsx` | 盲盒页面 |
| `scripts/blindbox_import.py` | 图库导入 |
| `scripts/blindbox_preview.py` | 生成分类样张拼版，人工检查出图质量 |
| `tests/test_blindbox.py` | 16 项：分类、风格、复杂度、复现、排除、限色、接受、导出、图库、耗时 |

## 自检

```powershell
python -m pytest tests/test_blindbox.py -q
python scripts/blindbox_preview.py 29 4     # 输出 blindbox-sheet.png
```
