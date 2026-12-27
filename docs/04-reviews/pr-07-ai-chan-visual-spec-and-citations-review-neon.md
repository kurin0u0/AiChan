# PR #7 审阅记录：AI 娘形象双仓援引与视觉引用规范 Spec（Neon）

- **审阅结论**：`批准（临时单人自审，待补审）`
- **关联节点**：`character-tts-v1`
- **关联分支**：`feat/07-ai-chan-visual-spec-and-citations-neon`
- **审阅人**：Gemini (`-neon`)
- **审阅模式**：依据 Owner 2026-12-26 要求补充 `lmy414/ai-chan-sheets` 与 `chen-006/meow-ai-arena` 的 AI 娘形象援引与正式 Spec；遵循临时单人先做先审授权，标记 `待补审`。

## 1. 自审核对清单与发现

| 编号 | 严重度 | 位置 | 审查关注点 | 处置与核实结果 |
| --- | --- | --- | --- | --- |
| R7-1 | **高** | `docs/03-specs/character/ai-chan-visual-citations-neon.md` | 两大上游仓库授权存在多层级差异（`ai-chan-sheets` 内含 `ZipZipPipe` 非商用、`@甶丶` `CC BY-NC` / `CC BY-NC-SA 4.0` 与多条 `unknown`；`meow-ai-arena` 第 10 集及 v2 为 MIT 含署名，但明确排除第 1–9 集 ZipZipPipe 旧图、小叶子XIYZ 原三视图、豆包原形象与《名将杀》官方原画），切忌笼统套用同一许可 | 已逐项对照两仓库原文（`版权与授权.md`、`art/README.md`、`art/v2/README.md`、`characters/CREDITS.md`）精确登记 19 条目/23 套与第 10–15 集全目录，显式列明 `unknown` 准入闸门与四项 MIT 例外 |
| R7-2 | **中** | `docs/03-specs/character/ai-chan-visual-spec-neon.md`、`characters/*.yaml` | 角色外观锚点不可凭印象编造（如上游 `docs/生图流程.md` 警示的常见臆造部件错误） | Claude（`#11`，`#C4622D`）与 Gemini（`#10`，`#7B5CD6`）全部服装/道具/推定面均逐项核对自上游 `制作清单.json`；ChatGPT（`Astra`/`Sol`，`#3FB984`）全部发型、发饰与前闭及踝礼服约束均核对自上游 `full_gpt_astra.txt` / `full_gpt_sol.txt` |
| R7-3 | **中** | `src/aichan_tts/registry.py`、`src/aichan_tts/schemas.py` | 扩展 `VisualReference` 须保持向后兼容，同时防止 `accent_color` 非法或 `expression_map` 指向不存在的 `emotion` 键导致下游 UI 静默错位 | 为新字段全部提供向后兼容默认值；在 `registry.py` 强制校验 6 位十六进制 `HEX_COLOR_RE` 以及 `set(expression_map) <= set(emotions)`，并补充正反单元测试 |
| R7-4 | **低** | `THIRD_PARTY_NOTICES.md`、`README*.md` | 援引文档若与 `THIRD_PARTY_NOTICES.md`、`characters/LICENSE.md` 脱节会导致署名漂移 | 在 `tests/test_registry_and_scripts.py` 新增跨文档一致性测试，CI 自动锁定四份核心文件的上游仓库链接、ZipZipPipe 与逐字 `小叶子XIYZ / 喵了个猫了个咪了个猫` 署名 |

## 2. 门禁与实测结果

- `python3 tools/repo/check_private.py`：`0 problem(s)`（公开仓库零第三方非授权图像、零版权音频、零本机路径或隐私信息）
- `python3 tools/docs/check_docs.py`：全项 `ok`（含新增两份 `docs/03-specs/character/*-neon.md` 命名规范、全仓死链校验、双语 README 结构同步）
- `ruff check src tests tools`：`All checks passed!`
- `pytest -v`：`26 passed`
- `aichan-tts list-characters --json` & `aichan-tts validate-scripts`：正常输出结构化视觉锚点、色锚、表情映射与来源排除列表。

## 3. 后续补审说明

- 本单本地合入 `main` 后仍保持未 `git push`，待 Owner 确认后统一推送；待其他 AI 角色恢复额度后补审归档。
