# 角色配音管线 v1：详细设计 LLD（Neon）

- 节点：`character-tts-v1`
- 说明：实现阶段若变更接口或核心数据结构，必须先更新本文件再改代码。

## 1. 错误体系（`errors.py`）

定义统一基础异常 `AiChanError(code: str, message: str, exit_code: int)`，所有 CLI 子命令捕获 `AiChanError` 后向 `stderr` 打印 `[<code>] <message>` 并以 `exit_code` 退出：

- `E_CHARACTER_NOT_FOUND` (2)
- `E_CHARACTER_DEFERRED` (3)
- `E_SCHEMA_INVALID` (4)
- `E_TEXT_INVALID` (5)
- `E_COMPLIANCE_TRACKED_REF` (6)
- `E_REF_AUDIO_INVALID` (7)
- `E_REMOTE_ENDPOINT_BLOCKED` (8)
- `E_PROVIDER_ERROR` (9)
- `E_MASTERING_FAILED` (10)

## 2. 核心数据结构（`schemas.py`）

- `VisualReference`: `repo`, `entry`, `original_author`, `attribution_text`, `license`, `excluded_sources: tuple[str, ...]`, `accent_color: str | None`, `canonical_anchors: tuple[str, ...]`, `expression_map: dict[str, str]`, `alternative_sources: tuple[str, ...]`
- `EmotionPreset`: `name`, `speed: float`, `instruct: str`, `ref_clip: str | None`, `edge_rate: str | None`, `edge_pitch: str | None`, `edge_volume: str | None`
- `CharacterProfile`: `id`, `display_name`, `model_family`, `status`, `enabled`, `feature_flag`, `visual_reference`, `archetype`, `source_ref_lang`, `supported_langs`, `default_emotion`, `base_speed`, `persona_summary`, `voice_design_persona`, `emotions`, `fallback_voices`
- `VoiceLine`: `id`, `event`, `character`, `lang`, `emotion`, `text`, `pause_after_ms: int = 350`, `rate_override: str | None = None`, `pitch_override: str | None = None`, `volume_override: str | None = None`, `instruct_override: str | None = None`
- `VoicePack`: `schema_version`, `pack_id`, `title`, `description`, `lines: tuple[VoiceLine, ...]`
- `ReferenceAudioEntry`: `character`, `emotion`, `audio_path`, `prompt_lang`, `prompt_text`, `non_commercial_ack`
- `MasteringConfig`: `target_lufs: float = -16.0`, `true_peak_db: float = -1.5`, `lra: float = 11.0`, `sample_rate: int = 24000`, `channels: int = 1`, `trim_silence: bool = True`, `vocal_warmth: bool = False`, `formats: tuple[str, ...] = ("wav",)`

## 3. 关键校验逻辑

### 3.1 角色合规门禁（`registry.py`）

1. 加载 `characters/*.yaml` 时逐项检查必填字段，并对可选视觉规范字段做格式与引用完整性校验（`accent_color` 匹配 `^#[0-9A-Fa-f]{6}$`，`expression_map` 所有键必须已声明于角色 `emotions` 中）；
2. 若 `id in {"claude", "gemini"}`：`visual_reference.repo` 必须含 `lmy414/ai-chan-sheets`，`original_author` 必须含 `ZipZipPipe`，`source_ref_lang` 必须为 `"ja"`；
3. 若 `id == "chatgpt"`：`visual_reference.repo` 必须含 `chen-006/meow-ai-arena`，`attribution_text` 必须同时包含 `小叶子XIYZ` 与 `喵了个猫了个咪了个猫`，且 `visual_reference.repo` 不得含 `ai-chan-sheets`；
4. `require_synthesizable(character_id, enable_chatgpt_voice=False)`：若角色 `status == "deferred"` 或 `not enabled`，且对应功能开关未开启，抛出 `AiChanError("E_CHARACTER_DEFERRED", ..., 3)`。

### 3.2 文本安全与跨语种读音归一化（`text_normalizer.py`）

1. 校验输入非空且 `len(text) <= 500`；检测非法控制字符（`ord(c) < 32` 或 `ord(c) == 127`）时拒绝或按规则清洗（原始数据含 NUL 等控制符直接报 `E_TEXT_INVALID`）；
2. 根据 `lang`（`zh` / `ja` / `en`）加载 `pronunciation_lexicon.yaml` 的词条，按边界安全正则（避免误伤英文长单词内部子串，如 `API` 不应误改 `RAPID`）替换为对应读音提示文本；
3. 返回 `(raw_text, normalized_text)`，两者同时记入 `manifest.json` 便于排查发音差异。

### 3.3 BYOR 日语参考音频校验（`reference_validator.py`）

1. 检查目标文件是否存在；
2. 执行 `git ls-files --error-unmatch <path>`（仅当所在目录位于 Git 仓库内）：若退出码为 0（说明已被 Git 追踪），立刻抛出 `E_COMPLIANCE_TRACKED_REF`；
3. 校验 `non_commercial_ack is True` 与 `prompt_lang == "ja"` 与非空 `prompt_text`；
4. 调用 `ffprobe -v error -show_entries stream=sample_rate,channels -show_entries format=duration -of json <path>` 获取时长与采样率，校验 `3.0 <= duration <= 15.0`、`sample_rate >= 16000`；
5. 调用 `ffmpeg -i <path> -af volumedetect -f null -` 解析 `mean_volume` 与 `max_volume`，要求 `mean_volume > -45.0 dB`（非纯静音）且 `max_volume < -0.05 dB`（避免满量程硬削波）；
6. 返回 `ValidatedReference`（含文件 SHA-256 与实测指标）。

