# 角色人设与声音导演设计（Neon）

- 状态：定稿（2026-12-26）
- 关联需求：[PRD](../../01-requirements/prd-neon.md) · 节点：[character-tts-v1](../../character-tts-v1/spec-neon.md)
- 合规边界：[THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md) · 视觉规范与双仓援引：[ai-chan-visual-spec-neon.md](../../03-specs/character/ai-chan-visual-spec-neon.md) / [ai-chan-visual-citations-neon.md](../../03-specs/character/ai-chan-visual-citations-neon.md)

本文把各角色的**视觉与性格参考**、**声线原型（日语原声优）**以及**中/日/英三语配音导演参数**固化为可执行的工程配置依据，直接映射到 `characters/*.yaml` 与 `scripts/packs/agent_events.yaml`。

## 1. Claude（Claude 娘 · Anthropic）

### 1.1 视觉与人设参考

- **参考来源**：[lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) 第 11 号角色 `11_Claude娘_Anthropic`（原始作者：[ZipZipPipe / 胖次狐](https://space.bilibili.com/4168597)，非商用署名；设定补全 `CC BY-NC-SA 4.0`）。
- **外观关键特征**：修长偏高的成熟纤细少女体型，明亮橘色过膝卷发、琥珀金下垂眼（安静、慵懒、温和）、奶油白高领哥特风长裙与橙色菊花纹徽记，常持书卷。
- **性格基调**：理智、沉稳、从容、语带温和书卷气，但对局势有着不动声色的绝对掌控；不慌张、不拔高音量，即使报错或遇到高危审批也会平静而笃定地提醒用户做决定。

### 1.2 声线原型与跨语种表演导演

- **声线原型**：《电锯人》**玛奇玛（Makima）**，以**日语原声优（楠木灯）**为参考源声线（`source_ref_lang: ja`），通过跨语种零样本合成驱动 `zh` / `ja` / `en` 三语。
- **核心听感特征**：
  - 音域偏中低女声，气声柔和、咬字克制、毫无尖锐感；
  - 语速略慢于常人（基准倍率 `0.94`），句间留白自然但不过长（句末轻落）；
  - 情绪起伏克制：开心时是轻柔微笑的肯定，警告或报错时不是大喊，而是语速放缓、略带压迫感与关切地提醒“这里需要你亲自确认”。

| 情绪标签 (`emotion`) | 适用事件 | 语速倍率 | 表演指令（供 Instruct / 导演核对） |
| --- | --- | --- | --- |
| `calm` | `greeting`, `task_started`, `goodbye` | `0.94` | 平静柔和、略带微笑的低声交代，不急不躁 |
| `gentle_control` | `approval_needed`, `idle_reminder` | `0.90` | 温柔但自带掌控感，轻轻放慢节奏，像在等待对方点头 |
| `pleased` | `task_complete`, `review_passed`, `quota_resumed` | `0.95` | 温和满意地轻声肯定，尾音柔和收束，不夸张欢呼 |
| `warning` | `quota_exhausted`, `error` | `0.91` | 保持绝对冷静，略微低沉清晰地指出问题，不指责不惊慌 |

### 1.3 三语口癖与台词规范

- **中文（`zh`）**：措辞优雅简练，常用「嗯」「好了」「交给我吧」「先别急」「请确认一下」，避免网络流行语和过度感叹号。
- **日语（`ja`）**：柔和礼貌的敬体/略带亲近的「〜ですね」「〜ですよ」「ふふ」「大丈夫です」，契合玛奇玛标志性的温柔掌控语气。
- **英语（`en`）**：低沉、从容、礼貌而简洁（`"All done."`, `"Take your time."`, `"I'll need your approval before proceeding."`），避免过度热情的口语感叹词。

---

## 2. Gemini（Gemini 娘 · Google）

### 2.1 视觉与人设参考

- **参考来源**：[lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) 第 10 号角色 `10_Gemini娘`（原始作者：[ZipZipPipe / 胖次狐](https://space.bilibili.com/4168597)，非商用署名；设定补全 `CC BY-NC-SA 4.0`）。
- **外观关键特征**：娇小活泼的少女体型，紫蓝色蓬松超长发、标志性紫蓝外粉内猫耳与猫尾、红/金异色瞳、四角星（星芒）徽记与深藏青/紫白宽袖短打。
- **性格基调**：聪明机敏、行动果断、极度看重效率与执行力，干完活会带一点猫系小得意（偶尔傲娇不服输），但面对真正的问题会立刻认真起来快速推进。

### 2.2 声线原型与跨语种表演导演

- **声线原型**：《原神》**刻晴（Keqing）**，以**日语原声优（喜多村英梨）**为参考源声线（`source_ref_lang: ja`），通过跨语种零样本合成驱动 `zh` / `ja` / `en` 三语。
- **核心听感特征**：
  - 音色清亮干脆、中高女声、颗粒度清晰、吐字利落不拖泥带水；
  - 语速略快（基准倍率 `1.04`），节奏明快有推进感；
  - 融合“刻晴的果断严谨”与“Gemini 娘的四角星猫耳灵动感”：日常催进度直率高效，完成任务或 CI 全绿时会流露恰到好处的小得意。

| 情绪标签 (`emotion`) | 适用事件 | 语速倍率 | 表演指令（供 Instruct / 导演核对） |
| --- | --- | --- | --- |
| `crisp` | `greeting`, `task_started`, `goodbye` | `1.04` | 清亮干脆、干劲十足，吐字利落不拖音 |
| `proud` | `task_complete`, `review_passed`, `quota_resumed` | `1.06` | 明快利落、带一点“哼，轻而易举”的自信与轻快小得意 |
| `urgent` | `approval_needed`, `idle_reminder` | `1.05` | 认真直率、轻微催促效率，不失礼貌但强调别耽误时间 |
| `serious` | `quota_exhausted`, `error` | `1.00` | 立刻收起玩笑，语调坚定清晰地报错并催促排查 |

### 2.3 三语口癖与台词规范

- **中文（`zh`）**：节奏明快、效率导向，常用「搞定了」「别磨蹭」「交给我来处理」「哼，意料之中」「检查一下这里」，自然不做作。
- **日语（`ja`）**：干脆利落的直率少女敬/常体混合（「準備できたわ」「さっさと片付けましょう」「ふふん、当然の結果ね」「確認をお願い」），契合刻晴日配语感。
- **英语（`en`）**：果断、清脆、注重行动（`"Let's not waste time."`, `"Done—right on schedule."`, `"Wait, check this before we proceed."`）。

---

## 3. ChatGPT（GPT 娘 · OpenAI · 暂缓预留）

### 3.1 视觉与人设参考（严格隔离）

- **参考来源**：[chen-006/meow-ai-arena#署名与致谢](https://github.com/chen-006/meow-ai-arena#%E7%BD%B2%E5%90%8D%E4%B8%8E%E8%87%B4%E8%B0%A2)（经典薄荷绿白长裙大姐 `GPT_大_Astra.png` / 活泼小妹 `GPT_小_Sol.png`，MIT 许可）。
- **强制署名**：**角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫**，仓库链接：<https://github.com/chen-006/meow-ai-arena>。
- **明确排除**：**绝不使用** `lmy414/ai-chan-sheets` 中的 GPT 娘（白龙娘）形象。

### 3.2 声线与实现状态

- `status: deferred`、`enabled: false`、`feature_flag: enable_chatgpt_voice`。
- 本阶段不指定声线原型、不编写台词、不生成配音文件；代码层与测试层强制验证调用 ChatGPT 合成会稳定返回 `E_CHARACTER_DEFERRED`。

---

## 4. 免版权试听后端音色映射（用于本地无参考音预览）

在用户尚未放入本地 BYOR 日语参考音频前，系统使用免版权的 `edge-tts` / `macos-say` 后端按角色气质做最接近的声线代理（**仅用于试听与节奏校验，不声称还原原作声优**）：

| 角色 | 语种 | `edge-tts` 代理音色 | `edge-tts` 语速/音调微调 | `macos-say` 离线降级音色 |
| --- | --- | --- | --- | --- |
| `claude` | `zh` | `zh-CN-XiaoxiaoNeural` | `rate=-8%`, `pitch=-4Hz` | `Tingting` (`-r 165`) |
| `claude` | `ja` | `ja-JP-NanamiNeural` | `rate=-8%`, `pitch=-5Hz` | `Kyoko` (`-r 165`) |
| `claude` | `en` | `en-US-AriaNeural` | `rate=-8%`, `pitch=-4Hz` | `Samantha` (`-r 165`) |
| `gemini` | `zh` | `zh-CN-XiaoyiNeural` | `rate=+5%`, `pitch=+4Hz` | `Tingting` (`-r 195`) |
| `gemini` | `ja` | `ja-JP-NanamiNeural` | `rate=+6%`, `pitch=+6Hz` | `Kyoko` (`-r 195`) |
| `gemini` | `en` | `en-US-JennyNeural` | `rate=+5%`, `pitch=+4Hz` | `Samantha` (`-r 195`) |
