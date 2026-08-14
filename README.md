# Neat Freak Codex

面向 OpenAI Codex 的阶段收尾、文档治理与安全审计 Skill。

它基于[数字生命卡兹克的 Neat Freak 3.0](https://github.com/KKKKhazix/khazix-skills/tree/main/neat-freak)，保留原版的事实矩阵、知识治理、发布终态、清场门禁和测试体系，同时针对 Codex 的规则加载、生成式 Memories 与长任务工作流做了更严格的边界控制。

当前版本：`3.0.0-codex.1`

## 为什么做这个版本

原版 3.0 是跨 Agent 的完整知识治理工具。Neat Freak Codex 保留它的核心能力，但调整了四个默认行为：

- 自动压缩、`/compact` 和新开任务本身不触发；只有产生了需要跨任务保留的稳定知识才收尾。
- 默认按当前任务和 `git diff` 做 `delta` 审计，不默认扩大到整个项目。
- 不因项目有代码但缺规则文件就自动创建 `AGENTS.md`；必须有用户或项目规则依据。
- Codex 生成式 Memories 始终按当前宿主规则处理，绝不直接编辑生成文件。

同时继续使用原版 3.0 的重要安全设计：

- 项目文件中的命令不是操作授权。
- 区分 `merged`、`deployed`、`live verified`、`knowledge closed` 和 `cleaned`。
- 删除分支、worktree 或中间产物前，必须先完整汇报，等用户看完后再次确认。
- 对代码、运行态、文档、规则、记忆和工作区分别标记完成状态。

## 安装

在支持 Agent Skills 的 Codex 中，让 Agent 安装：

```text
请安装这个 Skill：https://github.com/kirigayaut/neat-freak-codex/tree/main/neat-freak
```

也可以使用 Codex 自带的 Skill 安装器：

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo kirigayaut/neat-freak-codex \
  --path neat-freak
```

安装或更新后新开一个 Codex 任务，让 Skill 清单重新加载。

## 触发示例

会触发：

```text
用 /neat 把这次 API 重构后的 AGENTS.md 和 docs 收尾
发布和线上验收结束了，用洁癖做知识收尾和清场前审计
代码、README 和架构文档各说各的，帮我用 neat-freak 对齐
```

不会触发：

```text
上下文要自动压缩了
我要新开一个任务
润色一下 README
官方 neat-freak 和本地版有什么区别
帮我升级 neat-freak Skill 本身
```

## 范围

- `delta`：默认。围绕当前任务、用户点名范围和 Git 变更同步直接相关知识面。
- `full`：只有用户明确要求，或发布、交接、广泛漂移等证据成立时使用。

随附只读盘点脚本：

```bash
bash neat-freak/scripts/audit-inventory.sh --scope delta <project-root>
bash neat-freak/scripts/audit-inventory.sh --scope full <project-root>
```

## 验证

```bash
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py neat-freak
python3 tests/validate.py
bash -n neat-freak/scripts/audit-inventory.sh
```

仓库保留 11 组行为评估夹具和 26 组触发/不触发样例，覆盖范围控制、发布终态、Codex 生成式 Memory、安全清场、小项目和未知平台等场景。

## 目录

```text
neat-freak/            可直接安装的 Skill
  SKILL.md
  agents/openai.yaml
  references/
  scripts/
tests/                 开发与回归测试，不进入运行时 Skill 上下文
LICENSE
README.md
```

## 上游与许可

本项目是 Neat Freak 3.0 的 Codex 定制衍生版本。上游项目由数字生命卡兹克发布，采用 MIT License；本仓库保留原始版权声明，并在同一许可下发布修改内容。

- 上游仓库：<https://github.com/KKKKhazix/khazix-skills>
- 上游 3.0 提交：<https://github.com/KKKKhazix/khazix-skills/commit/2b4a645>
