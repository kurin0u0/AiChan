# 预发交付报告：角色配音管线 v1（`character-tts-v1`）（Neon）

- **日期**：2026-12-26
- **节点**：[docs/character-tts-v1/](../../character-tts-v1/spec-neon.md)
- **版本**：`0.1.0-dev`（本地预发验收态，尚未推送 GitHub 远端）
- **交付状态**：本地全量自动化门禁与三语语音包生成验证通过，**等待 Owner 试听验收并手动批准后执行远端推送与正式发布**。

## 1. 包含的变更单

| 单号 | 分支 | 合并记录 | 自审归档与标签 |
| --- | --- | --- | --- |
| `#1` | `docs/01-governance-and-contract-neon` | `28291ad`（契约先合） | [PR #1 自审记录](../../04-reviews/pr-01-governance-and-contract-review-neon.md)（`待补审`） |
| `#2` | `feat/02-tts-core-and-voicepacks-neon` | `4e37adb`（核心包、注册表、60 条三语台词与测试） | [PR #2 自审记录](../../04-reviews/pr-02-tts-core-and-voicepacks-review-neon.md)（`待补审`） |
| `#3` | `ci/03-e2e-verification-and-release-prep-neon` | 本单（本地 E2E 语音包生成、响度抽检、AC 验收与预发报告） | [PR #3 自审记录](../../04-reviews/pr-03-e2e-and-release-prep-review-neon.md)（`待补审`） |

## 2. 本地预发冒烟与声学实测结果

1. **自动化门禁（本地 CI 全量等价复现）**：
   - `python3 tools/repo/check_private.py`：`0 problem(s)`（拦截音频/视频/权重/BYOR 目录/本机路径/私人邮箱/密钥）
   - `python3 tools/docs/check_docs.py`：`links`、`readmes`、`workflow`、`templates`、`naming & nodes` 全绿
   - `ruff check src tests tools`：`All checks passed!`
   - `pytest -v`：`22 passed`
2. **三语语音包实测生成（存放于本地 `.gitignore` 隔离的 `dist/`）**：
   - `agent_events`（`edge-tts` 免版权神经试听后端）：首次合成 `total=60, synthesized=60, cached=0`（产出 60 个 `wav` + 60 个 `mp3` + `manifest.json`）；二次执行 `total=60, synthesized=0, cached=60`（100% SHA-256 幂等缓存命中）。
   - `custom_dialogue_demo`（`macos-say` 离线后端）：`total=4, synthesized=4`。
   - `synth-line` 单句冒烟（`macos-say`）：生成 `dist/smoke/claude/zh/smoke_single.wav`（`1.862s`, `24000 Hz`, mono）。
   - `init-local-refs`：已生成本地 `refs_local/` 目录骨架与 `refs_manifest.example.yaml`，准备就绪等待 Owner 按需放入个人非商用日语原声参考音（玛奇玛 / 刻晴）。
3. **EBU R128 响度母带抽检（目标 `-16.0 LUFS` / 峰值上限 `-1.5 dBTP`）**：

| 样本文件 | 体积 | 积分响度 | 真峰值 | 结论 |
| --- | --- | --- | --- | --- |
| `claude_task_complete_zh.wav` | 276.0 KB | `-16.6 LUFS` | `-2.2 dBTP` | 合格 |
| `claude_task_complete_ja.wav` | 322.1 KB | `-16.0 LUFS` | `-2.8 dBTP` | 合格 |
| `claude_task_complete_en.wav` | 238.1 KB | `-16.1 LUFS` | `-1.5 dBTP` | 合格 |
| `gemini_task_complete_zh.wav` | 206.8 KB | `-15.8 LUFS` | `-1.5 dBTP` | 合格 |
| `gemini_task_complete_ja.wav` | 247.2 KB | `-16.2 LUFS` | `-2.9 dBTP` | 合格 |
| `gemini_task_complete_en.wav` | 249.4 KB | `-16.8 LUFS` | `-1.5 dBTP` | 合格 |

## 3. 高危操作与未执行步骤说明（按协作流程第 7 节如实披露）

| 步骤 | 状态 | 说明 |
| --- | --- | --- |
| 本地虚拟环境安装开源依赖（`pyyaml`, `pytest`, `ruff`, `edge-tts`） | 已执行（Owner A4 批准） | 仅安装在项目 `.venv/` 内，不污染全局环境 |
| 首次推送到公开 GitHub 仓库 `kurin0u0/AiChan` | **未执行** | 按 Owner A4 指示冻结，等待 Owner 本地试听与审阅验收后手动批准推送 |
| GitHub Actions 云端 CI 首跑与保护分支 Ruleset 配置 | **未执行** | 依赖首次推送到远端后自动触发 |
| 跨模型第二审阅方复审（`待补审` 清零） | **未执行** | 按 Owner 2026-12-26 授权，待其他 AI 额度恢复后对 PR `#1`–`#3` 统一补审 |
| 本地零样本 1:1 玛奇玛/刻晴日语参考音克隆实测 | **待 Owner 放入本地素材** | BYOR `refs_local/` 骨架与 `gpt-sovits`/`cosyvoice`/`fish-speech` 适配器及本地 HTTP 模拟测试均已就绪 |

## 4. 节点九件套核对

- [x] Spec：[docs/character-tts-v1/spec-neon.md](../../character-tts-v1/spec-neon.md)
- [x] AC：[docs/character-tts-v1/ac-neon.md](../../character-tts-v1/ac-neon.md)
- [x] TDD：[docs/character-tts-v1/tdd-neon.md](../../character-tts-v1/tdd-neon.md)
- [x] HLD：[docs/character-tts-v1/hld-neon.md](../../character-tts-v1/hld-neon.md)
- [x] LLD：[docs/character-tts-v1/lld-neon.md](../../character-tts-v1/lld-neon.md)
- [x] ADR：[0001](../../adr/0001-byor-zero-shot-compliance-boundary-neon.md) / [0002](../../adr/0002-cross-lingual-jp-ref-architecture-neon.md) / [0003](../../adr/0003-audio-mastering-and-deterministic-manifest-neon.md) / [0004](../../adr/0004-chatgpt-character-source-and-voice-deferral-neon.md)
- [x] API：[docs/character-tts-v1/api-neon.md](../../character-tts-v1/api-neon.md) 与 [docs/03-specs/api/tts-pipeline-api-neon.md](../../03-specs/api/tts-pipeline-api-neon.md)
- [x] Change log：[CHANGELOG.md](../../../CHANGELOG.md)
- [x] 双语 README：[README.md](../../../README.md) 与 [README.zh-CN.md](../../../README.zh-CN.md)
