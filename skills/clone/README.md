# Clone Video

为 `/clone video` 提供本地编写的 Hypit 快捷入口，并整理文字、滚动和指针动效参考。

## 外部依赖

需要另行安装 [Hypit 官方 Skill](https://github.com/hypit-ai/hypit)，使它与 `clone` 同级：

```text
skills/
  clone/SKILL.md
  hypit/SKILL.md
```

本包仅包含本地编写的入口和动效参考，不捆绑 Hypit 源码、服务凭证或运行环境。Hypit 的安装、服务配置和预算按其官方说明处理。

## 使用

安装后输入 `$clone` 或约定的文字触发 `/clone video`，附上参考视频和改编要求。仅要求学习并收录动效时，Skill 会整理参考资料；要求制作视频时，入口调用同级 Hypit Skill。

`/clone video` 是约定的输入方式，不会为宿主注册内置斜杠命令。

本目录原创入口和参考整理采用 MIT 许可证。参考链接保留来源署名，外部 Hypit 不受本包许可证覆盖。
