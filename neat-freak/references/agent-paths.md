# Codex 规则、Skill 与 Memory 路由

只在涉及这些机制时读取。本机实际注入的说明、配置和工具清单用于确认运行现场；公共文档用于核实产品机制。不要凭目录存在判断已经启用。

## 规则加载

官方文档于 2026-09-08 核对的规则：

1. 全局从 `$CODEX_HOME`（默认 `~/.codex`）读取首个非空 `AGENTS.override.md` 或 `AGENTS.md`。
2. 项目通常从 Git 根到当前目录逐级查找；每层按 `AGENTS.override.md`、`AGENTS.md`、配置的 fallback 顺序最多取一个。没有项目根时只检查当前目录。
3. 全局在前，项目从根向下追加，较深层覆盖较浅层。合并体量由 `project_doc_max_bytes` 控制，文档默认 32 KiB；这不是 Memory 的限制。

当前宿主若额外注入了工作区规则，也纳入适用链。修改子目录中的文件前，再检查该路径对应的嵌套规则。盘点脚本根据文档优先级列候选，不能代替宿主实际加载诊断；配置了 fallback 时通过 `--fallback-name` 传入。

## Skill 发现与安装来源

当前公共 Codex 文档列出的本地发现位置包括：仓库从当前目录到仓库根的 `.agents/skills`、用户 `~/.agents/skills`、管理级 `/etc/codex/skills` 和系统内置 Skill。

一些桌面宿主同时提供 `$CODEX_HOME/skills` 和插件缓存中的 Skill。本 Skill 的安装位置以当前工具清单中的真实路径为准，不能仅凭公共文档把现有可用安装迁走。插件包按其分发源管理，不将整个缓存目录当作手工源码。

核对同名 Skill 时，区分软链、复制安装、定制 fork 和旧备份；同名不代表会自动合并。用户授权更新哪个来源，就同步哪个真身，保留定制名称与有意差异。落盘与当前会话已加载是两种状态；按宿主的刷新机制验证，不强制所有场景都新开任务。

## Memory

区分人工维护的项目档案、获准的记忆输入与机器生成的检索文件。`MEMORY.md` 这个文件名本身不决定写入权限。

- 先读当前环境的 Memory 指令。只有用户直接要求更新且环境给出受支持入口，才写该入口。
- Codex 生成的 `MEMORY.md`、`memory_summary.md`、原始记忆和 rollout summaries 不直接改写、压缩或删除。
- 不把普通“收尾”解释成记忆写入授权；也不顺手调整 `/memories`、生成配置或全局设置。
- 没有受支持入口时，授权范围内的项目事实仍可写回项目文档；明确报告未写入 Memory。
- 不跨平台套用行数或体量阈值，不仅因文件变大就要求压缩。

## 其他平台或共存项目

只检查当前平台与用户纳入的范围。实际使用 CLAUDE.md、软链或导入时，以项目声明和该平台加载规则为准；不擅自翻转同源方向。未知记忆机制先只读，并保留无法确认的状态。

## 官方核验入口

- [Codex AGENTS.md](https://developers.openai.com/codex/guides/agents-md/)
- [Codex Skills](https://developers.openai.com/codex/skills/)
- [Codex Memories](https://learn.chatgpt.com/docs/customization/memories)
