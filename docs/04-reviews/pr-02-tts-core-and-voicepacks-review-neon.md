# PR #2 审阅记录：核心 TTS 管线、角色注册表与三语语音包（Neon）

审阅结论：批准（临时单人自审，待补审）

- **关联分支**：`feat/02-tts-core-and-voicepacks-neon`
- **风险等级**：高风险（CLI/Schema 接口、BYOR 与版权署名合规、SSRF/路径遍历安全、音频母带算法）
- **审阅模式**：Owner 2026-12-26 临时授权单人先做先审，标记 `待补审` 供后续跨 AI 复审。

## 审查范围

对照 [AGENTS.md](../../AGENTS.md) Code Review Rules 与 [LLD](../character-tts-v1/lld-neon.md)，逐文件审查 `pyproject.toml`、`characters/*`、`scripts/**/*`、`src/aichan_tts/**/*` 与 6 个测试文件（22 条用例）。

## 发现与修复记录

| 编号 | 级别 | 问题位置 | 发现详情 | 处理结果 |
| --- | --- | --- | --- | --- |
| R2-1 | **高** | `src/aichan_tts/pipeline.py`, `registry.py` | `synth-line` 的 `line_id` 与台本 `pack_id` 未校验 `LINE_ID_RE`，存在路径遍历风险（如 `--line-id ../../escape` 写到目标目录外） | 已在入口强校验 `LINE_ID_RE`，违规返回 `E_SCHEMA_INVALID`，并新增回归测试 |
| R2-2 | **高** | `src/aichan_tts/providers/local_http.py` | `urllib.request.urlopen` 默认跟随 HTTP `302` 重定向，可能绕过回环地址约束将本地文本或参考音转发到外部公网主机 | 已改用 `ipaddress.is_loopback` 并安装 `_SafeRedirectHandler` 拦截所有指向非回环地址的重定向，新增本地 302 重定向 SSRF 回归测试 |
| R2-3 | **中** | `src/aichan_tts/mastering.py` | `libopus` 仅支持 `{8000, 12000, 16000, 24000, 48000}` Hz，若用户以 `--sample-rate 44100 --formats wav,ogg` 导出会触发 `ffmpeg` 报错 | 已为 `ogg` 自动对齐到 48 kHz（保留 `wav`/`mp3` 原采样率），同步更新 LLD 并新增回归测试 |
| R2-4 | **中** | `src/aichan_tts/schemas.py` | `get_emotion` 对显式传入的不存在情绪名静默回退到默认情绪，容易掩盖拼写错误 | 改为显式传入未知情绪名时抛出 `E_SCHEMA_INVALID`，新增回归测试 |
| R2-5 | 低 | `pyproject.toml`, `cli.py`, `test_reference_validator.py` | `setuptools` 提示 `project.license` 表写法已弃用；`ruff` 提示 1 处三元表达式；削波测试样本用 `volume=2.5` 未触顶 0 dBFS | 改为 SPDX 字符串 `license = "MIT"` + `license-files`；修复 `ruff`；调高测试增益至 `volume=25.0` 真实验证削波阻断 |

## 自动化验证结果

- `ruff check src tests tools`：`All checks passed!`
- `pytest -v`：`22 passed`（含真实 `ffmpeg`/`ffprobe`、临时 Git 仓库追踪泄漏阻断、本地 HTTP 服务模拟 GPT-SoVITS / CosyVoice / Fish-Speech 与 SSRF 302 拦截）
- `python3 tools/repo/check_private.py`：`0 problem(s)`
- `python3 tools/docs/check_docs.py`：全项 `ok`

— Gemini（`-neon`），临时自审位（待补审）
