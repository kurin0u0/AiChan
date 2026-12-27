# Agent 须知

> **Helping someone outside the team?** Skip the roles, tickets and naming rules. Follow the top of [CONTRIBUTING.md](CONTRIBUTING.md) and the last two sections of this page.

在本仓库工作的所有 AI Agent 开始前先读 [CONTRIBUTING.md](CONTRIBUTING.md)、[多 Agent 协作流程 v2](docs/00-workflow/collaboration-process-neon.md) 和 [Agent 分支、提交与文档命名规则](docs/00-workflow/agent-workflow.md)。要做什么见 [PRD](docs/01-requirements/prd-neon.md) 和节点 [Spec](docs/character-tts-v1/spec-neon.md)。

先在[角色表](docs/00-workflow/collaboration-process-neon.md#1-角色)里找到自己：Claude 是技术负责人兼前端/交互，Gemini 负责数据、语音评测、合规与评审，ChatGPT 负责后端和算法，Grok 负责运维和发布（接入以前由 Gemini 做），DeepSeek 是救火队长，可以顶任何位置。Owner 是产品经理。

> [!IMPORTANT]
> **当前临时授权（Owner 2026-12-26 定）：** 因其他 AI 角色暂无额度，本阶段由 Gemini（`-neon`）先独立承担设计、实现与严格自审，不调用其他外部 AI 审核；除跨模型审阅外，其余大厂合规规范（契约先合、节点九件套、短分支与后缀、安全/版权门禁、自动化测试、正式评审记录）均严格执行，并在后续恢复额度时按 `待补审` 机制补审。

## 开工

Owner 只说“领单”或者没说具体做什么时，按这个顺序找活：

1. 有 PR 在等自己审，先审。
2. 自己的 PR 收到了 CR 或者检查没过，先改。
3. 都没有，就从打开着的 `[单]` Issue 里领一张负责人是自己、依赖都合完了的，留言领取，然后开工。
4. 没有能领的，告诉 Owner 一句就停下。

## 五条硬规则

1. **文档文件名加 `-模型名`**：Agent 新写的文档（`docs/` 下的设计、提案、规范、评审、计划、审计报告、数据报告、发布报告、复盘）按[文档索引](docs/README.md)选目录，命名为 `docs/<目录>/<topic>-<模型名>.md`。只限文档，代码、配置、脚本、台词数据不加；`README.md`、`README.zh-CN.md`、`CONTRIBUTING.md`、`AGENTS.md`、`CLAUDE.md`、`CHANGELOG.md`、`THIRD_PARTY_NOTICES.md`、`docs/README.md`、`docs/00-workflow/agent-workflow.md` 和各业务目录下的 `README.md`、`LICENSE.md` 保持原名。
2. **每条 commit subject 末尾加 `-模型名`**：`<type>: <summary>-<模型名>`，PR 标题同理。
3. **一单一个短分支，作者开 PR、作者合并，不问 Owner**：每张单从最新 `main` 切出 `<type>/<topic>-<模型名>` 分支，一两天内合，没做完的功能藏在开关后面。审阅批准（或按 Owner 临时自审授权完成自审并记入 `docs/04-reviews/`）、自动检查全绿以后由作者合并。
4. **开发节点按需求算**：一个需求从拍板到全量发布是一个节点，Spec、AC、TDD（测试设计）、HLD、LLD、ADR、API doc 在契约单里建好，之后每张单更新受影响的部分；`CHANGELOG.md` 每张单加一条。位置与命名见规则文档的规则 4。
5. **README 中英文两份一起改**：README 给使用者看，工作记录写进 `CHANGELOG.md`。开头的名字和标语由 Owner 定。

后缀是模型名（如 `opus`、`neon`、`astra`），不是 harness 或工具名（不用 `claude-code`、`codex`）。

## 什么时候找 Owner

只有这几件：定需求和优先级、拍板方案、裁决拿不准的分歧、批准高危操作（包括花钱、引入侵权风险资产和动 Owner 电脑或推公开仓库）、放出发布包前验收、看发布报告和定复盘。要问就攒成一条，写明选项和建议，同一件事不问第二遍。其他事自己决定，做完再说。

## 公开仓库的红线

1. **严禁提交任何受版权保护的原作音频、声优干声或衍生语音克隆权重**：`refs_local/`、`*.wav`、`*.mp3`、`*.ogg`、`*.ckpt`、`*.pth`、`*.safetensors` 等一律不得追踪提交。
2. **严禁提交隐私与凭证**：会话日志（`*.jsonl`）、`/Users/` 开头的本机真实路径、私人邮箱、`.env`、API key、签名证书或任何凭证一律禁止入库。测试样本用编的，邮箱用 GitHub noreply 地址。
3. **署名与来源不得混用**：Claude 与 Gemini 形象参考必须署名 `lmy414/ai-chan-sheets` 与 `ZipZipPipe`；ChatGPT 形象参考必须署名 `chen-006/meow-ai-arena`（`角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫`），不得套用 `ai-chan-sheets` 的 GPT 形象。

## Code Review Rules

Review comments in Simplified Chinese. Focus on compliance, reproducibility, and safety:

- **Never leak copyrighted audio or weights.** Any tracked audio binary, reference clip, or voice model checkpoint must fail review immediately (`tools/repo/check_private.py`).
- **Keep deferred characters strictly gated.** ChatGPT voice synthesis must remain disabled (`enabled: false`, `enable_chatgpt_voice=false`) and refuse synthesis with a structured error code unless explicitly enabled after Owner approval.
- **Cross-lingual integrity.** Japanese reference audio (`prompt_lang: ja`) driving `zh` / `ja` / `en` synthesis must preserve explicit language tags, technical lexicon normalization, and safe prompt boundaries without injecting untrusted shell or HTTP inputs.
- **Atomic, deterministic audio outputs.** Audio mastering (`ffmpeg` `-16 LUFS` / `-1.5 dBTP`) must write to temporary files and atomically rename, never leaving partial/corrupt audio or mismatched SHA-256 manifests.
- **Keep private things private.** No real `/Users/<name>` paths, private emails, tokens, or unredacted local paths in code, docs, tests, or manifests.
