# PR #4 审阅记录：长篇朗读韵律编排、暖声母带与 CharADEs README 配音优化（Neon）

审阅结论：批准（临时单人自审，待补审）

- **关联分支**：`feat/04-longform-narration-and-prosody-neon`
- **风险等级**：高风险（Schema 新增可选韵律字段、中文读音词典扩展、`ffmpeg` 整轨拼接与动态响度算法）
- **审阅模式**：Owner 2026-12-26 临时授权单人先做先审，标记 `待补审`。

## 听感闭环与迭代记录（实听验证）

本次对 `kurin0u0/CharADEs` 的 `README.md`（跳过 `2026-12-23 · 仓库初始化（Opus）` 与文末引文）做了完整的「合成 → 实听诊断 → 架构优化 → 复听精修」三轮闭环：

| 轮次 | 实听发现的问题 | 工程与台本优化 | 复听结果 |
| --- | --- | --- | --- |
| Baseline v1 (`290.3s`) | `ADE（Agentic...` 吞字为 `"ADAgentic"`；章节号粘连（`"二曾经"`、`"三动摇"`、`"七凡是"`）；`"比划"` 多处误读第一声 `"bǐ huā"`；全篇锁死 `-8%/-4Hz` 平铺直叙无情绪起伏与停顿层次 | 扩展 `pronunciation_lexicon.yaml`（`比划 -> 比画`、`ADE -> A D E`、`CharADEs -> Charades`）；新增 6 类长篇情绪预设与 `pause_after_ms`/韵律覆盖字段；新增 `--vocal-warmth` 暖声 EQ 与 `--stitch` 整轨无损停顿拼接 | v2 (`256.9s`) 全部读音准确、无吞字粘连、戏剧停顿与叙事节奏清晰 |
| Optimized v2 -> v2.1 | 每段独立 `-16 LUFS` 归一化把结尾私密随想（`s36–s38`）的轻声压回与正文同响度；两字金句 `"你会。"` 在 `-14%` 语速下尾音略拉长 | 在 `stitch_narration` 中新增相对增益保留（`_percent_volume_to_db`）与整轨宽动态范围 `LRA=14`；将 `"你会。"` 调整为 `-6% / -2Hz` 并加大结尾随想轻声幅度 | v2.1 全轨 `-16.1 LUFS` / `-1.5 dBTP` / `LRA 3.5 LU`；实听 `03:48–04:17` 金句干脆、结尾轻柔贴耳 |

## 代码自审与修复记录

| 编号 | 级别 | 问题位置 | 发现详情 | 处理结果 |
| --- | --- | --- | --- | --- |
| R4-1 | 中 | `src/aichan_tts/pipeline.py` | 初次编辑时把 `if stitch` 分支误插入 `synthesize_single_line`，被 `ruff F821` 拦截 | 已修正仅留在 `build_voice_pack` 中 |
| R4-2 | 低 | `src/aichan_tts/registry.py` | `pause_after_ms` 需防止 bool 被当成 int（Python 中 `isinstance(True, int)` 为真）以及过大数值造成内存膨胀 | 已显式排除 `bool` 并限制 `[0, 5000]` 毫秒区间 |

## 自动化门禁验证

- `python3 tools/repo/check_private.py`：`0 problem(s)`（本地 `dist/` 所有长篇音频零泄漏）
- `python3 tools/docs/check_docs.py`：全项 `ok`
- `ruff check src tests tools`：`All checks passed!`
- `pytest -v`：`23 passed`（新增 `test_longform_charades_narration_stitch_and_warmth_eq` 验证拼接时长、暖声 EQ 与读音替换）

— Gemini（`-neon`），临时自审位（待补审）
