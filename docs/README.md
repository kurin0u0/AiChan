# 文档目录

文档按开发流程环节分文件夹，编号即阅读顺序。每个环节先读“规范 / 定稿”，再按需看提案与评审。规范体系参照 [refiLLMe](https://github.com/kurin0u0/refiLLMe/blob/main/docs/README.md)。

| 文件夹 | 环节 | 放什么 |
| --- | --- | --- |
| [00-workflow](00-workflow/) | 协作流程 | 角色分工、每张单的闭环、临时自审授权、分支/提交/文档命名规则 |
| [01-requirements](01-requirements/) | 需求与规划 | PRD、User Story、验收标准与数据报告 |
| [02-design](02-design/) | 方案设计 | 角色人设声音设计、TTS 架构方案与选型对比 |
| [03-specs](03-specs/) | 规范与契约 | 已定稿、可据以实现和验收的接口契约与数据合规规范 |
| [04-reviews](04-reviews/) | 评审 | 同行评审与临时自审归档记录 |
| [05-delivery](05-delivery/) | 开发、交付与部署 | 预发/发布报告与交付清单 |
| `06-post-launch` | 上线后 | 上线后的评测分析与复盘（首次复盘时建目录） |

## 00 协作流程

- [多 Agent 协作流程 v2（Neon）](00-workflow/collaboration-process-neon.md)：角色表、什么时候找 Owner、契约先合、合并闭环、发布门禁与临时单人自审规则
- [Agent 分支、提交与文档命名规则](00-workflow/agent-workflow.md)：五条硬规则、节点九件套清单与推送前检查
- 模板：[PR 模板](../.github/pull_request_template.md) 与 `.github/ISSUE_TEMPLATE/`

## 01 需求与规划

- [PRD（Neon）](01-requirements/prd-neon.md)：目标、非目标、中/日/英跨语种范围、版权合规边界、8 个 User Story 与逐条可验证 AC

## 02 方案设计

- [角色人设与声音导演设计（Neon）](02-design/character-voice/persona-voice-design-neon.md)：Claude（`ai-chan-sheets` + 玛奇玛日配原型）、Gemini（`ai-chan-sheets` + 刻晴日配原型）、ChatGPT（`meow-ai-arena` 形象预留、声线暂缓）
- [跨语种 TTS 配音管线技术方案（Neon）](02-design/architecture/tts-pipeline-proposal-neon.md)：M4 Apple Silicon 本地零样本引擎选型、BYOR 隔离边界、`ffmpeg` `-16 LUFS` 母带链与拆单计划

## 03 规范与契约

- [AI 娘形象与视觉引用规范 Spec（Neon）](03-specs/character/ai-chan-visual-spec-neon.md)：双源体系技术规格、Claude/Gemini/ChatGPT 视觉锚点与排除规则、情绪-表情差分映射、全量角色扩展准入规范与 AC
- [AI 娘形象第三方援引与版权溯源清单（Neon）](03-specs/character/ai-chan-visual-citations-neon.md)：`lmy414/ai-chan-sheets`（19 条目 / 23 套）与 `chen-006/meow-ai-arena`（第 10 集、正式形象 v2、体素小人及例外条款）完整版权溯源与法定署名模板
- [TTS 管线接口与 Schema 规范（Neon）](03-specs/api/tts-pipeline-api-neon.md)：角色配置、台词包、读音词典、输出清单与错误码
- [语音数据与版权合规规范（Neon）](03-specs/data/voice-data-compliance-spec-neon.md)：BYOR 参考音频质量标准、署名矩阵、禁止入库资产与权利人下架流程

## 04 评审记录

- [PR #1 治理基线与契约单自审记录（Neon）](04-reviews/pr-01-governance-and-contract-review-neon.md)
- [PR #2 核心管线与三语语音包自审记录（Neon）](04-reviews/pr-02-tts-core-and-voicepacks-review-neon.md)
- [PR #3 本地 E2E 验收与预发交付自审记录（Neon）](04-reviews/pr-03-e2e-and-release-prep-review-neon.md)
- [PR #4 长篇朗读韵律、暖声母带与 CharADEs 配音优化自审记录（Neon）](04-reviews/pr-04-longform-narration-review-neon.md)
- [PR #5 Apple Silicon 原生 `mlx-cosyvoice` 零样本后端自审记录（Neon）](04-reviews/pr-05-mlx-cosyvoice-provider-review-neon.md)
- [PR #6 Apple Silicon 原生 `mlx-qwen3-tts` 高表现力配音后端自审记录（Neon）](04-reviews/pr-06-mlx-qwen3-tts-expressive-review-neon.md)
- [PR #7 AI 娘形象双仓援引与视觉规范 Spec 自审记录（Neon）](04-reviews/pr-07-ai-chan-visual-spec-and-citations-review-neon.md)
- [PR #8 对齐 `refiLLMe` Spec 规范与公开 PR 预检自审记录（Neon）](04-reviews/pr-08-refillme-spec-alignment-review-neon.md)

## 05 交付与发布报告

- [2026-12-26 角色配音管线 v1 预发交付报告（Neon）](05-delivery/releases/2026-12-26-character-tts-v1-pre-release-neon.md)

## 角色配音管线 v1（节点 `character-tts-v1`）

- [Spec](character-tts-v1/spec-neon.md)：范围、功能开关、安全与合规门禁、目录分工
- [验收表](character-tts-v1/ac-neon.md)、[测试设计 TDD](character-tts-v1/tdd-neon.md)
- [概要设计 HLD](character-tts-v1/hld-neon.md)、[详细设计 LLD](character-tts-v1/lld-neon.md)、[接口说明 API](character-tts-v1/api-neon.md)
- 技术决策 ADR：
  - [0001 BYOR 零样本合规隔离边界](adr/0001-byor-zero-shot-compliance-boundary-neon.md)
  - [0002 日语原声参考驱动中/日/英跨语种架构](adr/0002-cross-lingual-jp-ref-architecture-neon.md)
  - [0003 广播级响度母带与确定性清单交付](adr/0003-audio-mastering-and-deterministic-manifest-neon.md)
  - [0004 ChatGPT 形象来源隔离与声线暂缓开关](adr/0004-chatgpt-character-source-and-voice-deferral-neon.md)
  - [0005 Apple Silicon 原生 MLX CosyVoice 零样本后端（已替代）](adr/0005-mlx-cosyvoice-apple-silicon-provider-neon.md)
  - [0006 以 Apple Silicon 原生 MLX Qwen3-TTS 替换 CosyVoice2-0.5B 后端](adr/0006-mlx-qwen3-tts-expressive-engine-neon.md)
