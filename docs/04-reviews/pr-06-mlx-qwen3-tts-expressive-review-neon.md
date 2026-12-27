# PR #6 审阅记录：以 Apple Silicon 原生 `mlx-qwen3-tts` 替换 `mlx-cosyvoice` 并交付高表现力配音（Neon）

- **审阅结论**：`批准（临时单人自审，待补审）`
- **关联节点**：`character-tts-v1`
- **关联分支**：`feat/06-qwen3-tts-expressive-engine-neon`
- **审阅人**：Gemini (`-neon`)
- **审阅模式**：Owner 2026-12-26 批准升级至 `Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` 并指示删除旧 `CosyVoice2` 缓存与平淡试听音频；遵循临时单人先做先审授权，标记 `待补审`。

## 1. 实听评测与自审发现

| 编号 | 严重度 | 位置 | 问题描述 | 处置结果 |
| --- | --- | --- | --- | --- |
| R6-1 | **高** | `dist/charades_readme_dramatic/`（`scene_01_opening`） | 首次生成全篇 9 幕（`245.8s`）并逐段复听时，发现 `scene_02` 至 `scene_09` 情绪张力极佳，但 `scene_01_opening` 存在两处瑕疵：（1）`00:15–00:16` 尾音 `Environment` 后出现约 `1.5s` 明显呼气/底噪杂音；（2）开场声线偏高偏亮，与第 2 幕起低沉丝绒的成熟女声存在割裂感 | 优化 `scripts/examples/charades_readme_dramatic.yaml` 中 `scene_01_opening` 的标点与导演指令（明确锁定低沉丝绒成熟女声与干净收尾），利用 SHA-256 幂等缓存（`8/9 cached`）仅重录第 1 幕并在 `17s` 内完成重拼；复听 `00:00–00:28` 确认零杂音、`Charades` / `ADE` 吐字清晰、与第 2 幕音色自然衔接 |
| R6-2 | **中** | `pyproject.toml` / `providers/` | 从 `mlx-audio-plus` 迁回上游 `mlx-audio` 时需确保彻底移除旧 `mlx_cosyvoice.py`、`torch` 隔离 shim 与旧 CLI 枚举值，避免残留不可运行的死分支 | 已 `git rm src/aichan_tts/providers/mlx_cosyvoice.py`，将 `pyproject.toml` `[mlx]` 切换为 `mlx-audio>=0.6.0`，CLI/工厂/环境变量/`.env.example`/单测/双语 README 与文档全面对齐 `mlx-qwen3-tts`；并标记 ADR 0005 为 `已替代`、新增 ADR 0006 |
| R6-3 | **中** | `src/aichan_tts/providers/mlx_qwen3_tts.py` | `auto` 模式在无 BYOR 参考音时默认走 `voice-design`，但若用户显式传入 `--mlx-mode voice-clone` 却未提供参考音，必须立刻以 `E_REF_AUDIO_INVALID` 失败而非静默回退 | 在 `MlxQwen3TTSProvider.__init__` 中按 `self.mode == "voice-clone"` 动态设置 `requires_reference = True`，并在 `cache_signature()` 与 `synthesize()` 双重拦截缺失参考音，已由单元测试覆盖 |
| R6-4 | **低** | 本地工作区与 HF 缓存 | Owner 要求删除旧模型与旧平淡音频；需精准清理且不误删用户原有无关缓存（如 `SenseVoiceSmall`、`whisper`、`clip`）及保留干净的 60 条三语 `agent_events` 语音包 | 已精准清理 `~/.cache/huggingface/hub/` 下旧 `CosyVoice2-0.5B-8bit` 与 `S3TokenizerV2` 缓存，清理旧版平淡 `dist/` 目录及临时 `dist/qwen3_audition/`；保留未受影响的 `dist/agent_events/` 与 `dist/custom_dialogue_demo/` |

## 2. 合规与门禁核验

- `python3 tools/repo/check_private.py`：`0 problem(s)`（无版权音频、无模型权重、无本机绝对路径、无隐私邮箱或密钥）
- `python3 tools/docs/check_docs.py`：全项 `ok`（含中英文 `README.md` / `README.zh-CN.md` 结构同步、全仓文档死链检查、ADR 0005/0006 交叉引用）
- `ruff check src tests tools`：`All checks passed!`
- `pytest -v`：`24 passed`（完整覆盖 `MlxQwen3TTSProvider` 的 `auto`/`voice-design`/`voice-clone` 路由、24 kHz 参考音重采样、`voice_design_persona` + `instruct_override` 组合、缓存键变化与异常路径）
- `aichan-tts validate-scripts`：通过（4 个台词包、111 条台词、3 个角色配置，`chatgpt` 继续保持 `enabled: false` 与 `meow-ai-arena` 隔离署名）
- Apple M4 实机端到端与实听验收：`dist/charades_readme_dramatic/claude/zh/charades_readme_dramatic_full.{wav,mp3}`（`239.039s`，`ffmpeg ebur128` 实测 `-16.1 LUFS`、真峰值 `-1.5 dBFS`、`LRA 3.1 LU`，二次重录第 1 幕命中 `8/9` 缓存，全篇复听确认情绪充沛且无杂音泄漏）。

## 3. 遗留风险与后续补审说明

- `VoiceDesign-8bit` 在跨幕长篇朗读中表现力突出，但各幕独立采样仍会存在轻微声色起伏；若 Owner 希望 100% 锁定单一声线或直接使用本地玛奇玛/刻晴日语参考音，可直接启用已内置的 `--mlx-mode voice-clone`（基于 `Qwen3-TTS-12Hz-1.7B-Base-8bit` + `refs_local/`）。
- 本单暂未推送远程仓库，待 Owner 试听验收满意并明确批准后再执行 `git push`；待其他 AI 角色恢复额度后由 Claude（架构/接口）补审并更新状态。
