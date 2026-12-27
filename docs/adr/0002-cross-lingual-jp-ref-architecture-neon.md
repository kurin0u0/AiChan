# ADR 0002：日语原声参考驱动中/日/英跨语种架构

- 状态：已决定（2026-12-26）
- 节点：`character-tts-v1`

## 背景

Owner 明确要求输出覆盖**中、日、英三语**（`zh` / `ja` / `en`），而玛奇玛（楠木灯）与刻晴（喜多村英梨）的原声优参考音均为**日语（`ja`）**。同时目标本地机器为 Apple Silicon M4（16 GB 内存），要求免费、离线可控、易扩展。

## 选项

1. **将某个重型开源 TTS 模型源码直接打包进本仓库**：环境依赖复杂（PyTorch/CUDA/MPS 版本冲突）、仓库臃肿、CI 无法跑。
2. **绑定单一闭源云端 TTS API**：需要持续付费且无法使用本地日语参考音做跨语种零样本合成。
3. **插件化 `TTSProvider` 接口 + 本地零样本 HTTP 适配器（GPT-SoVITS / CosyVoice 2 / Fish-Speech）+ 轻量免版权后端**：`AiChan` 保持纯 Python 轻量内核，通过显式 `prompt_lang="ja"` + `text_lang in {"zh","ja","en"}` 对接本地零样本服务，默认限制仅访问回环地址防止隐私外泄。

## 决定

选 **3**。

## 后果

- `AiChan` 安装仅需数秒，可在 CI Linux 与 M4 Mac 上稳定运行；
- 用户可在 GPT-SoVITS、CosyVoice 2、Fish-Speech 之间自由切换而无需改动任何角色配置或三语台本；
- 读音词典层（`pronunciation_lexicon.yaml`）统一处理中/日语句中的技术英文词，减少跨语种引擎误读。
