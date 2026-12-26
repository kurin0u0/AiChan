# 跨语种 TTS 配音管线技术方案（Neon）

- 状态：定稿（2026-12-26）
- 运行目标硬件：Apple Silicon Mac（M4 / 16 GB 统一内存，macOS 15+）+ Linux CI（Ubuntu）
- 关联需求：[PRD](../../01-requirements/prd-neon.md)

## 1. 核心技术约束

1. **跨语种零样本合成要求**：原声优参考音频为**日语（`ja`）**，但输出必须高质量覆盖**中文（`zh`）、日语（`ja`）、英语（`en`）**三语，且中文/日语中夹杂技术英文词（如 `API`、`PR`、`Token`）。
2. **公开仓库版权隔离（BYOR）**：严禁把原作声优参考音或微调权重提交到 Git；仓库本身必须仅靠免版权后端就能在 CI 与新机器上 100% 跑通测试与试听。
3. **本机资源与成本约束**：16 GB M4 Mac 本地运行不依赖付费商业 API；同时不自动下载数 GB 第三方大模型权重污染开发机。

## 2. 候选 TTS 后端对比与选型

| 方案 | 日语参考 -> 中/日/英跨语种能力 | M4 16GB 本地运行 | 版权/合规性 | 结论与定位 |
| --- | --- | --- | --- | --- |
| **GPT-SoVITS v2 / v2Pro（本地 HTTP API v2）** | **极强**：动漫二次元日语参考音跨语种念中/日/英的社区事实标准，支持参考文本与精确语种切分 | 支持（MPS/CPU，约 3–6 GB 内存） | BYOR 本地运行，零外传 | **首选本地零样本适配器**（`gpt-sovits`） |
| **CosyVoice 2（本地 HTTP API）** | **极强**：支持 `inference_cross_lingual` 与 `inference_instruct2` 细粒度情绪控制，中/日/英自然度高 | 支持（MPS/MLX/CPU，约 4–7 GB 内存） | BYOR 本地运行，零外传 | **推荐本地零样本适配器**（`cosyvoice`） |
| **Fish-Speech / OpenAudio（本地 HTTP API）** | **强**：支持多语种参考音零样本克隆，吞吐高 | 支持（MLX/MPS） | BYOR 本地运行，零外传 | **备选本地零样本适配器**（`fish-speech`） |
| **F5-TTS** | 中/英强，但日语原声驱动跨语种效果弱于前三者 | 支持 | BYOR | 暂不作为首批适配器（可按插件接口后续扩展） |
| **Edge TTS (`edge-tts`)** | 原生中/日/英高清晰度神经女声（不支持克隆原声优，但可按音调/语速逼近人设节奏） | 轻量纯 Python，几乎零本机占用 | 免版权试听，不涉及声优克隆 | **默认本地试听预览后端**（`edge-tts`） |
| **macOS `say`** | 原生离线中/日/英（`Tingting`/`Kyoko`/`Samantha`） | macOS 内置，零依赖 | 免版权离线 | **断网兜底试听后端**（`macos-say`） |
| **Deterministic Mock (`mock`)** | 纯 Python 波形合成（按角色/语种/情绪编码不同基频和包络） | 毫秒级，零外网零依赖 | 100% 原创无版权问题 | **CI 与自动化回归默认后端**（`mock`） |

### 选型决策汇总（单人多视角自审权衡）

- **采纳**：插件化 `TTSProvider` 抽象 + 6 个内建实现（`mock`、`macos-say`、`edge-tts`、`gpt-sovits`、`cosyvoice`、`fish-speech`）。本地零样本引擎通过标准 HTTP 接口对接用户本机服务，而非把重型 PyTorch/模型权重强绑进 `AiChan` 包，保证包体轻量（< 1 MB）、安装秒级完成、CI 100% 稳定。
- **否决**：将 GPT-SoVITS / CosyVoice 源码直接 vendoring 进本仓库（会导致依赖冲突、LICENSE 混杂与数 GB 环境膨胀）；否决仅依赖单一商业闭源付费 API（违背本地免费跑与隐私边界）。

## 3. 音频母带处理链设计（参考 `meow-ai-arena` 并升级）

所有后端产出的原始音频统一经过 `ffmpeg` 母带流水线：

1. **格式解码与统一采样率**：转为单声道 PCM（默认 `24000 Hz`，可配置 `44100 Hz`）。
2. **首尾静音裁剪**：`silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04:stop_periods=-1:stop_threshold=-45dB:stop_silence=0.12`，去掉首尾冗余空白同时保留自然句尾呼吸。
3. **EBU R128 响度归一化**：`loudnorm=I=-16:TP=-1.5:LRA=11`（对齐 `meow-ai-arena` 的 `-16 LUFS` 口径，确保跨角色、跨语种切换时音量平稳一致且绝不削波）。
4. **多格式原子导出**：先写入同目录 `.tmp.<pid>.<ext>`，完成后 `os.replace()` 原子替换目标文件；支持 `wav`、`mp3`（192 kbps）、`ogg`（Opus 96 kbps）。
5. **幂等缓存与校验清单**：以 `(character, lang, emotion, normalized_text, provider, provider_params, ref_sha256, mastering_params)` 计算 SHA-256 `cache_key`，结果与音频文件 SHA-256 一起写入 `manifest.json`。

## 4. 安全与合规设计

- **BYOR 路径隔离**：参考音校验器拒绝读取 Git 已追踪文件；`tools/repo/check_private.py` 拒绝任何音频/权重提交。
- **SSRF / 隐私防线**：本地 HTTP 适配器（`gpt-sovits` / `cosyvoice` / `fish-speech`）默认只允许 `127.0.0.1`、`localhost`、`::1`，防止错误配置将本地参考音或私人脚本发往公网；若用户确实部署在局域网 GPU 服务器，必须显式传 `--allow-remote`。
- **子进程安全**：调用 `ffmpeg`/`ffprobe`/`say` 全部使用参数列表（`shell=False`），严格校验文件路径与字符白名单，杜绝命令注入。

## 5. 拆单执行计划

| 单号 | 分支 | 风险等级 | 内容 |
| --- | --- | --- | --- |
| `#1` | `docs/01-governance-and-contract-neon` | 高风险（合规边界与契约） | 治理体系、CI 门禁脚本、PRD、人设与架构方案、`character-tts-v1` 契约九件套 |
| `#2` | `feat/02-tts-core-and-voicepacks-neon` | 高风险（接口、合规、音频算法） | `pyproject.toml`、`characters/`、`scripts/` 60 条三语台词、`src/aichan_tts/` 核心包与全套单元/契约/模拟 HTTP 测试 |
| `#3` | `ci/03-e2e-verification-and-release-prep-neon` | 普通 -> 预发门禁 | 本地端到端生成可试听三语语音包、FFmpeg 响度抽检、AC 验收填表、预发报告与最终全量门禁 |
