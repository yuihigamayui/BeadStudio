---
title: BeadStudio 拼豆工作台
emoji: 🧩
colorFrom: purple
colorTo: green
sdk: docker
app_port: 7860
pinned: false
license: gpl-3.0
short_description: 把图片或文字做成拼豆图纸，带随机盲盒
---

# BeadStudio

把图片、文字或「随手抽一张」变成拼豆图纸，可逐格编辑、保存版本、导出编号图纸与材料清单。

![示例](examples/anime_avatar_v3_preview.png)

## 这个 Space 里能做什么

- **盲盒**：按题材/风格/复杂度随机抽图纸，不满就「换一个」；内置一万多条图纸（Kenney CC0 素材 + Twemoji）
- **底稿直转**：上传平涂 PNG，转成 29–100 格的拼豆图纸
- **审图**：画笔、橡皮、选区、批量换色、撤销重做，保存为新版本
- **导出**：编号图纸 PNG、像素 PNG、材料清单 CSV

## 注意

- 这是**单用户应用**：所有访问者共用同一份数据，重启后数据可能被清空（免费空间不保证持久化）。
- AI 设计需要自己配置模型密钥，Space 里默认关闭。
- 素材授权见 [NOTICE.md](backend/blindbox/gallery/NOTICE.md)。
