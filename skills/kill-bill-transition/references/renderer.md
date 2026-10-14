# 配置与运行

依赖 Python 3、Pillow、ffmpeg、ffprobe，本机运行。调用前检查环境；可用 Codex 的工作区 Python，不复制作者机器路径。保持 `scripts/` 和 `assets/` 的目录关系。

```bash
python -c "from PIL import Image; print(Image.__version__)"
ffmpeg -version
ffprobe -version
python scripts/render_transition.py --config project/transition.json --output project/final.mp4
```

存在输出或对应检查文件时默认拒绝覆盖。重渲染同一项目加 `--overwrite`。低清预览可加 `--width 640 --height 360`，最终按配置的尺寸重渲染。

## city-sky 配置

复制 [生产配置](../assets/city-sky-config.json)，替换素材路径。路径均相对于配置文件所在目录。以下单镜输出约 5.1 秒：

```json
{
  "style": "city-sky",
  "width": 1920,
  "height": 1080,
  "fps": 30,
  "foreground_mode": "live-mask",
  "motionDuration": 1.5,
  "bgDuration": 0.6,
  "titleDuration": 1.6,
  "sunDuration": 1.6,
  "posterDuration": 2.0,
  "bgStart": "#e8110e",
  "bgEnd": "#ffd139",
  "titleColor": "#ffffff",
  "shots": [
    {
      "source": "assets/city.mp4",
      "foreground": "assets/city-foreground.png",
      "source_start": 0,
      "title": "YOUR CITY"
    }
  ]
}
```

每镜先展示 `motionDuration` 秒原景，然后天空、日和字同时开始各自动画，持续至三者最长的时长，再展示 `posterDuration` 秒；鸟群持续移动。多镜直接切下一镜原景，不加扫黑。时长按帧取整，各阶段至少一帧：每镜总帧数约为 `round(motionDuration×fps) + round(max(bgDuration,titleDuration,sunDuration,1/fps)×fps) + round(posterDuration×fps)`，精确结果见输出清单。

这些是模板设计值。只有文字 1.6 秒在参考 UI 中明确核实；太阳 UI 约 1.5 秒而字幕为 1.6 秒。背景 0.6 秒不是教程实测。

### 素材与时间

| 字段 | 作用 |
|---|---|
| `style` | 全片风格，默认 `city-sky`；旧版只能显式选 `legacy-poster` |
| `width` / `height` | 偶数且至少 128，默认 1920×1080；改比例要重查构图 |
| `fps` | 1–60 的整数，默认 30 |
| `shots` | 非空数组，一镜一项 |
| `source` | 图片或 ffmpeg 可解码的视频 |
| `foreground` | 与源画面同尺寸、完整画布的透明 PNG；必须包含透明与可见区域 |
| `foreground_mode` | 视频默认 `live-mask`，保持连续播放；`freeze` 在入场时定格 |
| `source_start` | 视频源时间轴上的起始秒数，默认 0 |
| `freeze_time` | 仅 `freeze` 视频使用，默认起点加原景时长；必须在源片内 |
| `title` | 必填短标题；英文字母会转为大写 |
| `motionDuration` | 原景展示秒数，默认 1.5，须大于 0 |
| `bgDuration` | 天空淡入秒数，默认 0.6 |
| `titleDuration` / `sunDuration` | 字/日升起秒数，默认均 1.6；可以分别调整 |
| `posterDuration` | 完成入场后的展示秒数，默认 2.0，须大于 0 |

`source` 的 RGB 是前景颜色来源，`foreground` 的 alpha 是蒙版。图片和 `live-mask` 都不使用 PNG 自身的 RGB 替代原前景。

`live-mask` 不变速，按目标帧率采样，源片剩余时间必须覆盖整镜时长。不足时会报错，不自动循环或补冻结帧。蒙版固定不动，只适合稳定机位；没有自动分割、追踪或动态蒙版能力。

`freeze` 将源起点至 `freeze_time` 的区段映射到原景时长，可能变速，之后停止原片运动。冻结帧独立定位，长 GOP 或可变帧率素材不保证与前一帧精确连续，应查看交界。静态图片没有真实运动，但日、字、鸟群依然会动。

### 外观

这些参数可设为顶层默认，也可在某镜覆写。坐标与宽高为画布比例；`sunRadius` 相对于画布高度。

| 参数 | 默认值 | 作用 |
|---|---|---|
| `bgStart` / `bgEnd` | `#e8110e` / `#ffd139` | 左上到右下的渐变色 |
| `titleColor` | `#ffffff` | 文字颜色 |
| `titleWidth` / `titleHeight` | `0.64` / `0.27` | 字层宽、高比例；文字居中，过长须缩短 |
| `titleY` | `0.36` | 字层最终顶边位置 |
| `sunX` / `sunY` | `0.76` / `0.44` | 日心最终位置 |
| `sunRadius` | `0.20` | 日半径相对画布高度 |
| `birds` | `true` | 开启程序化鸟群 |
| `birdDelay` | `0.65` | 换天空开始后，鸟群出现的延迟秒数 |

顶层 `font` 可指定相对或绝对字体文件路径；不是每镜字段。默认替代字体不是 BOXING。脚本将字形拉为窄高比例，再给上半部加横条，所以自带条纹的字体需在代码中关掉额外横条才能保持原字形。它不是剪映文字“日出”的逐帧实现。中文必须配置包含相应汉字的字体文件，并实际检查缺字、压缩变形和遮挡。

默认图层：天空→圆日→文字→原始前景→鸟群。字、日被建筑遮挡，鸟可以飞越建筑。city-sky 不支持剪影前景，也不会显示 `subtitle` / `label` 页脚。只有本表及代码实际支持的参数可以使用，不臆造字体动画、鸟群视频路径或跟踪开关。

## 音频

源视频音轨不保留。独立音频配置如下：

```json
"audio": {
  "file": "assets/music.wav",
  "start": 0,
  "volume": 0.85,
  "fade_out": 0.35
}
```

`start` 是音源起点秒数，`volume` 是倍数，`fade_out` 是结尾淡出秒数。短音频补静音，长音频截断，不循环、不自动识别节拍。没有 `audio` 的素材成片为静音；仅 `--demo` 会补原创节拍。真实试听后才能确认音画节奏。

## 检查产物

- `final.mp4`：H.264 / yuv420p，faststart，有独立音源时带 AAC。
- `final.probe.json`：实际编码后的媒体信息。
- `final.manifest.json`：风格、镜头、帧数、前景模式、音频状态、抽帧位置。
- `final.contact.jpg`：每镜转场前与完成态截图，仅作初查。

正式验收需再看转场中间帧、硬切两侧、最后一帧，并连续播放。常规 contact 不证明中间动画或音频节奏正确。

## 算法测试与旧版

```bash
python scripts/render_transition.py --demo --width 640 --height 360 --output geometry-test.mp4
```

`--demo` 忽略真实素材，生成原创几何场景，只用于检查依赖、分层和动态。它不是实拍同款成片，真实制作不要加此开关。照片、视频加蒙版分支曾用原创测试素材执行验证；用户自己的摄影素材仍须逐镜验收。

旧版 `legacy-poster` 保留 `snapDuration`、`transitionDuration`、`colors`、`foreground_style=silhouette`、`subtitle`、`label`、`direction`，仅支持冻结。它只为旧项目兼容，不是当前小红书参考样式。当前任务不应选择旧版。
