# 角色配音管线 v1：验收表 AC（Neon）

- 节点：`character-tts-v1`
- 关联需求：[PRD](../01-requirements/prd-neon.md)
- 说明：契约单建立表格，实现单与 E2E 验证完成后逐条填入实测结果；未验证项保持空白或标注「待验收」。

| AC | 要验证的内容 | 验证方式 | 关联单 | 结果 |
| --- | --- | --- | --- | --- |
| 1.1 | `list-characters` 正确列出 `claude`/`gemini`（启用）与 `chatgpt`（暂缓），含来源署名与 `source_ref_lang=ja` | 单元测试 + CLI 实测 | #2 | 待验证 |
| 1.2 | 注册表强校验署名：`claude`/`gemini` 归 `ai-chan-sheets`/ZipZipPipe，`chatgpt` 归 `meow-ai-arena`（小叶子XIYZ / 喵了个猫了个咪了个猫）且排除 `ai-chan-sheets` | 契约单元测试 | #2 | 待验证 |
| 1.3 | `enable_chatgpt_voice=false` 时合成 `chatgpt` 返回 `E_CHARACTER_DEFERRED` 且不产生文件 | 单元测试 + CLI 实测 | #2 | 待验证 |
| 2.1 | `scripts/packs/agent_events.yaml` 完整覆盖 10 事件 x 2 角色 x 3 语种 = 60 条唯一台词 | 契约单元测试 | #2 | 待验证 |
| 2.2 | `aichan-tts validate-scripts` 对全部台词与示例台本 0 报错通过 | CLI + 单元测试 | #2 | 待验证 |
| 2.3 | 台词体现角色人设差异，无空串或危险控制字符 | 人工审阅 + 单元测试 | #2 | 待验证 |
| 3.1 | `synth-line` 支持单句输入并产出经母带处理的音频文件 | 端到端测试 | #2, #3 | 待验证 |
| 3.2 | `build-pack` 支持自定义台本 YAML 与 `--characters`/`--langs`/`--events` 过滤 | 单元测试 + 端到端 | #2, #3 | 待验证 |
| 4.1 | `pronunciation_lexicon.yaml` 对 `zh`/`ja`/`en` 技术词读音替换生效 | 单元测试 | #2 | 待验证 |
| 4.2 | 文本归一化剥离控制字符并拒绝空串或 >500 字文本（`E_TEXT_INVALID`） | 单元测试 | #2 | 待验证 |
| 5.1 | `init-local-refs` 在被 `.gitignore` 忽略的 `refs_local/` 下创建目录与示例清单 | 单元测试 + 本地实测 | #2, #3 | 待验证 |
| 5.2 | `validate-refs` 校验存在性、非商用确认、`prompt_lang=ja`、3–15s 时长、>=16kHz、非静音、无削波 | 单元测试（真实 `ffmpeg` 合成样本） | #2 | 待验证 |
| 5.3 | 已追踪的参考音频被 `validate-refs` 报 `E_COMPLIANCE_TRACKED_REF`，且 `check_private.py` 拦截音视频/权重 | 安全/合规测试 | #1, #2 | 待验证 |
| 6.1 | `mock`、`macos-say`、`edge-tts` 免版权后端可正常工作 | 单元 + 本地 E2E | #2, #3 | 待验证 |
| 6.2 | `gpt-sovits`/`cosyvoice`/`fish-speech` 适配器正确传递 `ja` 参考音与 `zh`/`ja`/`en` 目标语种，且默认拦截非回环 URL（`E_REMOTE_ENDPOINT_BLOCKED`） | 本地 Mock HTTP 服务测试 | #2 | 待验证 |
| 6.3 | HTTP 适配器超时、非 200、损坏响应返回 `E_PROVIDER_ERROR` 且不残留坏文件 | 单元测试 | #2 | 待验证 |
| 7.1 | `ffmpeg` 母带裁剪静音并归一化到 `-16 LUFS` / `-1.5 dBTP`，支持 `wav`/`mp3`/`ogg` | E2E + `ffprobe`/响度实测 | #2, #3 | 待验证 |
| 7.2 | 音频与 `manifest.json` 原子写入，失败不残留临时或半截文件 | 单元测试 | #2 | 待验证 |
| 7.3 | `manifest.json` 含完整元信息、SHA-256、署名声明与幂等缓存跳过（`--force` 覆盖） | E2E 测试 | #2, #3 | 待验证 |
| 8.1 | `refiLLMe` 规范体系与节点九件套齐全、双语 README 对齐 | `check_docs.py` | #1, #3 | 待验证 |
| 8.2 | `check_private.py`、`check_docs.py`、`ruff check`、`pytest` 全绿 | 本地 CI 全跑 | #1, #2, #3 | 待验证 |
| 8.3 | 每单短分支合入、自审归档 `docs/04-reviews/`、交付预发报告且未擅自 `git push` | Git 历史与交付核对 | #1, #2, #3 | 待验证 |
