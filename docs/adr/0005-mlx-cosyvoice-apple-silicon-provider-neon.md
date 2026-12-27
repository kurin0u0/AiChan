# ADR 0005：接入 Apple Silicon 原生 MLX CosyVoice 零样本后端

- 状态：已替代（2026-12-26，已由 [ADR 0006](0006-mlx-qwen3-tts-expressive-engine-neon.md) 替代并按 Owner 决定清理旧模型与 `mlx-cosyvoice` 代码）
- 节点：`character-tts-v1`

## 背景

在 Apple M4（16 GB 统一内存）本机部署传统 PyTorch/CUDA 架构的零样本 TTS 服务需要维护独立 WebUI 进程和沉重依赖。实测表明 Hugging Face `mlx-community/CosyVoice2-0.5B-8bit`（约 957 MB）通过 `mlx-audio-plus` 可在 M4 上零 PyTorch 纯 MLX 运行，加载仅需约 2 秒、推理速度达 RTF 0.75–0.78x（快于实时），并原生支持日语参考音频驱动中/日/英三语合成与情绪指令控制。

## 选项

1. **仅保留 HTTP 适配器（要求用户另行启动外部服务）**：配置链路较长，单机开箱体验弱。
2. **新增进程内可选插件 `mlx-cosyvoice`（依赖放入可选分组 `pip install -e ".[mlx]"`）**：CI（Linux Ubuntu）零影响，macOS Apple Silicon 用户一条命令即可直连本地 BYOR 日语参考音频跑零样本合成。

## 决定

选 **2**。默认模型为 `mlx-community/CosyVoice2-0.5B-8bit`（亦可通过 `--model` 切换 `4bit`/`fp16` 或 `mlx-community/Fun-CosyVoice3-0.5B-2512-8bit`）。默认路由策略 `--mlx-mode auto` 依据实听结果配置：
- `ja -> ja`（同语种）：`zero-shot`（传 `ref_audio` + `ref_text`）；
- `ja -> zh`（跨语种中文且具备情绪指令）：`instruct`（传 `ref_audio` + `instruct_text`）；
- `ja -> en`（跨语种英语或无指令）：`cross-lingual`（传 `ref_audio`）。

## 后果

- 零样本模型权重仅缓存在本机 `~/.cache/huggingface/hub/`，绝不提交进 Git；
- 任意采样率的本地 BYOR 参考音频均在推理前重采样至 24 kHz 单声道，防止音高偏移；
- 未安装 `mlx-audio-plus` 的环境（如 Linux CI）导入包不受影响，仅在显式选用 `--provider mlx-cosyvoice` 时给出清晰安装提示；单元测试通过注入替身模型完整覆盖路由、重采样与缓存键逻辑。
