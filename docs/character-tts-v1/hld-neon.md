# 角色配音管线 v1：概要设计 HLD（Neon）

- 节点：`character-tts-v1`
- 技术方案背景：[tts-pipeline-proposal-neon.md](../02-design/architecture/tts-pipeline-proposal-neon.md)

## 1. 五层架构划分

| 层 | 模块 | 职责 | 严禁越界 |
| --- | --- | --- | --- |
| 1. 契约与注册层 | `schemas.py`, `registry.py` | 加载校验 `characters/*.yaml`、`scripts/**/*.yaml`、双仓视觉锚点/色锚/表情映射、读音词典、功能开关与版权署名 | 不碰网络、不调用子进程、不写输出音频 |
| 2. 文本与合规层 | `text_normalizer.py`, `reference_validator.py` | 跨语种读音替换、控制字符安全清洗、BYOR 日语参考音频音质与 Git 追踪校验 | 不修改原始参考音、不联网 |
| 3. 合成适配层 | `providers/*` | 统一 `TTSProvider` 抽象：`mock`、`macos-say`、`edge-tts`、Apple Silicon 原生 `mlx-qwen3-tts`（`VoiceDesign` / `Base` BYOR）与 `gpt-sovits`、`cosyvoice`、`fish-speech` HTTP 适配器 | 不写最终交付目录、不做响度母带 |
| 4. 音频母带层 | `mastering.py` | 基于 `ffmpeg`/`ffprobe` 的静音裁剪、`-16 LUFS` 归一化、暖声 EQ（`--vocal-warmth`）、长篇整轨防爆音拼接（`--stitch`）、多格式原子导出与元数据采集 | 不关心角色业务规则与网络协议 |
| 5. 编排与接口层 | `pipeline.py`, `cli.py` | 批量调度、SHA-256 幂等缓存、`manifest.json` 原子生成、命令行参数解析与错误码映射 | 不绕过注册表开关与合规校验 |

## 2. 数据流

```mermaid
flowchart LR
    C["characters/*.yaml<br/>+ lexicon"] --> R["Registry & Gate<br/>(署名 + ChatGPT 开关)"]
    S["scripts/*.yaml<br/>或单句文本"] --> N["TextNormalizer<br/>(三语读音 + 清洗)"]
    REF["refs_local/ (BYOR)<br/>日语原声参考"] -.->|仅本地零样本后端| V["ReferenceValidator<br/>(未追踪 + 3-15s + 能量)"]
    R --> P["Pipeline Orchestrator<br/>(SHA-256 幂等缓存)"]
    N --> P
    V -.-> P
    P --> T["TTSProvider<br/>mock / say / edge-tts / mlx-qwen3-tts /<br/>gpt-sovits / cosyvoice / fish-speech"]
    T -->|临时原始 WAV| M["AudioMastering<br/>ffmpeg 切静音 + -16 LUFS + 可选整轨拼接"]
    M -->|原子替换| D["dist/<pack>/<char>/<lang>/*.wav|mp3|ogg<br/>+ manifest.json"]
```

## 3. 外部边界

| 外部对象 | 接触方式 | 安全与合规控制 |
| --- | --- | --- |
| 本机 `ffmpeg` / `ffprobe` | `subprocess.run(..., shell=False)` | 固定参数列表，先写临时文件再原子替换 |
| 本地零样本服务（GPT-SoVITS / CosyVoice / Fish-Speech） | HTTP `urllib.request` | 默认仅允许回环地址（`127.0.0.1`/`localhost`/`::1`），显式超时与响应头/魔数校验 |
| `edge-tts`（可选试听） | 显式选择 `--provider edge-tts` 时调用 | 不上传本地参考音频，仅传公开台词文本 |
| 本机 `mlx-audio` / Hugging Face 缓存（可选 `[mlx]`） | 进程内 MLX 推理（仅显式 `--provider mlx-qwen3-tts` 时加载） | 仅在本机 `~/.cache/huggingface/hub/` 缓存 Apache 2.0 权重；`VoiceDesign` 模式零版权参考音依赖，`voice-clone` 模式本地 24 kHz 重采样不上传外网 |
| 本机 `refs_local/` | 只读检查与本地服务路径传递 | `.gitignore` + `check_private.py` + `git ls-files` 三重防泄漏 |
