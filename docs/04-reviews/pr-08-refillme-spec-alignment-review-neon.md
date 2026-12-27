# PR #8 审阅记录：对齐 `refiLLMe` Spec 规范、补齐节点文档与准备公开 PR（Neon）

- **审阅结论**：`批准（临时单人自审，待补审）`
- **关联节点**：`character-tts-v1`
- **关联分支**：`feat/character-tts-v1-neon`
- **审阅人**：Gemini (`-neon`)
- **审阅模式**：Owner 2026-12-27 指示按 `https://github.com/kurin0u0/refiLLMe` 的 spec 规则走 GitHub Pull Request 提交；遵循临时单人先做先审授权，标记 `待补审`。

## 1. 对照 `refiLLMe` 规范逐项核对与修复

| 编号 | 严重度 | 位置 | 发现缺口 | 处置结果 |
| --- | --- | --- | --- | --- |
| R8-1 | **中** | `docs/character-tts-v1/{spec,hld,ac}-neon.md` | PR #6（`mlx-qwen3-tts`）与 PR #7（双仓视觉规范 Spec）合入后，`spec-neon.md`、`hld-neon.md`、`ac-neon.md` 仍停留在 PR #3 状态，未完整反映 `mlx-qwen3-tts`、整轨拼接与 `AC-V1..V5`，也缺少 `refiLLMe` `spec-opus.md` 标准的“节点其余文档”导航行 | 已同步更新 `spec-neon.md`、`hld-neon.md`（含 Mermaid 图与外部边界表）与 `ac-neon.md`（补齐 `#4`–`#8` 验收结果与 `V1–V5`），确保 `character-tts-v1` 九件套全部保持最新一致 |
| R8-2 | **中** | `characters/LICENSE.md`、`THIRD_PARTY_NOTICES.md`、`ai-chan-visual-citations-neon.md` | 对照 `refiLLMe` PR #19 的版权实践，缺少 ZipZipPipe 原始授权出处链接（B 站 `BV1bARXBYEZz` 与 Pixiv `148186519`）、`meow-ai-arena` MIT 许可全文附注以及品牌标志形态发饰的显式免责/撤下风险说明 | 已全部补齐至三份文件，确保合规粒度与 `refiLLMe` 保持一致 |
| R8-3 | **中** | `pyproject.toml` | `license = "MIT"`（PEP 639）要求 `setuptools>=77.0`，但 `build-system` 仅声明 `setuptools>=68.0`，在部分旧构建隔离缓存环境下有 CI 安装风险 | 升级 `requires = ["setuptools>=77.0"]` |
| R8-4 | **高** | Git 分支与推送流程 | `origin/main` 尚停留在 `Initial commit`，必须严格遵循 `refiLLMe` 规则 3 通过短分支 `feat/character-tts-v1-neon` 开 GitHub Pull Request 并触发 CI，绝不直接向 `main` 强推或裸推 | 保持本地与远端 `main` 对齐于 `origin/main` 基线，仅推送 PR 分支 `feat/character-tts-v1-neon` 并在 GitHub 按 `.github/pull_request_template.md` 发起规范 PR |

## 2. 门禁核验

- `python3 tools/repo/check_private.py`：`0 problem(s)`
- `python3 tools/docs/check_docs.py`：全项 `ok`
- `ruff check src tests tools`：`All checks passed!`
- `pytest -v`：`26 passed`
- `aichan-tts validate-scripts`：通过（4 packs / 111 lines / 3 characters）
