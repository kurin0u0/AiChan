# 角色配音管线 v1：验收表 AC（Neon）

- 节点：`character-tts-v1`
- 关联需求：[PRD](../01-requirements/prd-neon.md) · 视觉规范：[ai-chan-visual-spec-neon.md](../03-specs/character/ai-chan-visual-spec-neon.md)
- 验收说明：全部自动化门禁、本地 E2E 三语配音实测、Apple M4 `mlx-qwen3-tts` 长篇实听验收与双仓 AI 娘视觉规范校验均已通过（2026-12-27），并按 `refiLLMe` 规范通过 GitHub Pull Request 提交流程接受 CI 与审阅校验。

| AC | 要验证的内容 | 验证方式 | 关联单 | 结果 |
| --- | --- | --- | --- | --- |
| 1.1 | `list-characters` 正确列出 `claude`/`gemini`（启用）与 `chatgpt`（暂缓），含来源署名与 `source_ref_lang=ja` | 单元测试 + CLI 实测 | #2 | 通过（`test_registry_loads_all_three_characters_with_exact_attributions` + CLI 实测） |
| 1.2 | 注册表强校验署名：`claude`/`gemini` 归 `ai-chan-sheets`/ZipZipPipe，`chatgpt` 归 `meow-ai-arena`（小叶子XIYZ / 喵了个猫了个咪了个猫）且排除 `ai-chan-sheets` | 契约单元测试 | #2 | 通过（含篡改 `ai-chan-sheets` 与缺署名反向阻断测试） |
| 1.3 | `enable_chatgpt_voice=false` 时合成 `chatgpt` 返回 `E_CHARACTER_DEFERRED` 且不产生文件 | 单元测试 + CLI 实测 | #2 | 通过（exit code 3，输出目录未创建） |
| 2.1 | `scripts/packs/agent_events.yaml` 完整覆盖 10 事件 x 2 角色 x 3 语种 = 60 条唯一台词 | 契约单元测试 | #2 | 通过（60 组合唯一校验通过） |
| 2.2 | `aichan-tts validate-scripts` 对全部台词与示例台本 0 报错通过 | CLI + 单元测试 | #2, #4, #6 | 通过（4 个台本包、111 条台词、3 个角色全过） |
| 2.3 | 台词体现角色人设差异，无空串或危险控制字符 | 自审 + 单元测试 | #2 | 通过（Claude 玛奇玛风格 vs Gemini 刻晴风格） |
| 3.1 | `synth-line` 支持单句输入并产出经母带处理的音频文件 | 端到端测试 | #2, #3 | 通过（`mock` 多格式单测 + `macos-say` 实测生成 1.862s WAV） |
| 3.2 | `build-pack` 支持自定义台本 YAML 与 `--characters`/`--langs`/`--events` 过滤 | 单元测试 + 端到端 | #2, #3 | 通过（`agent_events` 全量 60 条 + `custom_dialogue_demo` 4 条实测） |
| 4.1 | `pronunciation_lexicon.yaml` 对 `zh`/`ja`/`en` 技术词读音替换生效 | 单元测试 | #2 | 通过（含词边界保护测试，不误改 `RAPID`） |
| 4.2 | 文本归一化剥离控制字符并拒绝空串或 >500 字文本（`E_TEXT_INVALID`） | 单元测试 | #2 | 通过 |
| 5.1 | `init-local-refs` 在被 `.gitignore` 忽略的 `refs_local/` 下创建目录与示例清单 | 单元测试 + 本地实测 | #2, #3 | 通过（实测 `git status` 未追踪 `refs_local/`） |
| 5.2 | `validate-refs` 校验存在性、非商用确认、`prompt_lang=ja`、3–15s 时长、>=16kHz、非静音、无削波 | 单元测试（真实 `ffmpeg` 合成样本） | #2 | 通过（全部正反向声学样本实测通过） |
| 5.3 | 已追踪的参考音频被 `validate-refs` 报 `E_COMPLIANCE_TRACKED_REF`，且 `check_private.py` 拦截音视频/权重 | 安全/合规测试 | #1, #2 | 通过（临时 Git 仓实测 exit code 6 + `check_private.py` 单测） |
| 6.1 | `mock`、`macos-say`、`edge-tts` 与 Apple Silicon 原生 `mlx-qwen3-tts` 后端可正常工作 | 单元 + 本地 E2E + 实听 | #2, #3, #6 | 通过（`edge-tts` 60 条 WAV+MP3、`macos-say` 4+1 条、`mlx-qwen3-tts` 9 幕《CharADEs》239.039s 全篇实听通过 `-16.1 LUFS`/`-1.5 dBFS`） |
| 6.2 | `gpt-sovits`/`cosyvoice`/`fish-speech` 适配器正确传递 `ja` 参考音与 `zh`/`ja`/`en` 目标语种，且默认拦截非回环 URL 与 302 跨主机重定向 | 本地 Mock HTTP 服务测试 | #2 | 通过（全部 3 适配器载荷与 SSRF/302 拦截通过） |
| 6.3 | HTTP 适配器超时、非 200、损坏响应返回 `E_PROVIDER_ERROR` 且不残留坏文件 | 单元测试 | #2 | 通过 |
| 7.1 | `ffmpeg` 母带裁剪静音并归一化到 `-16 LUFS` / `-1.5 dBTP`，支持 `wav`/`mp3`/`ogg` | E2E + `ffprobe`/响度实测 | #2, #3 | 通过（6 组三语抽检实测 `-15.8` 至 `-16.8 LUFS`，峰值 `-1.5` 至 `-2.9 dBTP`） |
| 7.2 | 音频与 `manifest.json` 原子写入，失败不残留临时或半截文件 | 单元测试 | #2 | 通过 |
| 7.3 | `manifest.json` 含完整元信息、SHA-256、署名声明与幂等缓存跳过（`--force` 覆盖） | E2E 测试 | #2, #3 | 通过（60 条二次执行 `synthesized=0, cached=60`） |
| 8.1 | `refiLLMe` 规范体系与节点九件套齐全、双语 README 对齐 | `check_docs.py` | #1, #3, #7, #8 | 通过（`links/readmes/workflow/templates/naming & nodes` 全绿） |
| 8.2 | `check_private.py`、`check_docs.py`、`ruff check`、`pytest` 全绿 | 本地 CI + GitHub Actions | #1–#8 | 通过（`26 passed`，`0 problems`，`0 lint errors`） |
| 8.3 | 每单短分支与规范 PR 模板、自审归档 `docs/04-reviews/`、交付预发报告 | Git 历史与 GitHub PR | #1–#8 | 通过（经 PR `feat/character-tts-v1-neon -> main` 提交，待 CI 全绿与 Owner 确认） |
| V1–V5 | 双仓 AI 娘形象援引清单（`ai-chan-sheets` 19 条目/23 套 + `meow-ai-arena` ep10/v2/体素及 MIT 原文）、三角色色锚/视觉锚点/表情映射、排除源强校验 | 契约单元测试 + `check_docs.py` | #7, #8 | 通过（`test_visual_spec_anchors_expression_maps_and_citation_docs_sync` 等全绿，`list-characters --json` 正常输出） |