## 4. TTS Provider 协议（`providers/`）

抽象基类 `TTSProvider`：
- `name: str`
- `requires_reference: bool`
- `synthesize(request: SynthesisRequest, output_raw_path: Path) -> ProviderMeta`

本地零样本适配器安全与请求规范：
- `ensure_safe_endpoint(url: str, allow_remote: bool)`：解析 `urlparse(url).hostname`，使用 `ipaddress.is_loopback` 与 `localhost` 校验，并通过自定义 `_SafeRedirectHandler` 拦截指向非回环地址的 HTTP 重定向，违规统一抛出 `E_REMOTE_ENDPOINT_BLOCKED`；
- **`gpt-sovits` (`POST /tts`)**：payload 包含 `text`, `text_lang` (`zh`/`ja`/`en`), `ref_audio_path`, `prompt_lang="ja"`, `prompt_text`, `speed_factor`, `media_type="wav"`；
- **`cosyvoice` (`POST /inference_cross_lingual` 或 `/inference_zero_shot`)**：multipart 上传或表单发送 `tts_text`, `prompt_text`, `prompt_lang="ja"`, `target_lang`, `instruct_text`, `prompt_wav`；
- **`fish-speech` (`POST /v1/tts`)**：JSON 载荷包含 `text`, `references=[{"audio": base64, "text": prompt_text}]`, `format="wav"`；
- **`mock`**：纯 Python `wave` 模块生成 24 kHz 16-bit PCM 谐波包络音频（根据角色与语种映射基频：`claude` 低沉温和 210–250 Hz，`gemini` 清亮明快 330–400 Hz，按文本长度动态确定 0.8–3.5s 时长，确保 `ffmpeg` 静音裁剪与 `-16 LUFS` 实测真实有效）；
- **`macos-say`**：调用 `/usr/bin/say -v <voice> -r <rate> -o <tmp.aiff> -- <text>` 再由 `ffmpeg` 转 WAV；
- **`edge-tts`**：异步调用 `edge_tts.Communicate(text, voice=..., rate=..., pitch=..., volume=...).save(tmp.mp3)`，随后送入统一 `ffmpeg` 母带链；
- **`mlx-qwen3-tts`**（Apple Silicon 原生 MLX，可选依赖 `[mlx]`）：基于上游 `mlx-audio`（Apache 2.0，零 PyTorch）进程内运行；在 `--mlx-mode auto` 下按是否提供本地 BYOR 参考音频自动路由：
  - 无参考音 -> `voice-design`（默认 `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`），拼接角色 `voice_design_persona` 与分镜 `instruct_override` / `emotion.instruct` 驱动富有戏剧张力的配音表演，全程无需任何受版权保护的参考音频；
  - 有校验通过的 BYOR 参考音 -> `voice-clone`（默认 `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit`），自动将参考音频经 `ffmpeg` 重采样为 24 kHz 单声道 `float32` 后执行跨语种克隆；
  - 进程级模型缓存避免重复加载，缓存键精确纳入模型 ID、模式、语种、导演指令或参考音 SHA-256 与采样温度。

## 5. 音频母带与原子交付（`mastering.py` & `pipeline.py`）

1. `ffmpeg` 滤镜链：
   - 启用 `trim_silence` 时：`silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04:stop_periods=-1:stop_threshold=-45dB:stop_silence=0.12,loudnorm=I=-16.0:TP=-1.5:LRA=11.0`
   - 若静音裁剪导致极短信号（< 0.15s）或裁剪异常，自动回退仅执行 `loudnorm`（防止误裁极短词如 `"OK."` / `「はい」`）；
2. 每种输出格式（`wav` / `mp3` / `ogg`）先写入 `<dest>.tmp.<pid>.<ext>`，成功后再 `os.replace()` 原子替换；导出 `ogg`（`libopus`）时若用户指定的采样率不在 `{8000, 12000, 16000, 24000, 48000}` 内，自动重采样至 `48000 Hz`；失败时 `finally` 清理临时文件；
3. `line_id` 与 `pack_id` 入口均强制匹配 `LINE_ID_RE` 防止路径遍历；显式传入未知情绪名直接抛出 `E_SCHEMA_INVALID`；
3. `manifest.json` 同样采用 `.tmp` + `os.replace()` 原子写入，并记录每条目的 `cache_key`：
   `sha256(json.dumps({"v": 1, "char": ..., "lang": ..., "emotion": ..., "norm_text": ..., "provider": ..., "speed": ..., "ref_sha256": ..., "mastering": ...}, sort_keys=True))`
4. 二次运行若现有 `manifest.json` 中对应条目的 `cache_key` 一致且全部输出文件存在、实际 SHA-256 吻合且未指定 `--force`，直接复用并标记 `cached: true`；
5. 长篇朗读拼接（`--stitch`）：按 `(character, lang)` 分组，给每段施加 `12ms` 淡入与 `15ms` 淡出防爆音，并按 `volume_override`/`edge_volume` 保留相对音量差（`gain_db`），再按 `pause_after_ms` 插入精确无损静音，整轨以宽动态范围（`LRA=14`）执行 `-16 LUFS` / `-1.5 dBTP` 归一化（启用 `--vocal-warmth` 时每段叠加 `75 Hz` 高通、`220 Hz +1.5 dB` 暖感与 `5.5 kHz -1.5 dB` 去齿音均衡），原子导出 `<pack_id>_full.<ext>` 并记入 `manifest.json` 的 `stitched_tracks`。
