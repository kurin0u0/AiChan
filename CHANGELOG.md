# Changelog · 更新记录

本文件按 [Agent 规则 4](docs/00-workflow/agent-workflow.md#规则-4开发节点按需求算) 记录每张单的用户可见与工程变更，格式参照 [refiLLMe](https://github.com/kurin0u0/refiLLMe/blob/main/CHANGELOG.md)。

## 未发布

- 完善：对照 `refiLLMe` Spec 规范与 PR #19 版权实践，补齐 `character-tts-v1` 节点 `spec`/`hld`/`ac` 文档同步，在 `characters/LICENSE.md` 与 `THIRD_PARTY_NOTICES.md` 补全 ZipZipPipe 原始二创声明链接、`meow-ai-arena` MIT 许可全文及品牌发饰免责声明，并升级 `pyproject.toml` `setuptools>=77.0` 保障 CI PEP 639 兼容（#8，节点 character-tts-v1）
- 新增：编写独立 AI 娘形象第三方援引清单（`docs/03-specs/character/ai-chan-visual-citations-neon.md`）与视觉引用规范 Spec（`docs/03-specs/character/ai-chan-visual-spec-neon.md`），系统覆盖 `lmy414/ai-chan-sheets`（19 条目 / 23 套设定板）与 `chen-006/meow-ai-arena`（第 10 集立绘/差分/体素与第 11–15 集正式形象 v2 / GPT-6.3）；扩展 `VisualReference` Schema（`accent_color`、`canonical_anchors`、`expression_map`、`alternative_sources`）、CLI `list-characters --json` 输出与三角色 YAML 配置，新增 2 项契约单测保障视觉规格与双仓署名同步（#7，节点 character-tts-v1）
- 变更：以基于上游 `mlx-audio` 的 Apple Silicon 原生 `mlx-qwen3-tts` 后端替换 `mlx-cosyvoice`（移除 `mlx-cosyvoice` 代码、`mlx-audio-plus` 与 PyTorch shim，支持 `Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` 零版权参考音高表现力演绎与 `Qwen3-TTS-12Hz-1.7B-Base-8bit` BYOR 零样本克隆），新增角色 `voice_design_persona`、分镜 `instruct_override` 与 ADR 0006（#6，节点 character-tts-v1）
- 新增：面向高表现力配音重编 9 幕《CharADEs》宣言台本 `scripts/examples/charades_readme_dramatic.yaml`，经 Apple M4 真机全篇实听与首幕杂音/音色复修后产出 `-16.1 LUFS` / `-1.5 dBTP` 整轨配音，并清理旧 `CosyVoice2` 缓存与平淡试听产物（#6，节点 character-tts-v1）
- 新增：接入 Apple Silicon 原生零样本跨语种后端 `mlx-cosyvoice`（基于 `mlx-audio-plus` + `mlx-community/CosyVoice2-0.5B-8bit`，零 PyTorch 加载、自动 24 kHz 参考音重采样、`auto` 跨语种/情绪指令路由与进程级模型缓存），新增 `--model` / `--mlx-mode` 参数、可选依赖 `[mlx]` 与 ADR 0005（#5，节点 character-tts-v1）
- 修复：实听拦截并修复 `CosyVoice2-0.5B` 接收长多句导演说明时将指令尾句念进语音的泄漏缺陷，引入简短防泄漏指令标准化表并补齐回归单测（#5，节点 character-tts-v1）
- 新增：支持长篇朗读韵律编排（`pause_after_ms`、`rate_override`/`pitch_override`/`volume_override`、6 类叙事/命题/轻声独白情绪预设）、`--vocal-warmth` 暖声母带 EQ、`--stitch` 整轨防爆音拼接与段间相对动态增益保留；新增 `scripts/examples/charades_readme.yaml` 并完成实听多轮精修（#4，节点 character-tts-v1）
- 修复：扩展中文读音词典修复实听发现的 `比划`（`bǐ huā` -> `比画`）、`ADE` 粘连吞字与 `CharADEs` 读音问题（#4，节点 character-tts-v1）
- 验证：完成全量 60 条中/日/英三语配音文件（120 个 `wav`/`mp3`）本地生成、二次运行 60/60 幂等缓存命中、`-16 LUFS` 响度实测抽检、AC 验收填表与预发交付报告（#3，节点 character-tts-v1）
- 新增：实现 `aichan_tts` 核心包、角色注册表（Claude/Gemini 启用，ChatGPT 按 `meow-ai-arena` 署名预留且开关封禁）、60 条中/日/英 AI Agent 语音包、跨语种读音词典、BYOR 日语参考音校验、`ffmpeg` `-16 LUFS` 原子母带、6 类 TTS 后端与 22 项自动化测试（#2，节点 character-tts-v1）
- 修复：自审发现并修复 5 处隐患——`line_id`/`pack_id` 路径遍历校验、HTTP 302 跨主机重定向 SSRF 拦截、`ogg` 非标准采样率自动对齐 48 kHz、未知情绪显式报错、`pyproject.toml` SPDX 规范与削波测试样本（#2，节点 character-tts-v1）
- 新增：建立 `AiChan` 大厂级工程治理基线（`AGENTS.md`、`CONTRIBUTING.md`、协作流程、Issue/PR 模板、`check_private.py` 隐私与版权音频门禁、`check_docs.py` 文档校验）与 `character-tts-v1` 契约文档九件套（#1，节点 character-tts-v1）
