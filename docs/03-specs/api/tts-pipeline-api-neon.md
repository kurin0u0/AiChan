# TTS 管线接口与 Schema 规范（Neon）

- 版本：v1.0（契约基线，2026-12-26）
- 关联节点：[character-tts-v1/api-neon.md](../../character-tts-v1/api-neon.md)

## 1. 角色定义 Schema（`characters/<id>.yaml`）

```yaml
id: claude                      # 小写字母/数字/连字符，全局唯一
display_name: Claude 娘
model_family: Anthropic Claude
status: active                  # active | deferred
enabled: true                   # deferred 角色必须为 false
feature_flag: null              # 若为 deferred，填写对应开关名，如 enable_chatgpt_voice
visual_reference:
  repo: https://github.com/lmy414/ai-chan-sheets
  entry: "11_Claude娘_Anthropic"
  original_author: "ZipZipPipe（胖次狐）"
  attribution_text: "角色形象与原始设定参考 ZipZipPipe（lmy414/ai-chan-sheets #11），非商业使用并保留署名。"
  license: "CC BY-NC-SA 4.0 (sheets) / Non-commercial fan work"
  accent_color: "#C4622D"       # 可选，6 位十六进制主题色锚（详见 ai-chan-visual-spec-neon.md）
  canonical_anchors: []         # 可选，核对自上游设定板/提示词的核心视觉身份锚点列表
  expression_map: {}            # 可选，TTS emotion -> 上游表情差分槽位映射
  alternative_sources: []       # 可选，备选 MIT/社区来源登记（非主来源不混用）
  excluded_sources: []          # 例如 chatgpt 显式禁止 lmy414/ai-chan-sheets
voice_profile:
  archetype: "Makima (Chainsaw Man)"
  source_ref_lang: ja           # 原声优参考语言固定为 ja
  supported_langs: [zh, ja, en]
  default_emotion: calm
  base_speed: 0.94
  persona_summary: "修长从容的橘发书卷系大姐姐..."
  voice_design_persona: "一位二十五岁左右极具魅力与掌控感的成熟优雅女性..."  # 可选，供 Qwen3-TTS VoiceDesign 锁定声线画像
  emotions:
    calm:
      speed: 0.94
      instruct: "平静柔和、略带微笑的低声交代"
      ref_clip: "refs_local/claude/makima_ja_calm.wav"
  fallback_voices:
    edge_tts:
      zh: { voice: "zh-CN-XiaoxiaoNeural", rate: "-8%", pitch: "-4Hz" }
      ja: { voice: "ja-JP-NanamiNeural", rate: "-8%", pitch: "-5Hz" }
      en: { voice: "en-US-AriaNeural", rate: "-8%", pitch: "-4Hz" }
    macos_say:
      zh: { voice: "Tingting", rate: 165 }
      ja: { voice: "Kyoko", rate: 165 }
      en: { voice: "Samantha", rate: 165 }
```

## 2. 台词包 Schema（`scripts/**/*.yaml`）

```yaml
schema_version: "1.0"
pack_id: agent_events
title: "AiChan AI Agent Tri-Lingual Voice Pack"
description: "Built-in zh/ja/en event lines for Claude-chan and Gemini-chan"
lines:
  - id: claude_task_complete_zh
    event: task_complete
    character: claude
    lang: zh                    # zh | ja | en
    emotion: pleased
    pause_after_ms: 350         # 可选，长篇拼接句间停顿毫秒数
    instruct_override: null     # 可选，覆盖默认情绪导演指令（供 mlx-qwen3-tts VoiceDesign 使用）
    text: "任务已经完成了。检查一下结果，没问题的话我们就继续下一步。"
```

约束：
- `id` 全局唯一，匹配 `^[a-z0-9][a-z0-9_-]{1,63}$`；
- `lang` 必须属于 `{"zh", "ja", "en"}`；
- `text` 长度 1..500 字符，不含 ASCII 控制字符（`\x00`–`\x1f` 除 `\t`/`\n` 外，实际台词要求单行无换行控制注入）。

## 3. 输出清单 Schema（`dist/<pack>/manifest.json`）

```json
{
  "schema_version": "1.0",
  "pack_id": "agent_events",
  "generated_at": "2026-12-26T12:00:00Z",
  "provider": "edge-tts",
  "mastering": {
    "target_lufs": -16.0,
    "true_peak_db": -1.5,
    "sample_rate": 24000,
    "channels": 1,
    "trim_silence": true
  },
  "compliance_notice": "Generated locally by AiChan. Third-party character references retain original attribution; do not redistribute copyrighted voice-cloning outputs commercially.",
  "attributions": {},
  "items": [
    {
      "id": "claude_task_complete_zh",
      "event": "task_complete",
      "character": "claude",
      "lang": "zh",
      "emotion": "pleased",
      "text": "...",
      "normalized_text": "...",
      "cache_key": "sha256...",
      "cached": false,
      "files": {
        "wav": {
          "path": "claude/zh/claude_task_complete_zh.wav",
          "sha256": "...",
          "bytes": 65432,
          "duration_sec": 2.41,
          "sample_rate": 24000
        }
      }
    }
  ]
}
```

## 4. 错误码规范

| 错误码 | 触发场景 | 退出码 |
| --- | --- | --- |
| `E_CHARACTER_NOT_FOUND` | 请求未知角色 ID | 2 |
| `E_CHARACTER_DEFERRED` | 请求暂缓关闭的角色（如 `chatgpt` 未开开关） | 3 |
| `E_SCHEMA_INVALID` | 角色、台词包或读音词典校验失败 | 4 |
| `E_TEXT_INVALID` | 空文本、超长文本或含危险控制字符 | 5 |
| `E_COMPLIANCE_TRACKED_REF` | BYOR 参考音频被 Git 追踪（违反公开仓库红线） | 6 |
| `E_REF_AUDIO_INVALID` | 参考音频缺失、时长越界、静音/削波或缺少非商用确认 | 7 |
| `E_REMOTE_ENDPOINT_BLOCKED` | 本地零样本适配器指向非回环地址且未传 `--allow-remote` | 8 |
| `E_PROVIDER_ERROR` | TTS 后端超时、HTTP 错误或返回无效音频 | 9 |
| `E_MASTERING_FAILED` | `ffmpeg`/`ffprobe` 处理失败或缺失 | 10 |
