# ADR 0004：ChatGPT 形象来源隔离与声线暂缓开关

- 状态：已决定（2026-12-26）
- 节点：`character-tts-v1`

## 背景

Owner 明确指示：
1. Claude 与 Gemini 的人设参考 `https://github.com/lmy414/ai-chan-sheets`；
2. ChatGPT **不用** `ai-chan-sheets`，改用 `https://github.com/chen-006/meow-ai-arena#署名与致谢` 的形象（需按要求署名“角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫”并附仓库链接）；
3. ChatGPT 声线尚未决定，本阶段先不做配音。

## 选项

1. **仓库里完全不提 ChatGPT**：后续接入时容易遗忘“不能用 `ai-chan-sheets`”的约束，导致误引用与署名错误。
2. **在注册表登记 ChatGPT 形象来源与署名，但声线置为 `deferred` 且藏在默认关闭的 `enable_chatgpt_voice=false` 开关后**。

## 决定

选 **2**。

## 后果

- 角色形象来源隔离与精确署名写入配置与单元测试，后续任何贡献者都不会误用 `ai-chan-sheets` 的 GPT 形象；
- 调用合成 ChatGPT 语音会确定性返回 `E_CHARACTER_DEFERRED`（exit code 3），避免半成品配音流出；
- 未来 Owner 拍板 ChatGPT 声线后，只需补充 `voice_profile` 与台词并开启开关即可平滑扩展。
