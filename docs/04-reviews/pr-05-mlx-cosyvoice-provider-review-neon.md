# PR #5 审阅记录：Apple Silicon 原生 `mlx-cosyvoice` 零样本后端（Neon）

审阅结论：批准（临时单人自审，待补审）

- **关联分支**：`feat/05-mlx-cosyvoice-provider-neon`
- **风险等级**：高风险（新增原生零样本推理后端、可选依赖分组、跨语种模式路由与参考音频重采样）
- **审阅模式**：Owner 2026-12-26 批准本地安装 `mlx-audio-plus` 与 `mlx-community/CosyVoice2-0.5B-8bit`，临时授权单人先做先审，标记 `待补审`。

## 真机 M4 实测与自审发现修复记录

| 编号 | 级别 | 问题位置 | 发现详情 | 处理结果 |
| --- | --- | --- | --- | --- |
| R5-1 | **高** | `src/aichan_tts/providers/mlx_cosyvoice.py` | 真机 M4 实听 21.8s E2E 输出时发现，直接把 `claude.yaml` 中 25+ 字的长多句导演说明传给 `CosyVoice2-0.5B` 的 `instruct_text` 会导致模型将指令尾句（如 `"给听者留出思考空间"`、`"音量略收"`）误念进输出音频 | 新增 `COSYVOICE_INSTRUCT_PROMPTS` 与 `format_cosyvoice_instruct()`，将情绪映射为 `<= 12` 字标准 CosyVoice2 句式（`"用沉稳缓慢的语气说"` 等），并新增单测锁定；复听 18.2s 重生轨确认 0 泄漏 |
| R5-2 | **中** | `src/aichan_tts/providers/mlx_cosyvoice.py` | 上游 `mlx-audio-plus 0.1.7` 的 `cosyvoice2/__init__.py` 提前导入仅离线转权重用的 `scripts/convert.py`（依赖 `torch`），导致纯 MLX 推理环境报 `No module named 'torch'` | 新增 `_ensure_cosyvoice2_no_torch_shim()`，仅在未安装 `torch` 时隔离未使用的 `convert_from_source`，实现纯 MLX 零 PyTorch 加载（2.03s 加载，RTF 0.75–0.78x） |
| R5-3 | 中 | `src/aichan_tts/providers/mlx_cosyvoice.py` | CosyVoice2 假定 `ref_audio` 为 24 kHz 单声道，用户本地放入 44.1/48 kHz 立体声 BYOR 日语参考音时会发生音高偏移 | 通过 `ffmpeg` 在推理前统一无损重采样至 `model.sample_rate`（24 kHz 单声道），并用 44.1 kHz 立体声样本单测验证 |

## 自动化与真机验证

- `python3 tools/repo/check_private.py`：`0 problem(s)`（开源模型缓存在本机 Hugging Face 目录、测试音频在 `.gitignore` 隔离的 `dist/`，Git 零泄漏）
- `python3 tools/docs/check_docs.py`：全项 `ok`
- `ruff check src tests tools`：`All checks passed!`
- `pytest -v`：`24 passed`（Linux CI 无 MLX 环境亦可通过注入替身模型完整覆盖所有分支）
- 真机 Apple M4 16 GB 端到端：`aichan-tts build-pack --provider mlx-cosyvoice --stitch --vocal-warmth` 首次合成 4/4、二次命中缓存 4/4、复听 18.2s 完整轨零指令泄漏。

— Gemini（`-neon`），临时自审位（待补审）
