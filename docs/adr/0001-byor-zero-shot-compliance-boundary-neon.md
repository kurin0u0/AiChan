# ADR 0001：BYOR 零样本合规隔离边界

- 状态：已决定（2026-12-26）
- 节点：`character-tts-v1`

## 背景

`kurin0u0/AiChan` 是公开 GitHub 仓库。Claude 娘与 Gemini 娘的目标参考声线分别对应《电锯人》玛奇玛与《原神》刻晴（均为商业动画/游戏知识产权及专业声优声音权益）。同时本项目要求达到“大厂级合规”标准。

## 选项

1. **直接将声优参考音频或微调权重提交进公开仓库**：开箱即得 1:1 音色，但存在严重著作权、相邻权与声音权益侵权风险。
2. **仅做抽象提示词，不提供零样本克隆能力**：最保守，但无法满足用户本地还原玛奇玛/刻晴声线的核心需求。
3. **BYOR（Bring Your Own Reference）本地零样本隔离 + 免版权预览/测试后端**：公开仓库只存代码、规范、角色人设元数据、原创三语台词与免版权后端（`mock`、`macos-say`、`edge-tts`）；个人非商用参考音与权重严格隔离在本机 `refs_local/` / `models/`，通过 `.gitignore` + `check_private.py` + `validate-refs` 三重阻断入库。

## 决定

选 **3**。

## 后果

- 公开仓库 100% 合法合规，CI 与新贡献者无需任何受版权保护的音频即可跑通全套测试与三语试听；
- 用户只需在本地放好日语参考音频并通过 `validate-refs`，即可用同一条 `build-pack` / `synth-line` 命令无缝切换至 `gpt-sovits` / `cosyvoice` / `fish-speech` 生成个人非商用成品音；
- 任何误将 `.wav`/`.mp3`/`.ckpt`/`.safetensors` 或 `refs_local/` 加入暂存区的操作都会在本地检查与 CI 中立即失败。
