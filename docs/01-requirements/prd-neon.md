# AiChan：PRD、User Story 和验收标准（Neon）

- 版本：v1.0（2026-12-26 定稿，基于 Owner 需求与四项关键决策）
- 关联节点：[character-tts-v1](../character-tts-v1/spec-neon.md)
- 返回：[README.zh-CN.md](../../README.zh-CN.md)

## 1. 背景与问题

开发者在日常使用多 AI 编码助手（Claude、Gemini、ChatGPT）以及制作 AI 娘二创/演示视频（如 `meow-ai-arena` 风格）时，面临三个痛点：

1. **缺乏统一的角色语音资产与配音管线**：不同工具的提示音割裂，手工逐句跑 TTS 再用软件修静音、调响度极其耗时，且技术词（`API`、`PR`、`Token`、`GitHub`）在中/日/英混读时经常读错。
2. **角色人设与声线缺乏规范化管理**：Claude 娘、Gemini 娘的人设与视觉参考分散，缺乏可复用的台词风格、情绪参数与读音规则，且跨语种（日语原声优参考驱动中/日/英三语合成）的参数配置缺少工程化约束。
3. **公开开源仓库的版权合规风险极高**：直接把动画/游戏提取音轨或声优克隆权重提交进公开 Git 仓库会触犯著作权与声音权益红线，也缺少针对第三方画师署名的自动化核对。

## 2. 产品目标与成功指标

| 目标 | v1 可验证指标 |
| --- | --- |
| 通用管线 + 内置语音包双模式 | 既能对任意自定义 `zh`/`ja`/`en` 台本批量合成配音，又开箱即用内置 60 条 AI Agent 生命周期三语台词（10 事件 x 2 启用角色 x 3 语种） |
| 跨语种声线架构就绪 | 完整支持“日语原声参考（`prompt_lang=ja`）→ `zh`/`ja`/`en` 跨语种合成”的本地零样本 HTTP 适配器（GPT-SoVITS / CosyVoice 2 / Fish-Speech），同时提供免版权的 `edge-tts`、`macos-say` 与 CI `mock` 后端 |
| 广播级一致性交付 | 输出音频 100% 经过 `ffmpeg` 静音裁剪与 `-16 LUFS` / `-1.5 dBTP` 归一化、原子写入，并附带完整 SHA-256 `manifest.json` |
| 大厂级公开仓库零侵权泄漏 | `check_private.py` 100% 拦截音频/权重/隐私文件入库；ChatGPT 语音由功能开关默认封禁；第三方画师署名 100% 完整准确 |

### 明确不做的事（v1 Non-Goals）

- **不收录或分发受版权保护的原作音频、声优干声或克隆权重**：所有个人非商用参考音必须留在本机 `.gitignore` 隔离的 `refs_local/` 目录。
- **暂不制作 ChatGPT 配音与台词合成**：仅在角色注册表中登记其视觉/人设参考来源（`chen-006/meow-ai-arena#署名与致谢`，绝不用 `ai-chan-sheets`），声线标记为 `deferred` 且 `enabled: false`。
- **不做重型模型权重自动下载器或在线收费 SaaS 托管**：不替用户静默下载数 GB 模型权重，也不要求付费商业 API Key 才能跑通本地测试与试听。
- **不替代第三方 IDE Hook 运行时**：只输出标准化的语音文件目录与 `manifest.json` 索引，方便 Claude Code / Antigravity / `refiLLMe` 直接按事件 ID 播放。

## 3. 角色范围与合规署名矩阵

