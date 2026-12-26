# 角色配音管线 v1：测试设计 TDD（Neon）

- 节点：`character-tts-v1`
- 状态：契约基线（实现单完成后逐项回填运行结果）

## 1. 测试金字塔与策略

严格遵循测试先行原则，分五层验证，所有自动化测试在无外网、无版权音频、无 GPU 的标准 CI（Ubuntu + `ffmpeg`）与 Apple Silicon Mac 均可 100% 稳定通过：

| 层级 | 测试文件 | 覆盖风险 | 依赖 |
| --- | --- | --- | --- |
| 1. 契约与合规测试 | `tests/test_registry_and_scripts.py` | 角色 Schema、署名准确性、ChatGPT 暂缓封禁、60 条三语台词完整性、读音词典有效性 | 纯 Python |
| 2. 文本与安全测试 | `tests/test_text_normalizer.py` | 控制字符注入清理、超长文本拒绝、中/日/英技术词读音替换不破坏周边语义 | 纯 Python |
| 3. BYOR 参考音频校验测试 | `tests/test_reference_validator.py` | 时长越界（<3s / >15s）、纯静音、削波失真、低采样率、缺非商用确认、Git 追踪泄漏阻断 | `ffmpeg` + 临时 git 仓 |
| 4. Provider 与安全边界测试 | `tests/test_providers.py` | `mock` 确定性、SSRF 非回环阻断、`gpt-sovits`/`cosyvoice`/`fish-speech` HTTP 载荷与错误处理 | 本地 `http.server` |
| 5. 音频母带与端到端回归 | `tests/test_mastering_and_pipeline.py` | `ffmpeg` 静音裁剪、`-16 LUFS` / `-1.5 dBTP`、多格式导出、原子写、SHA-256 清单、幂等缓存命中与 `--force`、CLI 退出码 | `ffmpeg` / `ffprobe` |
| 6. 仓库治理门禁测试 | `tests/test_repo_hygiene.py` | `check_private.py` 对版权音频/权重/路径/邮箱/密钥的精确拦截能力 | 纯 Python |

## 2. 关键失败与边界用例清单

1. **ChatGPT 误合成防护**：`synth-line --character chatgpt` 与 `build-pack` 含 `chatgpt` 行，在默认环境下必须返回 `E_CHARACTER_DEFERRED`（exit code 3），且不写任何目标文件。
2. **来源混用防护**：篡改 `chatgpt.yaml` 引用 `ai-chan-sheets` 或缺少 `小叶子XIYZ` 署名时，加载器立即抛 `E_SCHEMA_INVALID`。
3. **BYOR Git 追踪泄漏防护**：在临时 Git 仓库中 `git add` 一个合成测试 `.wav` 作为参考音，`validate-refs` 必须抛出 `E_COMPLIANCE_TRACKED_REF`（exit code 6）。
4. **SSRF / 隐私外泄防护**：将 `gpt-sovits` URL 设为 `https://example.com:9880` 且不传 `--allow-remote`，必须在发包前拒绝并抛出 `E_REMOTE_ENDPOINT_BLOCKED`（exit code 8）。
5. **静音与削波参考音防护**：用 `ffmpeg` 动态生成 5s 纯静音 WAV 与 5s 0 dBFS 方波削波 WAV，校验器分别精准报错。
6. **幂等缓存与原子写入**：二次运行相同 `build-pack` 全部命中 `cached: true` 且不调用 provider；修改单句文本后仅重新合成该句；`--force` 强制全量重合成；母带异常时目标文件不存在且无残留 `.tmp.*`。

## 3. 运行记录

- 契约单 `#1`：已通过 `check_private.py`（`0 problem(s)`）、`check_docs.py`（全项 `ok`）与 `ruff check tools`（`All checks passed!`）。
- 实现单 `#2`：已通过 `ruff check src tests tools`（`All checks passed!`）与 `pytest -v`（`22 passed`，覆盖角色署名、ChatGPT 暂缓封禁、60 条三语台词、读音词典、BYOR Git 追踪与削波校验、本地 HTTP 零样本适配器、SSRF 302 重定向阻断、路径遍历阻断与 FFmpeg 多格式母带/幂等缓存）。
- E2E 单 `#3`：已完成本地全量三语语音包实测——`edge-tts` 生成 60 条（120 个 `wav`/`mp3` 文件）+ 二次执行 60/60 命中 SHA-256 缓存；`macos-say` 离线生成 4 条自定义对话 + 1 条 `synth-line` 冒烟；`ffmpeg ebur128` 抽检 6 条三语样本响度 `-15.8` 至 `-16.8 LUFS`、真峰值 `-1.5` 至 `-2.9 dBTP`；`git status` 确认 `dist/` 与 `refs_local/` 零泄漏。
- 迭代单 `#4`：新增 `test_longform_charades_narration_stitch_and_warmth_eq`（`23 passed`）；完成 `CharADEs README` 38 段全篇配音实听与动态响度优化（全轨 `256.9s`、`-16.1 LUFS`、`-1.5 dBTP`、`LRA 3.5 LU`，二次重拼 `34/38` 命中缓存）。
- 迭代单 `#5`：新增 `test_mlx_cosyvoice_provider_mode_routing_resampling_and_errors`（`24 passed`）；在 Apple M4 实机验证 `mlx-community/CosyVoice2-0.5B-8bit` 纯 MLX 零 PyTorch 加载（2.03s）与 RTF 0.75–0.78x 三语跨语种推理，复听修复长指令泄漏并确认 `aichan-tts --provider mlx-cosyvoice --stitch` 端到端通过（已于 `#6` 按 ADR 0006 替代）。
- 迭代单 `#6`：以 `test_mlx_qwen3_tts_provider_voice_design_clone_and_errors` 替换旧测试（`24 passed`），覆盖 `mlx-qwen3-tts` 的 `auto`/`voice-design`/`voice-clone` 路由、`voice_design_persona` + `instruct_override` 组合、24 kHz 重采样与缺失参考音拦截；在 Apple M4 实机运行 `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`（RTF 0.70–0.89x）合成 9 幕《CharADEs》全篇朗读，实听定位并修复 `scene_01_opening` 尾音呼气杂音与音色落差，复听验证全轨 `239.039s`（`-16.1 LUFS`、`-1.5 dBFS`、`8/9` 缓存命中）零杂音、高表现力通过。
- 迭代单 `#7`：新增 `test_visual_spec_anchors_expression_maps_and_citation_docs_sync` 与 `test_invalid_visual_accent_color_and_unknown_expression_emotion_are_rejected`（`26 passed`），验证三角色色锚、视觉锚点、情绪-表情全覆盖映射、非法色锚/未知情绪键拒绝，以及四处援引/规范文件对 `lmy414/ai-chan-sheets` 与 `chen-006/meow-ai-arena` 链接及逐字署名的严格同步。
