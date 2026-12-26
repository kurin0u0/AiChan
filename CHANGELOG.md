# Changelog · 更新记录

本文件按 [Agent 规则 4](docs/00-workflow/agent-workflow.md#规则-4开发节点按需求算) 记录每张单的用户可见与工程变更，格式参照 [refiLLMe](https://github.com/kurin0u0/refiLLMe/blob/main/CHANGELOG.md)。

## 未发布

- 新增：支持长篇朗读韵律编排（`pause_after_ms`、`rate_override`/`pitch_override`/`volume_override`、6 类叙事/命题/轻声独白情绪预设）、`--vocal-warmth` 暖声母带 EQ、`--stitch` 整轨防爆音拼接与段间相对动态增益保留；新增 `scripts/examples/charades_readme.yaml` 并完成实听多轮精修（#4，节点 character-tts-v1）
- 修复：扩展中文读音词典修复实听发现的 `比划`（`bǐ huā` -> `比画`）、`ADE` 粘连吞字与 `CharADEs` 读音问题（#4，节点 character-tts-v1）
- 验证：完成全量 60 条中/日/英三语配音文件（120 个 `wav`/`mp3`）本地生成、二次运行 60/60 幂等缓存命中、`-16 LUFS` 响度实测抽检、AC 验收填表与预发交付报告（#3，节点 character-tts-v1）
- 新增：实现 `aichan_tts` 核心包、角色注册表（Claude/Gemini 启用，ChatGPT 按 `meow-ai-arena` 署名预留且开关封禁）、60 条中/日/英 AI Agent 语音包、跨语种读音词典、BYOR 日语参考音校验、`ffmpeg` `-16 LUFS` 原子母带、6 类 TTS 后端与 22 项自动化测试（#2，节点 character-tts-v1）
- 修复：自审发现并修复 5 处隐患——`line_id`/`pack_id` 路径遍历校验、HTTP 302 跨主机重定向 SSRF 拦截、`ogg` 非标准采样率自动对齐 48 kHz、未知情绪显式报错、`pyproject.toml` SPDX 规范与削波测试样本（#2，节点 character-tts-v1）
- 新增：建立 `AiChan` 大厂级工程治理基线（`AGENTS.md`、`CONTRIBUTING.md`、协作流程、Issue/PR 模板、`check_private.py` 隐私与版权音频门禁、`check_docs.py` 文档校验）与 `character-tts-v1` 契约文档九件套（#1，节点 character-tts-v1）
