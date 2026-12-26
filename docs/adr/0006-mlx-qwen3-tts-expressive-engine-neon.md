# ADR 0006：以 Apple Silicon 原生 MLX Qwen3-TTS 替换 CosyVoice2-0.5B 后端

- 状态：已决定（2026-12-26，替代 [ADR 0005](0005-mlx-cosyvoice-apple-silicon-provider-neon.md)；Owner 已批准清理旧 `CosyVoice2-0.5B` 缓存与产物并切换至 `Qwen3-TTS`）
- 节点：`character-tts-v1`

## 背景

在实听对比 PR #5 接入的 `CosyVoice2-0.5B-8bit`（以及早期 `edge-tts`）配音结果后，发现两点根本短板：
1. **缺少真实呼吸与情绪起伏**：当本地暂无高质量富有情感的真人原声参考音频时，拿平淡合成音驱动 0.5B 级零样本克隆，听感依然偏机械播报，远逊于原生高表现力语音生成模型（如对比 B 站联合音视频生成案例的戏剧感染力）；
2. **依赖与维护负担**：`mlx-audio-plus 0.1.7` 存在未使用脚本提前 `import torch` 的兼容瑕疵，需要代码层 shim 隔离，且 `CosyVoice2-0.5B` 对超过十余字的长导演指令容易发生指令文本泄漏。

相比之下，阿里开源的 **Qwen3-TTS-12Hz-1.7B**（Apache 2.0）已登陆上游官方维护的 `mlx-audio`（无需 `mlx-audio-plus` 与任何 PyTorch shim），且提供互补的双模型路线：
- **`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`**（约 3.08 GB）：直接通过自然语言角色音色画像 + 分镜表演导演指令（`generate_voice_design`）生成极具呼吸感、停顿感与情绪爆发力的配音表演，**完全不依赖任何受版权保护的参考音频**；
- **`mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit`**：在用户于本地 `refs_local/` 放入个人非商用日语参考音频时，按 BYOR 规范执行 24 kHz 单声道零样本跨语种克隆。

在 Apple M4（16 GB 统一内存）实机验证 `Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` 推理速度达到 **RTF 0.70–0.89x**（快于实时），完整 9 幕近 4 分钟《CharADEs》宣言朗读全篇实听具备真实的吸气、戏谑反讽、高潮爆发与深夜低语收尾。

## 选项

1. **保留 `mlx-cosyvoice` 并行维护两套 MLX 依赖**：`mlx-audio-plus` 与上游 `mlx-audio` 存在包命名与生态割裂，且旧版 0.5B 缓存占用本机约 1.45 GB 空间，用户已明确指示“之前的删了”。
2. **彻底移除 `mlx-cosyvoice` 与 `mlx-audio-plus`，统一为基于上游 `mlx-audio` 的 `mlx-qwen3-tts`**：可选依赖分组 `[mlx]` 切换为 `mlx-audio>=0.6.0`，通过 `--mlx-mode auto|voice-design|voice-clone` 自动按是否提供 BYOR 参考音选择 `VoiceDesign-8bit` 或 `Base-8bit`。

## 决定

选 **2**。
- 删除 `src/aichan_tts/providers/mlx_cosyvoice.py`，新增 `src/aichan_tts/providers/mlx_qwen3_tts.py`（Provider 名称 `mlx-qwen3-tts`）；
- 在角色配置 Schema 新增可选字段 `voice_profile.voice_design_persona`，在台词行 Schema 新增可选字段 `instruct_override`，自动组合“锁定声线画像 + 分镜导演指令”；
- 在 `--mlx-mode auto` 下：未传 `--refs-manifest` 走 `voice-design`（零版权音频依赖，开箱即得高质量表演）；传入校验通过的 BYOR 参考音则切换 `voice-clone`；
- 按 Owner 决定清理本机 `~/.cache/huggingface/hub/` 中的旧 `CosyVoice2-0.5B-8bit` / `S3TokenizerV2` 缓存及旧版平淡试听音频。

## 后果

- 零 PyTorch、零 shim，直接复用上游 `mlx-audio` 生态，CI（Linux Ubuntu）继续零侵入通过；
- 公开仓库版权合规边界进一步强化：即使不准备任何本地参考音频，用户也能用 Apache 2.0 开源的 `VoiceDesign-8bit` 生成富有人格与情绪张力的配音；
- `VoiceDesign` 逐幕独立采样时首尾音色可能随提示词出现细微漂移，需通过统一 `voice_design_persona` 与分镜指令约束音色一致性，或由用户在本地开启 `--mlx-mode voice-clone` 彻底锁死音色。
