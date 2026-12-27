# AiChan

**面向 Claude 娘与 Gemini 娘的角色 TTS 配音管线与 AI Agent 语音包。**

[English](README.md) · 简体中文

AiChan 是一个合规优先的开源角色 TTS 配音工具与中/日/英三语（`zh` / `ja` / `en`）AI Agent 语音包构建系统。既支持按自定义台本批量合成角色配音，也内置覆盖任务完成、额度耗尽、等待审批、构建报错等高频场景的 AI Agent 事件语音包，并统一通过 `ffmpeg` 进行 `-16 LUFS` 广播级响度母带处理与 SHA-256 清单校验。

> [!IMPORTANT]
> **公开仓库版权合规边界（BYOR）：** 本仓库仅包含代码、规范文档、角色人设配置、原创三语台词、音频母带管线与免版权试听/测试后端，**绝不收录或分发**任何受版权保护的动画/游戏原声、声优干声或语音克隆权重。个人非商用场景下使用日语参考音频进行零样本跨语种合成时，请将本地音频放入受 `.gitignore` 严格隔离的 `refs_local/` 目录。

## 角色与人设对照

| 角色 | 状态 | 形象与人设参考 | 声线原型（日语原声优 -> 中/日/英跨语种） |
| --- | --- | --- | --- |
| **Claude（Claude 娘）** | 已启用 | [ai-chan-sheets #11](https://github.com/lmy414/ai-chan-sheets)（ZipZipPipe，署名非商用） | 玛奇玛（《电锯人》，日配声线原型：低沉平稳、柔和从容、自带掌控感） |
| **Gemini（Gemini 娘）** | 已启用 | [ai-chan-sheets #10](https://github.com/lmy414/ai-chan-sheets)（ZipZipPipe，署名非商用） | 刻晴（《原神》，日配声线原型：清亮干脆、效率果断、略带猫系小得意） |
| **ChatGPT（GPT 娘）** | 暂缓（`enabled: false`） | [meow-ai-arena](https://github.com/chen-006/meow-ai-arena#%E7%BD%B2%E5%90%8D%E4%B8%8E%E8%87%B4%E8%B0%A2)（小叶子XIYZ / 喵了个猫了个咪了个猫，MIT；不用 `ai-chan-sheets`） | 待定——由功能开关 `enable_chatgpt_voice=false` 严格关闭 |

## 它会做什么

- **通用角色 TTS 配音管线：** 支持按角色人设、情绪标签与技术词读音表（`API`、`PR`、`Token`、`GitHub`、`refiLLMe` 等）批量合成中、日、英三语自定义台本。
- **内置 AI Agent 三语语音包：** 预置 60 条贴合人设的事件台词（10 类 Agent 生命周期事件 x 2 位启用角色 x 3 种语言），输出结构化 `manifest.json`，可直接对接 IDE Hook 或陪伴工具。
- **Apple Silicon 原生高表现力 MLX 与跨语种适配：** 内置基于 `mlx-audio` 的进程内 `mlx-qwen3-tts`（`Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` 无需任何版权参考音即可实现富有呼吸感与戏剧张力的演绎，`Qwen3-TTS-12Hz-1.7B-Base-8bit` 支持本地 BYOR 零样本克隆；零 PyTorch，M4 推理快于实时），同时保留本地 `GPT-SoVITS`、`CosyVoice 2`、`Fish-Speech` HTTP 适配器与免版权 `edge-tts`、`macos-say`、`mock` 后端。
- **统一音频母带与确定性交付：** 基于 `ffmpeg` 自动切首尾静音、执行 EBU R128 响度归一化（`-16 LUFS`、`-1.5 dBTP`）、导出 `wav`/`mp3`/`ogg`，原子写入并按 SHA-256 幂等缓存。
- **大厂级合规门禁：** 自动化拦截隐私、密钥与版权音频/权重泄漏（`check_private.py`），校验双语 README、文档链接与规范一致性（`check_docs.py`）。

## 它不会做什么

- **不分发受版权保护的音频与权重：** 仓库与 Release 均不含动画/游戏拆包音频、声优数据集或克隆模型权重文件。
- **暂不合成 ChatGPT 语音：** 在 Owner 选定声线前，ChatGPT 语音保持关闭，请求合成时返回明确的 `E_CHARACTER_DEFERRED` 错误码。
- **不静默上传隐私数据：** 本地零样本适配器默认仅连接本机回环地址，不会在未显式选择云端后端时上传台本或参考音频。

## 快速开始

本版本实现归档在节点 [character-tts-v1](docs/character-tts-v1/spec-neon.md)。在本地虚拟环境安装后即可使用：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 运行合规、文档与台本校验
python3 tools/repo/check_private.py
python3 tools/docs/check_docs.py
aichan-tts validate-scripts

# 使用免版权后端生成中/日/英三语试听语音包
aichan-tts build-pack --pack scripts/packs/agent_events.yaml --provider edge-tts --formats wav,mp3

# 使用 Apple Silicon 原生 MLX Qwen3-TTS VoiceDesign 演绎长篇旁白（零版权参考音依赖）
pip install -e ".[mlx]"
aichan-tts build-pack --pack scripts/examples/charades_readme_dramatic.yaml --provider mlx-qwen3-tts --formats wav,mp3 --stitch

# 或初始化本地 BYOR 目录，放入个人非商用日语参考音频后启用 Qwen3-TTS Base 零样本克隆
aichan-tts init-local-refs
aichan-tts validate-refs --manifest refs_local/refs_manifest.yaml
aichan-tts build-pack --pack scripts/examples/charades_readme_dramatic.yaml --provider mlx-qwen3-tts --mlx-mode voice-clone --refs-manifest refs_local/refs_manifest.yaml --formats wav,mp3 --stitch
```

## 进度

- [x] **治理基线与契约规范：** 建立对齐 `refiLLMe` 的协作流程、隐私/版权门禁、PRD、人设声音设计与 `character-tts-v1` 节点九件套。
- [x] **核心管线与三语语音包：** 实现角色注册表、60 条三语 Agent 台词、读音词典、BYOR 参考音校验、`ffmpeg` 母带链与可插拔 TTS 后端。
- [x] **本地端到端验收与预发准备：** 跑通自动化测试，本地合成可试听三语配音文件，补齐 AC 验收结果与预发报告。
- [ ] **ChatGPT 声线扩展（后续）：** 待选定声线后通过 `enable_chatgpt_voice` 开关接入并补充三语台本。

## 文档与工程规范

- [AI 娘形象与视觉引用规范 Spec](docs/03-specs/character/ai-chan-visual-spec-neon.md) 与 [第三方援引与版权溯源清单](docs/03-specs/character/ai-chan-visual-citations-neon.md) — `lmy414/ai-chan-sheets` 与 `chen-006/meow-ai-arena` 双仓全量 AI 娘视觉锚点、情绪-表情映射、授权分级与法定署名规范。
- [文档目录索引](docs/README.md) — 协作流程、PRD、设计方案、接口与数据规范、ADR、自审记录与发布报告。
- [参与开发](CONTRIBUTING.md) 与 [Agent 须知](AGENTS.md) — 分支、提交后缀、节点九件套规范与公开仓库红线。

## 许可与署名

- 本仓库原创代码、规范文档与原创台本采用 [MIT](LICENSE) 许可。
- 第三方角色形象参考遵循各自原许可与署名要求（Claude 与 Gemini 参考 `ZipZipPipe` / `ai-chan-sheets` 署名非商用；ChatGPT 参考 [meow-ai-arena](https://github.com/chen-006/meow-ai-arena)，**角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫**）。完整声明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
