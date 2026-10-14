# if Studio 案例生成

把用户输入、文档或表格中的案例转化为分阶段执行的 if Studio 画布案例，核对官方技能引用、生成结果和最终链接。

## 来源

本目录同步自作者自己的 [ifs-case-generator-plugin](https://github.com/rianadesigner/ifs-case-generator-plugin/tree/v1.1.0) v1.1.0 源码中的 Skill。这里发布独立 Skill 文件；完整插件安装方式仍以原仓库为准。

## 使用

安装后输入 `$ifs-case-generator`，附上案例目标、来源和素材。使用者需要可访问的 if Studio 账号，以及能操作平台的浏览器或连接工具；安装 Skill 本身不授予平台权限或模型额度。

Skill 会核验官方技能、建立阶段计划、逐轮生成、检查结果，并取得真实画布链接。来源未提供可执行步骤时，自动生成至少三个有依赖关系的阶段；已有步骤按原顺序保留。每个案例须达到十个有效结果，明确禁止额外产物而数量不足时，会记录未达到该案例门槛。

## 文件

- `SKILL.md`：入口与执行流程。
- `references/`：来源台账、Prompt 规则、修复策略和质量门槛。
- `agents/openai.yaml`：Codex 菜单信息。

采用本目录的 MIT 许可证。用户业务数据、素材、画布内容和平台服务不受本包许可证覆盖。
