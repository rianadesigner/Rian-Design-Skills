# 自建 Codex Skills

此目录收录 rianadesigner 自建的四个 Skill。

| Skill | 触发方式 | 依赖 |
| --- | --- | --- |
| [skill-optimize](skill-optimize/) | `$skill-optimize`、约定文字 `/skill 优化` | 能读取待审规则与证据的工具 |
| [kill-bill-transition](kill-bill-transition/) | `$kill-bill-transition` | Python、Pillow、NumPy、ffmpeg、ffprobe及自己的素材 |
| [clone](clone/) | `$clone`、约定文字 `/clone video` | 单独安装的官方 Hypit Skill与服务配置 |
| [ifs-case-generator](ifs-case-generator/) | `$ifs-case-generator` | if Studio账号及平台操作工具 |

## 安装与换电脑恢复

在 Codex 中提供对应目录链接并要求安装，或使用已随 Codex 安装的 Skill Installer：

```sh
python3 "$HOME/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo rianadesigner/Rian-Design-Skills \
  --path skills/skill-optimize skills/kill-bill-transition skills/clone skills/ifs-case-generator
```

如果当前客户端没有该脚本，可下载仓库后，将需要的完整 Skill 文件夹复制到个人 Skill 目录，再开始新会话。已有同名 Skill 时先备份，由使用者决定是否替换。工具环境、服务授权、API 凭证和素材分别配置，不放入 Skill 仓库。

安装 `clone` 后还需单独安装官方 Hypit，确保 `clone/SKILL.md` 与 `hypit/SKILL.md` 同级。折叠转场的配置模板需要填写自己的素材和字体路径。

## 许可与来源

每个自建 Skill 目录中的源码和说明采用该目录的 MIT 许可证。此许可仅适用于这四个目录，不对仓库其他设计资料、工具、第三方依赖或链接中的素材作授权声明。

`ifs-case-generator` 的原插件源码是作者自己的 [ifs-case-generator-plugin v1.1.0](https://github.com/rianadesigner/ifs-case-generator-plugin/tree/v1.1.0)。`clone` 的外部依赖是 [Hypit](https://github.com/hypit-ai/hypit)。动效参考保留原始来源链接和署名。
