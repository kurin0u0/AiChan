# AI 娘形象与视觉引用规范 Spec（Neon）

- 版本：v1.0（2026-12-26）
- 关联援引：[AI 娘形象第三方援引与版权溯源清单](ai-chan-visual-citations-neon.md)
- 关联规范：[character-tts-v1 Spec](../../character-tts-v1/spec-neon.md) · [角色人设与声音导演设计](../../02-design/character-voice/persona-voice-design-neon.md) · [TTS 管线 API 与 Schema 规范](../api/tts-pipeline-api-neon.md) · [ADR 0004](../../adr/0004-chatgpt-character-source-and-voice-deferral-neon.md)

## 1. 目标与设计原则

本规范定义 **AiChan** 如何系统化引用、约束与消费来自 [lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) 与 [chen-006/meow-ai-arena](https://github.com/chen-006/meow-ai-arena) 两套开源社区 AI 娘形象体系，使角色视觉设定、声音导演人设、情绪/表情联动和版权合规四者形成单一事实来源（Single Source of Truth）。

核心原则：
1. **单角色排他主来源（Single Primary Source per Character）**：每位角色在 `characters/<id>.yaml` 中只绑定一个主视觉体系，防止同一角色同时混杂两套不同画师设定造成“人设分裂”或署名混用。
2. **元数据驱动、零非授权图入库**：公开仓库仅记录结构化视觉元数据（来源 URL、条目编号、主题色锚、身份锚点、排除来源、情绪-表情映射），不拷贝 `CC BY-NC-SA 4.0` 或 `unknown` 授权图片进入 Git。
3. **合规隔离优先**：允许基于不同许可需要为不同角色选配来源——非商用同人主线角色可采用 `ai-chan-sheets`（ZipZipPipe），同时为 ChatGPT 严格锁定 MIT 开源的 `meow-ai-arena`（小叶子XIYZ / 喵了个猫了个咪了个猫）并代码级阻断回退到 `ai-chan-sheets`。
4. **声画一致与机器可验**：所有主来源路径、必填署名字符串、排除源与色锚均通过 `aichan_tts.registry` 与 `pytest` 在 CI 中强制核验。

---

## 2. 双源形象体系技术规格对照

| 维度 | 体系 A：`lmy414/ai-chan-sheets` | 体系 B：`chen-006/meow-ai-arena` |
| --- | --- | --- |
| 视觉定位 | 横版 1:1 精细设定板（适合高精度三视图考据、服装拆解与同人二创参考） | 统一日系二游立绘 + 12 格表情差分 + Q 版体素小人（适合视频出镜、直播立绘切换、互动小游戏与 MIT 衍生） |
| 标准画幅与切件 | 每套 22 张独立素材：3 三视图 + 8 表情 + 4 服装 + 7 道具；母版宽 10,596–16,152 px，紧致版 11,300 × 7,090 px | 第 10 集立绘 1672×941 透明底 PNG（人物高 927 px，可直接叠 16:9）；表情差分 768×768 / 1024×1024（12 张/人）；体素 `.glb`/`.json`（头 8×7×7 方块，高 ~0.9 单位） |
| 角色体型分级 | 单一主形态（个别角色含 Q 版冬装/变体，如 #12、#13） | 统一“大姐（成年，~7.5 头身）”与“小妹（~10 岁，~4.7 头身）”双体型体系，且第 11 集起演进出 `v2` 全新服装与 `GPT63` 新形象 |
| 商用与再分发许可 | **仅限非商用**（`CC BY-NC-SA 4.0` 补全 + 原画师非商用权利，部分条目 `unknown`） | **MIT 许可含署名**（允许商用与再发布；排除第 1–9 集旧头像、小叶子XIYZ 原三视图、豆包原形象及商标） |
| 强制署名要素 | `ZipZipPipe（胖次狐）` + `lmy414/ai-chan-sheets`（其他作者按条目单独署名） | `角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫` + `chen-006/meow-ai-arena` |

---

## 3. 当前三角色视觉规格契约（v1 生效）

本节所有视觉锚点均直接核对自 `ai-chan-sheets` 对应条目的 `制作清单.json` 及 `meow-ai-arena` 的定稿提示词（`full_gpt_astra.txt` / `full_gpt_sol.txt`），并同步写入 [claude.yaml](../../../characters/claude.yaml)、[gemini.yaml](../../../characters/gemini.yaml)、[chatgpt.yaml](../../../characters/chatgpt.yaml)。

### 3.1 Claude（`claude` · Claude 娘 · Anthropic）

- **主视觉来源**：`lmy414/ai-chan-sheets` -> `设定图/11_Claude娘_Anthropic`（主参考图 `原图_立绘_橘发持书.jpg` + `原图_4K壁纸_抬头望天.png`）
- **主题色锚**：`#C4622D`（暖陶橘）
- **状态与语音配对**：`active` / `enabled: true`；声线原型为《电锯人》玛奇玛日语原声优（沉稳柔和、书卷掌控感）
- **视觉身份锚点（Canonical Visual Anchors）**：
  1. **发型与瞳色**：明亮橘色过膝长卷发、琥珀金下垂眼（`B01–B08` 表情必须保持垂眼特征，不可画成凌厉上挑眼）；
  2. **服装四件套（`C01–C04`）**：高领荷叶边衬衫、披肩短斗篷、黑色束腰与金链腰饰、三片式及地长裙与褶边衬裙；
  3. **道具与饰品七项（`D01–D07`）**：头顶花饰与蝴蝶结（橙色菊花纹徽记）、裙侧蝴蝶结与吊链、金色流苏耳坠、黑色领结与花形胸针、米白系带短靴、皮面纹章书、橘色长卷发丝形态；
  4. **推定面审定提示**：原图含正面全身与侧面 4K 壁纸（壁纸咖啡杯属场景元素，不作为角色常驻道具），**`A03` 背面与 `C02/C04` 背面层次为推定补全**，衍生绘图或 3D 建模时需人工核对。
- **MIT 备选参考体系（非主来源，不混用）**：`chen-006/meow-ai-arena` 收录了 `Claude_特大_Fable`（杏橙长发圆框金镜抱书长斗篷）、`Claude_大_Opus`、`Claude_小` 及 `v2` 的 `Haiku`/`Sonnet`/`Opus56`；仅当未来衍生产品需要纯 MIT 商用形象时，方可在独立分支经 Owner 拍板切换。

### 3.2 Gemini（`gemini` · Gemini 娘 · Google）

- **主视觉来源**：`lmy414/ai-chan-sheets` -> `设定图/10_Gemini娘`（主参考图 `原图_立绘_四角星猫耳.jpg`）
- **主题色锚**：`#7B5CD6`（星芒紫）
- **状态与语音配对**：`active` / `enabled: true`；声线原型为《原神》刻晴日语原声优（清亮干脆、效率果断、猫系机敏）
- **视觉身份锚点（Canonical Visual Anchors）**：
  1. **发型与瞳色**：紫蓝色蓬松超长发与呆毛、**红/金异色瞳（严禁左右镜像翻转）**；
  2. **标志兽耳与徽记**：紫蓝外粉内猫耳（`D02`）、猫尾（`D03`）、四角星徽记（`D01`）与发饰星饰（`D04`）；
  3. **服装四件套（`C01–C04`）**：露脐上衣、深藏青/紫白宽袖外披、短裤与衬裙、厚底鞋与长袜；
  4. **配饰**：金色腰链（`D05`）、大腿腿环（`D06`）；
  5. **推定面审定提示**：上游两张原始参考图实为同一正面立绘的不同分辨率副本（平均绝对差 `1.8`），因此 **`A02` 侧面与 `A03` 背面全部属于推定补全**，二次建模需重点审定。
- **MIT 备选参考体系（非主来源，不混用）**：`chen-006/meow-ai-arena` 收录了彩虹渐变发色猫耳体系 `Gemini_大` / `Gemini_小`、体素 `gemini_carbon` / `gemini_hydrogen` 与 `v2` 立绘差分，保留为未来纯 MIT 商用备选。

### 3.3 ChatGPT（`chatgpt` · GPT 娘 · OpenAI · 暂缓预留）

- **主视觉来源（严格排他）**：`chen-006/meow-ai-arena`（`art/portraits/GPT_大_Astra.png` & `art/portraits/GPT_小_Sol.png`，配合 `art/v2/expressions/Astra/` 经典礼服 v2 表情差分，并登记第 15 集新形象 `art/v2/portraits/GPT63.png` 为未来形态参考）
- **明确排除来源（Hard Exclusion）**：**严禁使用** `lmy414/ai-chan-sheets` 的 `#02_GPT娘_白龙娘` 与 `#13_GPT娘_Q版白紫龙娘`（已在 `chatgpt.yaml` 的 `excluded_sources` 与 `registry.py` 代码级强校验中写死拦截）。
- **主题色锚**：`#3FB984`（薄荷祖母绿）
- **状态与开关**：`deferred` / `enabled: false` / `feature_flag: enable_chatgpt_voice`；声线未拍板前严禁合成音频。
- **视觉身份锚点（Canonical Visual Anchors）**：
  1. **大姐形态 `GPT_大_Astra`（~25 岁，~7.5 头身）**：及膝丰盈微卷薄荷绿长发（浅薄荷高光）、绿色双眸、头侧大型祖母绿白边六瓣扭结发饰配缎面蝴蝶结、白色轻纱泡泡袖及踝长裙（前摆闭合及踝、无高开叉，端庄优雅）、祖母绿缎带腰封与绿金菱形流苏挂饰、白绿配色鞋履；
  2. **小妹形态 `GPT_小_Sol`（~10 岁，~4.7 头身）**：蓬松薄荷绿短发带呆毛与绿色丝带低双小辫、大绿眼、头侧同款大型六瓣扭结发饰与绿蝴蝶结、白色绿边水手领连衣裙 + 敞开穿着的绿色长袖针织开衫 + 白色过膝袜与绿色玛丽珍鞋；
  3. **礼仪与资产约束**：延续上游 `[MODESTY]` 约束（高领/端庄剪裁、无暴露开叉、无武器、纯净透明底轮廓），使用时必须逐字附带 `角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫` 及 `https://github.com/chen-006/meow-ai-arena`。

---

## 4. TTS 情绪标签与视觉表情差分映射规范

为使后续客户端（IDE 侧边栏立绘、桌面伴侣、配音视频自动字幕卡片）在播放任意 `aichan-tts` 语音条目时能无缝切换对应角色表情，定义统一情绪-表情映射表：

| 角色 | AiChan TTS `emotion` | `ai-chan-sheets` 8 表情槽位 | `meow-ai-arena` 12 格表情槽位 | 使用场景 |
| --- | --- | --- | --- | --- |
| `claude` | `calm` / `narrative` | `B02_表情_平静` | `01_常态` | 问候、开始任务、温和旁白 |
| `claude` | `gentle_control` / `thesis` | `B01_表情_自然微笑` | `08_思考` | 需用户审批、哲学命题停顿 |
| `claude` | `pleased` / `vivid` / `intimate` | `B06_表情_闭眼轻笑` | `02_开心` | 任务完成、评审通过、轻声独白 |
| `claude` | `warning` / `turning_point` / `punchline` | `B07_表情_认真` | `07_无语` / `04_生气` | 额度耗尽、构建报错、犀利转折 |
| `gemini` | `crisp` / `narrative` | `B01_表情_自然微笑` | `01_常态` | 问候、开始任务、高效推进 |
| `gemini` | `proud` / `vivid` / `punchline` | `B06_表情_闭眼轻笑` | `03_得意` | 任务完成、CI 全绿、猫系小得意 |
| `gemini` | `urgent` / `turning_point` | `B05_表情_鼓腮` | `06_震惊` / `08_思考` | 催促进度、等待审批、指出矛盾 |
| `gemini` | `serious` / `thesis` | `B07_表情_认真` | `04_生气` | 严重报错、额度耗尽、严肃结论 |
| `gemini` | `intimate` | `B04_表情_害羞` | `11_尴尬地笑` | 放软语气、真诚独白 |
| `chatgpt` | `calm`（预留） | —（禁用 `ai-chan-sheets`） | `01_常态`（`Astra`/`Sol`） | 声线拍板启用后的默认表情 |

---

## 5. 双仓全量 AI 娘图谱与新角色准入规范

除当前 3 位核心角色外，两大援引仓库共涵盖十余位主流模型娘形象。未来若 Owner 决定扩展新角色（如 DeepSeek 娘、Grok 娘、Qwen 娘等），须按以下对照表与四步准入闸门执行：

### 5.1 扩展角色双源对照参考

| 候选模型角色 | `ai-chan-sheets` 条目（非商用） | `meow-ai-arena` 体系（MIT 含署名） | 推荐默认准入策略 |
| --- | --- | --- | --- |
| DeepSeek 娘 | `#03` 鲸鱼娘（ZipZipPipe）；`#12`/`#14` 为 `unknown` | `DeepSeek_大/小`、v2 `DeepSeek`、体素 `deepseek` | 优先评估 `#03`（非商用）或 `meow` v2（MIT），禁选 `unknown` 条目 |
| Qwen（通义千问娘） | `#05` Qwen（ZipZipPipe） | `千问_大/小`、v2 `Qwen`、体素 `qwen` | 两者均合规，按是否需要 MIT 商用拍板其一 |
| Grok 娘 | `#09` 金发吸血鬼（ZipZipPipe） | `Grok_大/小`、v2 `Grok` | 同上，排他二选一 |
| Kimi 娘 | `#06` Moonshot（ZipZipPipe） | `Kimi_大/小`、v2 `Kimi`、体素 `kimi` | 同上，排他二选一 |
| GLM 娘 | `#01` 阔耳狐娘（ZipZipPipe） | `GLM_大/小`、v2 `GLM` | 同上，排他二选一 |
| MiniMax 娘 | `#08` 记者 / `#08B` 科幻导播（`CC BY-NC-SA`）；`#08C` `unknown` | v2 `MiniMax`（第 15 集增补） | 若选 `ai-chan-sheets` 须排除 `#08C` |
| MiMo 娘 | `#15` `@甶丶` 机能外套（`CC BY-NC`）；`#16` `unknown` | `MiMo_大/小`、v2 `MiMo` | 排除 `#16`（`unknown`） |
| 文心 / 豆包 | `#04` 文心（ZipZipPipe）、`#07` 豆包（ZipZipPipe） | `文心_大/小` & v2 `Ernie`；豆包仅含节目衍生差分 | 豆包原形象权利属权利人，接入前须单独合规审核 |
| LongCat / Mistral / Muse | `#17`、`#18`、`#19` 原图均记录 `unknown` | `early/` 龙猫、v2 `Mistral`、`early/` Muse（MIT） | 若需低风险合规，优先采用 `meow-ai-arena` MIT 体系 |

### 5.2 新角色接入四步准入 Spec

1. **排他选型与 Owner 拍板**：明确选定唯一主来源（`ai-chan-sheets` 或 `meow-ai-arena`），写入 `excluded_sources` 避免混用；
2. **版权闸门审查**：确认所选条目**非 `unknown` 授权**，在 [ai-chan-visual-citations-neon.md](ai-chan-visual-citations-neon.md) 与 [THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md) 登记精确作者与许可；
3. **YAML Schema 落地**：新增 `characters/<id>.yaml`，完整填写 `visual_reference`（`repo`、`entry`、`original_author`、`attribution_text`、`license`、`accent_color`、`canonical_anchors`、`expression_map`、`excluded_sources`、`alternative_sources`）；若声线未定，必须设为 `status: deferred`、`enabled: false` 与独立 `feature_flag`；
4. **测试与门禁覆盖**：在 `tests/test_registry_and_scripts.py` 增补署名与来源隔离断言，确保 `check_private.py`、`check_docs.py`、`pytest` 全绿。

---

## 6. 视觉配置 Schema 扩展（`characters/*.yaml`）

在保留既有必填字段向后兼容的前提下，`visual_reference` 支持以下结构化视觉规范字段（由 `aichan_tts.schemas.VisualReference` 与 `aichan_tts.registry` 解析校验，并通过 `aichan-tts list-characters --json` 暴露）：

```yaml
visual_reference:
  repo: "https://github.com/lmy414/ai-chan-sheets"
  entry: "11_Claude娘_Anthropic"
  original_author: "ZipZipPipe（胖次狐）"
  attribution_text: "..."
  license: "Non-commercial attribution required (ZipZipPipe / CC BY-NC-SA 4.0 sheets)"
  accent_color: "#C4622D"                 # 可选，6 位十六进制主题色锚
  canonical_anchors:                      # 可选，核对自上游设定板/提示词的核心视觉锚点列表
    - "橘色过膝长卷发、琥珀金下垂眼"
  expression_map:                         # 可选，TTS emotion -> 上游表情槽位映射
    calm: "B02_表情_平静"
  alternative_sources:                    # 可选，备选 MIT/社区来源登记（非主来源）
    - "https://github.com/chen-006/meow-ai-arena (art/portraits/Claude_特大_Fable.png, Claude_大_Opus.png)"
  excluded_sources: []                    # 显式排除的冲突来源（如 chatgpt 必含 ai-chan-sheets）
```

---

## 7. 验收标准（AC）

| 编号 | 验收条件 | 验证方式 |
| --- | --- | --- |
| **AC-V1** | 两大上游仓库（`lmy414/ai-chan-sheets` 与 `chen-006/meow-ai-arena`）均在独立援引文档、[THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md) 与 [characters/LICENSE.md](../../../characters/LICENSE.md) 中完成完整溯源、许可分级与强制署名登记 | `pytest` 断言 + `check_docs.py` |
| **AC-V2** | `claude.yaml` 绑定 `ai-chan-sheets` `#11`（色锚 `#C4622D`），`gemini.yaml` 绑定 `ai-chan-sheets` `#10`（色锚 `#7B5CD6`），两者均署名 `ZipZipPipe` | `CharacterRegistry.load()` + `pytest` |
| **AC-V3** | `chatgpt.yaml` 绑定 `meow-ai-arena`（`GPT_大_Astra` / `GPT_小_Sol`，色锚 `#3FB984`），逐字包含 `角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫`，且代码级拒绝 `ai-chan-sheets` | `CharacterRegistry.load()` + 篡改负面测试 |
| **AC-V4** | 三位角色均配置合法的 `accent_color`、`canonical_anchors` 与覆盖全部已声明情绪的 `expression_map`，且 `aichan-tts list-characters --json` 可直接输出 | `pytest` + CLI 冒烟 |
| **AC-V5** | 仓库内零第三方非授权立绘图片或版权音频拷贝，全量文档链接、命名后缀（`-neon.md`）与双语 README 校验通过 | `check_private.py` + `check_docs.py` |
