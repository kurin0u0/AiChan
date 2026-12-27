# Agent 分支、提交与文档命名规则

本仓库执行 [CONTRIBUTING.md](../../CONTRIBUTING.md) 的分支与合规流程，细则见[多 Agent 协作流程 v2](collaboration-process-neon.md)。本规范沿用自 [refiLLMe](https://github.com/kurin0u0/refiLLMe/blob/main/docs/00-workflow/agent-workflow.md)。所有 AI Agent 与人类协作者提交前都必须遵守下面五条规则。

## 后缀用的是模型名

后缀是**写这份文档或做这次提交的模型名**，统一小写，例如 `-opus`、`-neon`、`-astra`。不使用工具或 harness 名称（不用 `-claude-code`、`-codex`、`-cursor`）。同一套工具换了模型，后缀同步更新。

## 规则 1：文档文件名加 `-模型名`

- 适用于 `docs/` 下的所有 Markdown 文档（设计、提案、规范、评审、计划、报告、复盘、ADR、节点文档），格式为 `<topic>-<模型名>.md`。
- 代码、测试、YAML 角色配置、台词包、脚本、JSON Schema、GitHub 模板等**非文档文件不加后缀**。
- 固定入口文件保持原名：`README.md`、`README.zh-CN.md`、`CONTRIBUTING.md`、`AGENTS.md`、`CLAUDE.md`、`CHANGELOG.md`、`THIRD_PARTY_NOTICES.md`、`docs/README.md`、`docs/00-workflow/agent-workflow.md`，以及业务子目录下的 `README.md` / `LICENSE.md`。
- 修改他人已有文档时不改文件名，也不为补后缀重命名历史文档。

## 规则 2：每条 commit 末尾加 `-模型名`

格式为 `<type>: <summary>-<模型名>`，例如 `feat: implement ffmpeg mastering chain-neon`。合并、文档、测试、CI、修复提交均适用；PR 标题同理。

## 规则 3：一单一个短分支，作者开 PR、作者合并

- 每张单从最新 `main` 切出 `<type>/<topic>-<模型名>` 短分支，例如 `docs/01-governance-and-contract-neon`、`feat/02-tts-core-and-voicepacks-neon`。
- 未完成或暂缓的功能（如 ChatGPT 声线）必须藏在默认关闭的功能开关后（`enable_chatgpt_voice=false`）。
- 公开仓库提交严禁留下私人邮箱，本仓库统一使用 GitHub noreply 邮箱。
- 和 `main` 冲突时作者 rebase 最新 `main`，复跑测试，仅对自己的单分支使用 `--force-with-lease`，禁止强推 `main`。
- 审阅通过（含 Owner 授权的临时单人自审）且自动检查全绿后，以 `--no-ff` merge commit 合入 `main` 并删除短分支。

## 规则 4：开发节点按需求算

一个需求从 Owner 拍板到发布算一个开发节点。节点文档在契约单先合入 `main`，后续每张实现单同步更新受影响部分，全量发布前九项必须齐全：

| 文档 | 内容 | 什么时候写 | 位置与命名 |
| --- | --- | --- | --- |
| Spec | 本节点完整规格：目标、范围、不做项、功能开关、目录负责 | 契约单 | `docs/<node>/spec-<模型名>.md` |
| AC | 逐条可验证验收标准、验证方式与实测结果 | 契约单建，验收后填 | `docs/<node>/ac-<模型名>.md` |
| TDD | 测试先行的用例清单、风险覆盖、测试文件与运行结果 | 契约单建，每张单补 | `docs/<node>/tdd-<模型名>.md` |
| HLD | 概要设计：分层模块、数据流、合规与外部依赖边界 | 契约单 | `docs/<node>/hld-<模型名>.md` |
| LLD | 详细设计：核心类/函数、数据结构、错误码、原子写与 DSP 参数 | 契约单建，改动同步 | `docs/<node>/lld-<模型名>.md` |
| ADR | 关键技术决策：背景、选项、决定、后果 | 出现决策的单 | `docs/adr/<四位编号>-<决策>-<模型名>.md` |
| API doc | CLI/Schema/HTTP 适配器契约，同步更新 `docs/03-specs/api/` | 契约单；改动同步 | `docs/<node>/api-<模型名>.md` |
| Change log | 每张单在「未发布」下加一条，发布时归档到版本标题 | 每张单 | `CHANGELOG.md` |
| README | 改功能或用法时中英文同步更新 | 相关单和发布 | `README.md` 与 `README.zh-CN.md` |

## 规则 5：README 中英文两份一起改

- `README.md`（英文）与 `README.zh-CN.md`（简体中文）内容一一对应，章节数、图片数、进度勾选条数一致且互相链接。
- 中文按自然中文表达编写，不逐句直译；研发流水账记入 `CHANGELOG.md`，不写入 README。
- `python3 tools/docs/check_docs.py` 自动校验两份 README 一致性。

## 推送前检查

提交或推送前必须逐项确认：

1. 当前不在 `main`，分支名和每条 commit subject 均以 `-<模型名>` 结尾；
2. 新增 `docs/` 文档均符合规则 1；
3. `python3 tools/repo/check_private.py` 输出 `0 problem(s)`（无版权音频、无权重、无真实本机路径、无私人邮箱、无密钥）；
4. `python3 tools/docs/check_docs.py` 全项 `ok`；
5. `ruff check` 与 `pytest` 全绿；
6. 未经 Owner 明确批准不执行 `git push` 或公开 Release。
