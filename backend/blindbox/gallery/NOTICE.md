# 内置图库素材来源

本目录的 `builtin.json.gz` 由 [Kenney](https://kenney.nl/assets) 的素材转成拼豆图纸，
全部素材为 **CC0 1.0**（公有领域贡献，可商用、无需署名）。

用到的素材包：
- Animal Pack Remastered
- Fish Pack
- Foliage Pack

重新生成：

```powershell
python scripts/build_builtin_gallery.py --sprites <解压后的 2d 目录>
```

当前共 101 条（29×29 与 48×48 各一份）。


## Twemoji（`builtin-twemoji.json.gz`）

- 来源：https://github.com/jdecked/twemoji
- 授权：**CC-BY 4.0**（需要署名，可商用）
- 版权：Copyright 2020 Twitter, Inc and other contributors
- 说明：本项目把 Twemoji 的 72×72 PNG 转成拼豆图纸（`scripts/build_twemoji_gallery.py`），
  未修改图形本身，仅做栅格化与色卡映射。

## Kenney 人物（`builtin-characters.json.gz`）

- 来源：https://kenney.nl/assets/character-pack
- 授权：**CC0 1.0**
- 说明：皮肤、表情、发型三层合成为头像，见 `scripts/build_character_gallery.py`。
