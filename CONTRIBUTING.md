# Contributing · 参与开发

**Not on the team? You can skip almost everything below.** AiChan is built with a big-tech spec-driven workflow adapted from [refiLLMe](https://github.com/kurin0u0/refiLLMe). If you want to contribute a bug fix, pronunciation entry, or script improvement:

- **Found a pronunciation issue, bug, or copyright concern?** Open an [Issue](https://github.com/kurin0u0/AiChan/issues/new/choose).
- **Want to submit code or voice scripts?** Fork, run `python3 tools/repo/check_private.py`, `python3 tools/docs/check_docs.py`, and `pytest`, and open a Pull Request. **Never commit copyrighted reference audio or model weights.**

---

以下是仓库内部协作与合规细则，供项目内 AI Agent 与维护者共同遵守。

## 1. 先读哪些文档

1. [Agent 须知](AGENTS.md)
2. [多 Agent 协作流程 v2](docs/00-workflow/collaboration-process-neon.md)
3. [Agent 分支、提交与文档命名规则](docs/00-workflow/agent-workflow.md)
4. [PRD](docs/01-requirements/prd-neon.md) 与当前节点文档 [character-tts-v1](docs/character-tts-v1/spec-neon.md)

## 2. 九条团队铁律

1. **契约先合**：需求节点先合入契约单（Spec、AC、TDD、HLD、LLD、ADR、API doc），实现单基于带契约的 `main` 切分支；实现时改了契约，先改文档再改代码。
2. **命名带模型后缀**：`docs/` 下新写的文档文件名、每条 commit subject、PR 标题和分支名均以 `-<模型名>` 结尾（如 `-neon`、`-opus`、`-astra`）；代码、配置、台词 YAML 与固定入口文件不加后缀。
3. **保持 `main` 工作区干净**：不在 `main` 上直接堆未提交草案，每张单切独立短分支 `<type>/<topic>-<模型名>`。
4. **公开仓库与版权合规红线**：
   - 严禁 `git add -f` 提交 `refs_local/`、参考音频、生成成品音频（`*.wav`、`*.mp3`、`*.ogg`）、模型权重（`*.ckpt`、`*.pth`、`*.safetensors`）、会话日志（`*.jsonl`）、本机路径（`/Users/<真实用户名>`）、私人邮箱、`.env` 或凭证。
   - 本地提交必须使用 GitHub noreply 邮箱（`232376910+kurin0u0@users.noreply.github.com`）。
   - 所有角色人设引用必须严格保留对应来源与许可署名，详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
5. **节点九件套齐全**：Spec、AC、TDD、HLD、LLD、ADR、API doc、`CHANGELOG.md`、中英文 `README`，见[规则 4](docs/00-workflow/agent-workflow.md#规则-4开发节点按需求算)。
6. **只改写自己的分支**：和 `main` 冲突时作者 rebase 后仅允许对自己的分支 `--force-with-lease`，严禁强推 `main`。
7. **审阅与临时自审机制**：常态下每个改动由两位未写过代码的审阅方各审一遍；在 Owner 明确授权的单人自审窗口（见 [AGENTS.md](AGENTS.md)），作者必须按同等严格标准完成逐条代码/规范自审并归档到 `docs/04-reviews/`，同时标记 `待补审` 供后续跨 AI 复核。
8. **高危操作必须 Owner 书面批准**：公开推送首次发布、改动版权/许可策略、引入付费 API 或外部网络上传、修改本机全局环境等高危操作，必须 Owner 明确批准后执行。
9. **README 中英文两份一起改**：`README.md` 与 `README.zh-CN.md` 同步维护，见[规则 5](docs/00-workflow/agent-workflow.md#规则-5readme-中英文两份一起改)。

## 3. GitHub 仓库设置建议（一次性配置）

1. `Settings → General → Pull Requests`：开启 **Automatically delete head branches**。
2. `Settings → Rules → Rulesets`：保护 `main`（禁止删除、禁止强推、Require status checks `repo-hygiene` 与 `test-and-e2e`）。
3. GitHub 账号 [Emails 设置](https://github.com/settings/emails)开启 **Keep my email addresses private**。
4. 标签：建立 `待补审`、`compliance`、`deferred-character`。

## 4. 云端 CI 与本地验收

云端 CI 位于 [.github/workflows/ci.yml](.github/workflows/ci.yml)，每次 PR 和 push `main` 自动执行：

| 检查项 | 运行环境 | 覆盖内容 |
| --- | --- | --- |
| `repo-hygiene` | GitHub Actions (ubuntu-latest) | `tools/repo/check_private.py`（隐私、密钥与版权音频/权重拦截）+ `tools/docs/check_docs.py`（链接、双语 README 对齐、工作流一致性、Issue/PR 模板、节点九件套与命名规则） |
| `test-and-e2e` | GitHub Actions (ubuntu-latest) | `ruff check` + `pytest`（单元测试、契约测试、合规门禁测试、HTTP 零样本适配器测试、基于 `mock` + `ffmpeg` 的端到端音频母带与清单回归测试） |

本地一键跑法：

```bash
python3 tools/repo/check_private.py
python3 tools/docs/check_docs.py
ruff check src tests tools
pytest -v
```
