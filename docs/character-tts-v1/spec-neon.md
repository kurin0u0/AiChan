# 角色配音管线 v1：Spec（Neon）

- 节点：`character-tts-v1`
- 状态：实现与验收同步（2026-12-27）
- 关联需求：[PRD](../01-requirements/prd-neon.md) · 人设设计：[persona-voice-design-neon.md](../02-design/character-voice/persona-voice-design-neon.md) · 形象规范与援引：[ai-chan-visual-spec-neon.md](../03-specs/character/ai-chan-visual-spec-neon.md) / [ai-chan-visual-citations-neon.md](../03-specs/character/ai-chan-visual-citations-neon.md) · 技术方案：[tts-pipeline-proposal-neon.md](../02-design/architecture/tts-pipeline-proposal-neon.md)
- 节点其余文档：[验收表 AC](ac-neon.md)、[测试设计 TDD](tdd-neon.md)、[概要设计 HLD](hld-neon.md)、[详细设计 LLD](lld-neon.md)、[接口说明 API](api-neon.md)、ADR [0001](../adr/0001-byor-zero-shot-compliance-boundary-neon.md) [0002](../adr/0002-cross-lingual-jp-ref-architecture-neon.md) [0003](../adr/0003-audio-mastering-and-deterministic-manifest-neon.md) [0004](../adr/0004-chatgpt-character-source-and-voice-deferral-neon.md) [0005（已替代）](../adr/0005-mlx-cosyvoice-apple-silicon-provider-neon.md) [0006](../adr/0006-mlx-qwen3-tts-expressive-engine-neon.md)

## 1. 目标与范围

本节点交付 `AiChan` v1 的完整角色 TTS 配音管线与内置三语 AI Agent 语音包，满足以下范围：

| User Story | 本节点做什么 |
| --- | --- |
| US-1 角色注册表、视觉规范与暂缓开关 | `characters/{claude,gemini,chatgpt}.yaml` + 双仓（`ai-chan-sheets` / `meow-ai-arena`）视觉锚点、色锚、情绪-表情映射与强制署名校验 + `enable_chatgpt_voice=false` 严格封禁 ChatGPT 合成 |
| US-2 内置三语 AI Agent 语音包 | `scripts/packs/agent_events.yaml`（10 事件 x 2 角色 x 3 语种 = 60 条台词） |
| US-3 通用自定义台本配音 | `synth-line` 单句合成、`build-pack` 批量合成与长篇整轨拼接（`--stitch`、`--vocal-warmth`），附 `custom_dialogue.yaml`、`charades_readme.yaml`、`charades_readme_dramatic.yaml` |
| US-4 跨语种读音词典与文本安全 | `characters/pronunciation_lexicon.yaml`、技术词读音替换、控制字符剥离与长度门禁 |
| US-5 BYOR 日语参考音频校验 | `init-local-refs` 脚手架、`validate-refs` 音质与 Git 未追踪校验、`check_private.py` 公开仓库硬阻断 |
| US-6 可插拔 TTS 后端 | `mock`、`macos-say`、`edge-tts` 免版权后端 + Apple Silicon 原生 MLX `mlx-qwen3-tts`（`Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` 零版权参考音高表现力演绎 & `Base-8bit` BYOR 克隆）+ `gpt-sovits`、`cosyvoice`、`fish-speech` 本地零样本 HTTP 适配器 |
| US-7 广播级母带与确定性清单 | `ffmpeg` 首尾静音裁剪 + `-16 LUFS` / `-1.5 dBTP` 归一化 + `wav`/`mp3`/`ogg` 原子导出 + SHA-256 `manifest.json` 幂等缓存 |
| US-8 大厂治理与自审闭环 | 对齐 `refiLLMe` 规范、CI、全量自审归档（`docs/04-reviews/`）与预发报告，等待 Owner 验收后再推远端 |

### 明确不做（Out of Scope）

- 不制作或启用 ChatGPT 语音台词与配音文件；
- 不提交任何动画/游戏提取音频、声优样本、第三方受限画作或模型权重进 Git；
- 默认安装与 CI 不下载大型模型权重（仅在 Apple Silicon 用户显式安装 `[mlx]` 并调用 `--provider mlx-qwen3-tts` 时，于本机 `~/.cache/huggingface/hub/` 缓存 Apache 2.0 权重，绝不进入仓库）；
- 不向外部未授权公网服务器上传本地参考音频；
- 所有代码与规范变更均经短分支 Pull Request 合入 `main`，绝不跳过 PR 直接推送 `main`。

## 2. 功能开关

| 开关名 | 环境变量 | 默认值 | 语义 |
| --- | --- | --- | --- |
| `enable_chatgpt_voice` | `AICHAN_ENABLE_CHATGPT_VOICE` | `false` | 为 `false` 时，任何对 `chatgpt` 发起的合成请求立即返回 `E_CHARACTER_DEFERRED` |

## 3. 安全与合规硬约束

1. **绝不泄露版权资产**：`refs_local/`、`dist/`、`models/`、`*.wav`、`*.mp3`、`*.ogg`、`*.ckpt`、`*.pth`、`*.safetensors` 全部纳入 `.gitignore` 并由 `tools/repo/check_private.py` 强制拦截。
2. **默认回环地址约束**：本地零样本 HTTP 适配器默认只允许请求 `127.0.0.1`、`localhost`、`::1`，防止错误配置造成隐私与参考音外泄（需显式 `--allow-remote` 才放行局域网/远端）。
3. **来源署名严格隔离**：`claude`/`gemini` 锁定 `lmy414/ai-chan-sheets`（ZipZipPipe）；`chatgpt` 锁定 `chen-006/meow-ai-arena`（小叶子XIYZ / 喵了个猫了个咪了个猫）且显式禁止 `ai-chan-sheets`。完整视觉锚点、表情差分映射与双仓援引清册见 [ai-chan-visual-spec-neon.md](../03-specs/character/ai-chan-visual-spec-neon.md) 与 [ai-chan-visual-citations-neon.md](../03-specs/character/ai-chan-visual-citations-neon.md)。

## 4. 目录与负责人

| 目录 | 内容 | 常态负责人 | 本阶段执行 |
| --- | --- | --- | --- |
| `characters/`、`scripts/` | 角色配置、读音词典、三语台词包、许可声明 | Gemini | Gemini (`-neon`) |
| `src/aichan_tts/`、`tests/` | 核心合成引擎、适配器、母带链、CLI 与测试 | ChatGPT | Gemini (`-neon`) 代管 |
| `tools/`、`.github/`、`pyproject.toml` | 隐私/版权/文档校验、CI 工作流与打包配置 | Grok | Gemini (`-neon`) 代管 |
| `docs/`、`README*.md`、`AGENTS.md` | 流程、PRD、设计、节点九件套与评审记录 | Claude / Owner | Gemini (`-neon`) 代管 |
