# 商品与场景折叠转场

把商品或场景素材制作成纵向收拢、主体保形移动和品牌落版的视频。包含商品折叠、城市折叠和城市换天空三个分支，以及可复用的本地渲染脚本。

## 使用

安装后输入 `$kill-bill-transition`，提供素材、参考效果、画幅和期望时长。商品图和透明前景需要同尺寸、同裁切；字体、Logo 和音频由使用者提供。

## 渲染环境

- Python 3.10 或更新版本。
- `python3 -m pip install -r requirements.txt` 安装 Pillow 和 NumPy。
- `ffmpeg` 和 `ffprobe` 在 PATH 中，支持 H.264 编码；使用音轨时需要 AAC。
- 自行准备并配置字体，中文标题需要支持相应字形的字体。

## 配置与运行

将 `assets/product-fold-config.json` 复制到自己的工程作为 `render-config.json`，按该配置文件所在目录填写素材路径。模板中的素材是占位路径，仓库不附带商品图片、品牌 Logo、字体或音乐。

```sh
python3 scripts/render_fold.py --config /path/to/project/render-config.json --output /path/to/project/output.mp4
```

城市折叠使用 `assets/fold-config.json`，运行前设置 `source`、`foreground`、`audio` 和 `font`；不要音轨时将 `audio` 改为 `null`。城市换天空使用 `assets/city-sky-config.json` 和 `scripts/render_transition.py`。

可先运行原创几何演示检查环境；该演示用于验证算法，并非参考视频复刻结果：

```sh
python3 scripts/render_transition.py --demo --width 320 --height 180 --output /path/to/project/demo.mp4
```

脚本输出视频、媒体信息、关键帧和制作记录。完整说明见 `SKILL.md` 与 `references/`。

本目录源码和说明采用 MIT 许可证。参考链接保留来源署名；参考视频、用户素材及字体未随本包分发。
