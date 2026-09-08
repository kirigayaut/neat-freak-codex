# Neat Freak Codex

面向 Codex 的项目长期记忆与上下文接续 Skill。当前源码版本：`3.1.0-codex.1`。

将项目长期事实和可恢复进度保存在精简的本地文件中，让不同对话和 Agent 按需读入并共享准确状态。适用于代码项目，也适用于论文、创意、求职和资料项目。调用名称保持 `$neat-freak`、`/neat` 或“洁癖”。

## 这次调整的依据

OpenAI 的 [GPT-6 Astra 指南](https://developers.openai.com/api/docs/guides/latest-model)提示，应审计 Skill 中会导致停顿的约束，并校准验证强度与输出形式。本版据此审查旧规则，针对实际冲突和脚本缺陷调整；不声称取得了未经模型对照实验测量的性能提升。

- 已有明确授权且条件满足时继续执行，不统一要求清理前再次确认。缺少授权或会丢失唯一证据时保留对象，提出具体待决项。
- 默认只处理本次变化；发布和交接不自动扩大到整个 workspace。纯文档检查完成后及时收口，复杂发布按实际环节验证。
- 工作中收到新反馈时只调整受影响部分，保留已确认结果。小范围收尾简短汇报，复杂差异才展示表格。
- 修复子项目盘点包含同仓库其他目录改动的问题。支持未建立 HEAD 的 Git 仓库、已知提交范围、非 Git 项目的显式路径、特殊文件名、列表截断与规则优先级。
- 纠正旧用例中“默认创建 AGENTS.md”与正文相冲突的要求；区分测试规格有效、脚本实测通过和模型行为评估。

以“小入口、当前状态、按需资料”分层管理。上下文将满或切换任务时，有恢复工作必需的新信息就保存检查点，未完成任务也可接续；没有新信息则零写入。当前状态保留明确标注的开放项和假设，稳定层只保留已确认事实。入口与进度文件的行数参考只是可调整的维护目标，不是模型能力阈值。

优先复用项目文件；用户明确要求建立项目长期记忆且缺入口时才创建最小导航。生成式 Memories 保持只读，写入宿主指定记忆入口需要直接授权；用户 review 才是验收依据。

接续时读取最新入口和进度，写回前重读并合并其他 Agent 的修改。跨 worktree 或主机要核对实际共享来源；本 Skill 不提供后台同步，也不扩大模型的物理上下文窗口。

## 用法

```text
用 /neat 对齐本次已提交接口变更后的 README 和接入文档
用洁癖把论文结论、引用清单和交付目录对齐，原始访谈不要动
```

普通问答、润色单个文件、无信息需要保留的压缩/新开任务，以及比较或升级 Skill 本身，不启动治理。

```text
上下文快满了，用洁癖保存当前未完成工作，方便新对话直接继续
维护本项目的长期记忆入口，详细证据按需读取，不要每轮载入完整历史
```

## 安装和来源

`neat-freak/` 是完整可安装目录，保留 `agents/`、`references/` 和 `scripts/`。通过当前宿主的 Skill 安装方式更新，并核对真实加载路径。同名旧备份应保存在发现目录之外。

本地源码更新不等于远端发布。通过 GitHub 安装时，先核对所选 ref/tag 中的 `metadata.version`，再使用 Codex 自带安装器。例如目标发布已存在时：

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo kirigayaut/neat-freak-codex --path neat-freak --ref <verified-ref>
```

宿主按其机制重新发现 Skill；若更新后未出现，再检查路径、启用状态或重启。不要用文件已写入代替当前会话已加载的证据。

## 只读盘点

需要 Python 3；脚本不联网、不读取文件正文、不修改项目。Bash 入口保留旧的 `--scope delta|full <project-root>` 调用方式，输出升级为结构化 JSON（schema 2）。依赖旧文本格式的外部消费者需要适配。

```bash
bash neat-freak/scripts/audit-inventory.sh --scope delta <project-root>
python3 neat-freak/scripts/audit_inventory.py --base <known-ref> <project-root>
python3 neat-freak/scripts/audit_inventory.py --path docs/decision.md <project-root>
python3 neat-freak/scripts/audit_inventory.py --scope full --limit 100 <project-root>
```

`--base` 纳入该提交到 HEAD 的已提交差异，并合并暂存、未暂存与未跟踪路径。`--path` 可重复，路径相对项目根且不能越界。配置的规则 fallback 用 `--fallback-name` 传入。列表默认最多显示 100 项，保留总数和截断状态；规则列表为候选，不证明宿主实际加载。

## 验证

```bash
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py neat-freak
python3 tests/validate.py
python3 tests/test_inventory.py -v
bash -n neat-freak/scripts/audit-inventory.sh
```

`quick_validate.py` 需要 PyYAML，项目测试与盘点脚本使用 Python 标准库。15 项可执行盘点测试覆盖范围隔离、提交范围、空仓库、只读性、规则候选、截断、路径边界与 Git 环境覆盖。

`tests/evals.json` 的 17 组行为规格及 `tests/trigger-eval.json` 的 33 组触发规格用于后续真实模型评估。`tests/validate.py` 只检查定义与夹具有效性，不宣称模型通过这些行为场景。

## 许可与上游

基于[数字生命卡兹克的 Neat Freak 3.0](https://github.com/KKKKhazix/khazix-skills/tree/main/neat-freak)制作，保留 MIT 许可和原版权声明。源码仓库：[kirigayaut/neat-freak-codex](https://github.com/kirigayaut/neat-freak-codex)。