| 角色 ID | 展示名 | 状态 | 视觉与人设参考来源 | 声线原型（日语原声参考 -> 中/日/英） |
| --- | --- | --- | --- | --- |
| `claude` | Claude 娘 | 已启用 | [lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) `#11`（原作者 ZipZipPipe，非商用署名） | 《电锯人》玛奇玛（日配声线原型：低沉平稳、柔和从容、暗藏掌控感） |
| `gemini` | Gemini 娘 | 已启用 | [lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) `#10`（原作者 ZipZipPipe，非商用署名） | 《原神》刻晴（日配声线原型：清亮干脆、效率果断、略带猫系傲娇小得意） |
| `chatgpt` | GPT 娘 | **暂缓关闭** | [chen-006/meow-ai-arena](https://github.com/chen-006/meow-ai-arena#%E7%BD%B2%E5%90%8D%E4%B8%8E%E8%87%B4%E8%B0%A2)（角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫，MIT；不用 `ai-chan-sheets`） | 暂未确定（`enabled: false`，功能开关 `enable_chatgpt_voice=false`） |

## 4. User Story 与验收标准（AC）

### US-1 角色注册表与暂缓开关隔离

作为项目维护者，我希望角色人设、署名、声线原型和启用状态都通过统一 Schema 管理，并严格阻止暂缓中的 ChatGPT 被误合成。

- **AC 1.1**：`aichan-tts list-characters` 正确展示 `claude`、`gemini`（均启用）与 `chatgpt`（暂缓关闭）的来源署名、视觉参考链接与原声优参考语种（`ja`）。
- **AC 1.2**：角色注册表校验强制要求 `claude`/`gemini` 指向 `ai-chan-sheets` / `ZipZipPipe`，`chatgpt` 指向 `meow-ai-arena` 并包含完整署名“角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫”，且严禁引用 `ai-chan-sheets`。
- **AC 1.3**：当功能开关 `AICHAN_ENABLE_CHATGPT_VOICE` 未显式启用时，任何合成 `chatgpt` 语音的请求都必须被拒绝，返回结构化错误码 `E_CHARACTER_DEFERRED`，不生成音频文件。

### US-2 内置三语 AI Agent 语音包

作为同时使用中/日/英开发环境的工程师，我需要一套贴合 Claude（玛奇玛风）和 Gemini（刻晴风）人设的 AI Agent 事件语音包，开箱即可用于任务完成、额度耗尽、审批提醒等场景。

- **AC 2.1**：内置语音包 `scripts/packs/agent_events.yaml` 完整覆盖 10 个核心事件（`greeting`、`task_started`、`task_complete`、`approval_needed`、`quota_exhausted`、`quota_resumed`、`error`、`review_passed`、`idle_reminder`、`goodbye`）x 2 位启用角色 x 3 种语种（`zh`/`ja`/`en`），共 60 条唯一台词。
- **AC 2.2**：每条台词包含合法 `id`、`event`、`character`、`lang`、`emotion`、`text`，通过 `aichan-tts validate-scripts` 零报错校验。
- **AC 2.3**：所有台词体现鲜明人设区分（Claude 从容克制温柔掌控，Gemini 干脆利落高效带点小得意），无空文本或非法控制字符。

### US-3 通用自定义台本批量与单句配音

作为二创作者或工具开发者，我希望输入自定义台本 YAML 或单句命令行参数，即可按角色与情绪生成配音文件。

- **AC 3.1**：`aichan-tts synth-line --character claude --lang zh --text "..." --provider ...` 支持单句快速生成并输出经母带处理的音频文件。
- **AC 3.2**：`aichan-tts build-pack --pack <yaml>` 支持自定义多角色、多语种台本（附带示例 `scripts/examples/custom_dialogue.yaml`），并支持按 `--characters`、`--langs`、`--events` 精确过滤。

### US-4 跨语种读音词典与文本安全归一化

作为开发者，我希望中/日台词中夹杂的英文技术词（如 `API`、`PR`、`CI`、`Token`、`GitHub`、`refiLLMe`）按统一规则读准，同时防止异常控制字符破坏 TTS 请求。

- **AC 4.1**：`characters/pronunciation_lexicon.yaml` 定义中/日/英技术词读音映射，归一化器按语种生效并支持关闭或覆盖。
- **AC 4.2**：文本归一化器剥离不可见控制字符、超长文本（> 500 字符）报错拒绝（`E_TEXT_INVALID`），保证传给子进程与 HTTP 适配器的文本安全可控。

### US-5 BYOR 本地日语参考音频合规校验

作为在本地使用零样本克隆的用户，我希望工具能自动创建并校验我的本地日语参考音频目录，确保音频质量和公开仓库零泄漏。

- **AC 5.1**：`aichan-tts init-local-refs` 生成被 `.gitignore` 忽略的 `refs_local/` 目录结构、说明文档与 `refs_manifest.example.yaml`。
- **AC 5.2**：`aichan-tts validate-refs` 校验参考音频未被 Git 追踪、文件存在、采样率 >= 16 kHz、时长在 3.0–15.0 秒范围内、非纯静音、无严重削波（peak < 0.0 dBFS），且具备日语 `prompt_text` 与 `non_commercial_ack: true`。
- **AC 5.3**：若检测到参考音文件被 Git 追踪，立即以 `E_COMPLIANCE_TRACKED_REF` 失败；同时 `tools/repo/check_private.py` 在 CI 中拦截任何音频或模型权重文件入库。

### US-6 可插拔 TTS 后端（跨语种零样本 + 免版权试听/CI）

作为开发者，我希望一套管线能无缝切换多种后端：本地零样本克隆用日语参考音出三语成品，无本地显卡服务时用免版权后端试听，CI 用零外网确定性后端回归。

- **AC 6.1**：支持 `mock`（离线确定性 WAV 合成）、`macos-say`（macOS 系统免版权离线声音）、`edge-tts`（免版权三语神经试听）三种无需参考音的后端。
- **AC 6.2**：提供 `gpt-sovits`、`cosyvoice`、`fish-speech` 三个本地跨语种零样本 HTTP 适配器，显式传递日语参考音（`prompt_lang=ja`）与目标语种（`zh`/`ja`/`en`），并具备回环地址安全校验（默认仅允许 `127.0.0.1`/`localhost`，非本机需显式 `--allow-remote`）。
- **AC 6.3**：HTTP 适配器对超时、非 200 状态码、无效音频响应体均返回结构化错误，不遗留损坏文件。

### US-7 广播级音频母带与确定性清单

作为最终语音包使用者，我希望所有生成的配音文件音量统一、首尾干净、支持多格式输出，并具备幂等缓存与校验清单。

- **AC 7.1**：`ffmpeg` 母带链自动裁剪首尾静音，执行 EBU R128 响度归一化至 `-16 LUFS`（目标容差内）、真峰值上限 `-1.5 dBTP`，统一采样率（默认 24 kHz mono），支持导出 `wav`、`mp3`、`ogg`。
- **AC 7.2**：所有音频与 `manifest.json` 均通过同目录临时文件写入后原子替换，中断不会留下半截损坏文件。
- **AC 7.3**：输出目录生成 `manifest.json`，记录每个条目的路径、字符文本、角色、语种、情绪、后端、时长、采样率、SHA-256、版权署名声明与幂等缓存键；二次执行相同参数时命中缓存自动跳过（`--force` 可强制重生成）。

### US-8 大厂工程治理与自动化合规检查

作为仓库 Owner，我希望本项目像大厂规范团队一样运作，拥有完整 Spec、合规门禁、自审归档与可复现 CI。

- **AC 8.1**：完整落地 `refiLLMe` 规范体系（五条硬规则、节点九件套、中英文同步 README、Issue/PR 模板、CI 工作流、`CHANGELOG.md`）。
- **AC 8.2**：`python3 tools/repo/check_private.py`、`python3 tools/docs/check_docs.py`、`ruff check` 与 `pytest` 全部 0 报错通过。
- **AC 8.3**：每张单均按短分支合入并在 `docs/04-reviews/` 留下完整自审记录（含发现的问题与修复验证），首次发布前交付预发报告并等待 Owner 验收后才推送远端。
