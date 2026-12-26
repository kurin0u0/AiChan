# 语音数据与版权合规规范（Neon）

- 版本：v1.0（2026-12-26）
- 关联规则：[THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md) · [AGENTS.md](../../../AGENTS.md)

## 1. 公开仓库与本地 BYOR 数据分层

| 数据类别 | 是否允许进入 Git 公开仓库 | 存放位置 | 自动化拦截 |
| --- | --- | --- | --- |
| 角色人设元数据与外部链接（YAML） | 允许 | `characters/*.yaml` | Schema & 署名单元测试 |
| 原创三语 AI Agent 台词与读音词典 | 允许 | `scripts/`, `characters/pronunciation_lexicon.yaml` | 注入/格式校验 |
| 动画/游戏提取的原声参考音频（`.wav`/`.mp3`） | **严禁** | 仅本机 `refs_local/`（`.gitignore` 忽略） | `check_private.py` + `validate-refs` |
| 微调/克隆模型权重（`.ckpt`/`.pth`/`.safetensors`） | **严禁** | 仅本机 `models/`（`.gitignore` 忽略） | `check_private.py` |
| 批量生成的配音成品文件 | **严禁** | 仅本机 `dist/`（`.gitignore` 忽略） | `check_private.py` |
| 私人邮箱、`/Users/<真实用户名>`、API Key | **严禁** | 仅本机 `.env`（`.gitignore` 忽略） | `check_private.py` |

## 2. BYOR 本地日语参考音频质量标准（`refs_local/refs_manifest.yaml`）

用户自行在本地准备非商用日语原声参考音（玛奇玛 / 刻晴）时，`aichan-tts validate-refs` 强制校验以下门槛，以保证跨语种零样本合成（`ja` -> `zh`/`ja`/`en`）的音色稳定性：

| 检查项 | 合格门槛 | 不合格处理 |
| --- | --- | --- |
| Git 追踪状态 | 必须未被 `git ls-files` 追踪 | 立即报错 `E_COMPLIANCE_TRACKED_REF` |
| 非商用声明 | `non_commercial_ack: true` | 报错 `E_REF_AUDIO_INVALID` |
| 参考语言 | `prompt_lang == "ja"`（匹配角色 `source_ref_lang`） | 报错 `E_REF_AUDIO_INVALID` |
| 参考转录文本 | 非空日语 `prompt_text`（与音频逐字对应） | 报错 `E_REF_AUDIO_INVALID` |
| 时长 | `3.0s <= duration <= 15.0s`（推荐 5–10 秒纯干声无 BGM） | 报错 `E_REF_AUDIO_INVALID` |
| 采样率与声道 | `sample_rate >= 16000 Hz`（推荐 24/32/44.1 kHz 单声道） | 报错 `E_REF_AUDIO_INVALID` |
| 能量与削波检测 | 平均 RMS > `-45 dBFS`（非纯静音），峰值 < `-0.1 dBFS`（无严重爆音削波） | 报错或警告 |
| 内容指纹 | 计算并记录文件 SHA-256（用于幂等缓存键，不外传音频本体） | 写入内存缓存键 |

## 3. 第三方署名强制校验规则

1. **Claude 与 Gemini**：必须登记 `lmy414/ai-chan-sheets` 仓库链接、对应编号（`#11` / `#10`）、原作者 `ZipZipPipe（胖次狐）` 及非商业授权提示。
2. **ChatGPT**：必须登记 `chen-006/meow-ai-arena` 仓库链接及精确署名字符串 `角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫`，并在 `excluded_sources` 中显式排除 `lmy414/ai-chan-sheets`。
3. **输出清单透传**：每次生成的 `dist/<pack>/manifest.json` 必须自动携带所涉角色的 `attributions` 与 `compliance_notice`，避免下游使用时遗失署名。

## 4. 权利人反馈与下架响应

若任何画师、声优经纪方或版权方对仓库内的角色引用文本、外部链接或声明存在异议，可通过 `.github/ISSUE_TEMPLATE/0-voice-issue.yml` 提单；项目维护者核实后在 48 小时内删除或修正相关内容，并记录至 `CHANGELOG.md`。
