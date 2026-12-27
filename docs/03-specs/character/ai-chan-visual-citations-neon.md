# AI 娘形象第三方援引与版权溯源清单（Neon）

- 版本：v1.0（2026-12-26）
- 关联规范：[AI 娘形象与视觉引用规范 Spec](ai-chan-visual-spec-neon.md) · [语音数据与版权合规规范](../data/voice-data-compliance-spec-neon.md) · [THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md)
- 适用范围：本文件作为 **AiChan** 对外部开源 AI 娘视觉设定图、立绘、表情差分与体素形象体系的正式援引与版权溯源登记表，供本仓库及下游衍生项目统一查验授权边界与强制署名文案。

> [!IMPORTANT]
> **公开仓库零图像搬运原则**：本仓库仅保存文本化人设元数据、视觉锚点规范与外部来源链接（见 `characters/*.yaml`），**不直接复制或打包**第三方受限画作或品牌商标文件。第三方角色设计与衍生立绘不因本仓库代码采用 MIT 而改变其原有著作权归属与使用限制。

---

## 1. 援引来源总览

| 编号 | 援引仓库 | 定位与资产规模 | 核心作者 / 制作方 | 仓库许可与商用边界 | AiChan 采用定位 |
| --- | --- | --- | --- | --- | --- |
| **REF-01** | [lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets)（AI 娘设定图集） | 19 个角色条目、23 套横版完整设定板（含第 09 条腿环露肤变体），每套固定 22 项 1:1 原生像素素材（3 三视图 + 8 表情 + 4 服装 + 7 道具） | 原始形象主作者：[ZipZipPipe（胖次狐）](https://space.bilibili.com/4168597)；部分条目含 `@甶丶`、`@Immyxxr`、B 站“识知不失智”或未标注来源 | 设定图补全部分 `CC BY-NC-SA 4.0`（**严禁商用**，须保留署名）；原始立绘权利归各原作者，部分条目为 `unknown` | **Claude（#11）** 与 **Gemini（#10）** 的主视觉人设援引源；**严格排除**其 GPT 娘（#02、#13） |
| **REF-02** | [chen-006/meow-ai-arena](https://github.com/chen-006/meow-ai-arena)（AI 算法对抗大赛） | 第 10 集 22 张透明底立绘 + 13 套 12 格表情差分 + 8 位体素小人；第 11–15 集正式形象 v2 共 23 张大版 + 9 张小版 + 26 套表情差分（含 GPT-6.3 新形象 `GPT63`）、第 14 集服装与特别篇《名将杀》造型 | **角色形象设计参考：小叶子XIYZ（B 站）；美术和制作：喵了个猫了个咪了个猫** | 第 10 集起新形象随仓库以 **MIT 许可**公开（允许修改、再发布与商用，须保留版权与强制署名）；不含第 1–9 集 ZipZipPipe 旧图、小叶子XIYZ 原三视图、豆包原形象及《名将杀》原画 | **ChatGPT（GPT 娘：`GPT_大_Astra` / `GPT_小_Sol` 及 v2 `Astra`/`GPT63`）** 的唯一主视觉援引源；同时登记为 Claude/Gemini 的 MIT 备选参考体系 |

---

## 2. 援引一：`lmy414/ai-chan-sheets`（AI 娘设定图集）

- **仓库主页**：<https://github.com/lmy414/ai-chan-sheets>
- **版权记录页**：<https://github.com/lmy414/ai-chan-sheets/blob/main/%E7%89%88%E6%9D%83%E4%B8%8E%E6%8E%88%E6%9D%83.md>
- **仓库许可证**：`CC BY-NC-SA 4.0`（<https://github.com/lmy414/ai-chan-sheets/blob/main/LICENSE>），仅覆盖该仓库的非商业二次补全、提示词、拼板脚本与生成记录；**不代替也不覆盖原始立绘的著作权许可**。
- **核心工艺特征**：每套设定板固定由 `01_三视图`（正面/左侧/背面 3 张）、`02_表情`（8 种拆分表情）、`03_服装`（4 件脱下摆放单品）与 `04_道具细节`（7 项独立道具/饰品）共 22 张独立素材组成，以 1:1 原生像素拼接（标准板宽 10,596–16,152 px，新增紧致版 `compact` 网格为 11,300 × 7,090 px）。凡原图仅提供单面立绘的条目，侧背面、新表情与被遮挡结构均属模型推定补全（记录于各条目 `制作清单.json` 的 `unseen_design`）。

### 2.1 全量 19 条目（23 套设定板）溯源与授权分级表

| 编号 | 角色目录 / 形态 | 对应模型品牌 | 原作署名（据上游记录） | 原作授权状态 | AiChan 引用状态 |
| --- | --- | --- | --- | --- | --- |
| `01` | `01_智谱GLM娘_阔耳狐娘` | 智谱 / GLM | ZipZipPipe（胖次狐） | 署名非商用（补全 `CC BY-NC-SA 4.0`） | 未来扩展候选 |
| `02` | `02_GPT娘_白龙娘` | OpenAI | ZipZipPipe（胖次狐） | 署名非商用 | **明确排除**（ChatGPT 改用 REF-02） |
| `03` | `03_DeepSeek娘_鲸鱼娘` | DeepSeek | ZipZipPipe（基于上善无形二创） | 署名非商用 | 未来扩展候选 |
| `04` | `04_文心一言娘`（蓝发轮椅少女） | 百度 | ZipZipPipe（胖次狐） | 署名非商用 | 未来扩展候选 |
| `05` | `05_通义千问娘_Qwen` | 阿里 | ZipZipPipe（胖次狐） | 署名非商用 | 未来扩展候选 |
| `06` | `06_Kimi娘_Moonshot` | 月之暗面 | ZipZipPipe（胖次狐） | 署名非商用 | 未来扩展候选 |
| `07` | `07_豆包Seed娘`（紫发高马尾） | 字节跳动 | ZipZipPipe（胖次狐） | 署名非商用 | 未来扩展候选 |
| `08` | `08_MiniMax娘_海螺AI`（记者 / 科幻导播 / 章鱼风衣 3 套） | MiniMax | 记者：ZipZipPipe；科幻导播：`@甶丶`（pixiv 72492206）；章鱼风衣：未标注 | 记者：署名非商用；科幻导播：`CC BY-NC-SA 4.0`；章鱼风衣：`unknown` | 未来扩展候选（章鱼风衣受限） |
| `09` | `09_Grok娘_xAI`（金发吸血鬼 + 腿环露肤版） | xAI | ZipZipPipe（胖次狐）；变体社区贡献 `@juanhanyu` | 署名非商用 | 未来扩展候选（基础版优先） |
| `10` | **`10_Gemini娘`（四角星猫耳）** | **Google** | **ZipZipPipe（胖次狐）** | **署名非商用（补全 `CC BY-NC-SA 4.0`）** | **当前主采用（`characters/gemini.yaml`）** |
| `11` | **`11_Claude娘_Anthropic`（橘发与菊花纹）** | **Anthropic** | **ZipZipPipe（胖次狐）** | **署名非商用（补全 `CC BY-NC-SA 4.0`）** | **当前主采用（`characters/claude.yaml`）** |
| `12` | `12_DeepSeek娘_Q版冬装`（冬装小肥鱼 / 2 共 2 套） | DeepSeek | 未标注 | `unknown` | 风险受限，不直接采用 |
| `13` | `13_GPT娘_Q版白紫龙娘` | OpenAI | 未标注 | `unknown` | **明确排除**（ChatGPT 改用 REF-02） |
| `14` | `14_DeepSeek娘_Claude工牌工作服` | DeepSeek | 未标注 | `unknown` | 风险受限，不直接采用 |
| `15` | `15_MiMo兔娘_甶丶_机能外套` | 小米 / MiMo | `@甶丶` | `CC BY-NC`（署名、非商用） | 未来扩展候选 |
| `16` | `16_MiMo兔娘_Immyxxr_女仆装` | 小米 / MiMo | `@Immyxxr` | `unknown` | 风险受限，待确认授权 |
| `17` | `17_LongCat娘_美团龙猫_现代外套` | 美团 / LongCat | `@甶丶`（用户指定关系） | `unknown` | 风险受限，待确认授权 |
| `18` | `18_Mistral娘_法棍猫猫` | Mistral AI | ZipZipPipe（胖次狐） | 原图许可记录为 `unknown` | 风险受限，待确认授权 |
| `19` | `19_Muse娘_Meta_AI`（机能外套 / 雪鸮居家 2 套） | Meta AI / Muse | 初版作品页署名 B 站“识知不失智”；雪鸮居家未标注 | `unknown`（宣传图注“欢迎二创”） | 风险受限，待确认授权 |

### 2.2 REF-01 合规约束

1. **严格非商用**：凡引用 `lmy414/ai-chan-sheets` 中 ZipZipPipe 或 `CC BY-NC` / `CC BY-NC-SA 4.0` 条目的产物，不得用于任何商业变现或付费分发（原作者声明见 [B 站二创开放说明](https://www.bilibili.com/video/BV1bARXBYEZz/) 与 [Pixiv 署名非商用声明](https://www.pixiv.net/artworks/148186519)）。
2. **强制署名**：必须同时署名原始画师（如 `ZipZipPipe（胖次狐）`，B 站主页 <https://space.bilibili.com/4168597>）与设定图集仓库 <https://github.com/lmy414/ai-chan-sheets>。
3. **品牌发饰与商标免责**：设定中对应公司标志形态的头饰（菊花、四角星等）未经对应科技公司授权，如权利方要求撤下须及时移除或替换。
4. **`unknown` 授权条目闸门**：表格中授权为 `unknown` 的条目（#08C、#12、#13、#14、#16、#17、#18、#19）在未取得原作者明确许可前，禁止纳入 AiChan 默认激活角色库。

---

## 3. 援引二：`chen-006/meow-ai-arena`（AI 算法对抗大赛）

- **仓库主页**：<https://github.com/chen-006/meow-ai-arena>
- **署名与致谢锚点**：<https://github.com/chen-006/meow-ai-arena#%E7%BD%B2%E5%90%8D%E4%B8%8E%E8%87%B4%E8%B0%A2>
- **美术与角色索引页**：
  - 立绘、表情差分与提示词：<https://github.com/chen-006/meow-ai-arena/blob/main/art/README.md>
  - 第 11–15 集正式形象 v2：<https://github.com/chen-006/meow-ai-arena/blob/main/art/v2/README.md>
  - 体素小人（`.glb` / `.json` / 预览图）：<https://github.com/chen-006/meow-ai-arena/blob/main/characters/README.md>
  - 署名明细：<https://github.com/chen-006/meow-ai-arena/blob/main/characters/CREDITS.md>
- **仓库许可证**：**MIT 许可**（<https://github.com/chen-006/meow-ai-arena/blob/main/LICENSE>），覆盖第 10 集起节目组公开的新版立绘、表情差分、体素小人与生图提示词，允许自由使用、修改、再发布及商业用途，**前提是保留原许可声明与下方逐字署名**。

### 3.1 法定强制署名原文（必须逐字保留）

> **中文署名**：`角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫`（附仓库链接：<https://github.com/chen-006/meow-ai-arena>）
>
> **English Credit**: `Character design reference: 小叶子XIYZ (Bilibili); art and production: 喵了个猫了个咪了个猫` (`https://github.com/chen-006/meow-ai-arena`)

### 3.2 资产体系与角色覆盖清册

| 资产目录 | 阶段 / 剧集 | 资产规格与覆盖角色 | 许可与特殊说明 |
| --- | --- | --- | --- |
| `art/portraits/` & `art/expressions/` | 第 10 集《纸上谈兵》 | 22 张透明底立绘（1672×941，人物高 927 px）：`GPT_大_Astra`、`GPT_小_Sol`、`Claude_特大_Fable`、`Claude_大_Opus`、`Claude_小`、`Gemini_大/小`、`DeepSeek_大/小`、`Kimi_大/小`、`千问_大/小`、`文心_大/小`、`GLM_大/小`、`Grok_大/小`、`MiMo_大/小`、`军需官`；13 位角色各 12 张 768×768 表情差分 + 512×512 方/圆头像 | **MIT**（含强制署名）；`GPT_大_Astra` 与 `GPT_小_Sol` 为本仓库 **ChatGPT 唯一主视觉来源** |
| `art/v2/portraits/` & `art/v2/expressions/` | 第 11–15 集正式形象 v2 | 23 张大版立绘（首批 10 位 `Opus`/`Fable`/`DeepSeek`/`Gemini`/`Kimi`/`GLM`/`Grok`/`Qwen`/`MiMo`/`Ernie` + 第 13 集 `Haiku`/`Sonnet`/`Luna`/`Terra` + 第 15 集 `MiniMax`/`Motif`/`Cohere`/`K2`/`Sarvam`/`Mistral`/`Helium`/`Opus56` + GPT-6.3 新形象 `GPT63.png`）、9 张小版立绘、26 套 12 格表情差分（含 `expressions/Astra/` 经典礼服 v2 差分与 `expressions/GPT63/`） | **MIT**（含强制署名）；**例外**：`expressions/Doubao/` 仅含节目衍生差分，豆包原形象权利属其权利人 |
| `characters/` | 第 10 / 11 / 15 集 | Q 版大头体素小人（`.glb` + `.json` + 1024×1024 正面/斜 45° 预览图），如 `sol`、`fable`、`gemini_carbon`、`gemini_hydrogen`、`deepseek`、`qwen`、`kimi`、`ernie` 及 `boomerang/`（13 位）、`fight/` | **MIT**（含强制署名）；体素小人**不使用**各家公司商标图形 |
| `art/outfits/elevator/` & `art/outfits/mingjiangsha/` | 第 14 集 & 特别篇《名将杀》 | 职场两套换装（格子衫老员工 / 西装新人）；《名将杀》武将造型与蒙面造型 | **MIT**；《名将杀》衣甲/兵器参考官方武将原画，原画权利归《名将杀》 |
| `art/early/` | 第 1、4、6、7 集 | 节目组早期原创透明立绘（龙猫、阶跃、混元、盘古、dots、Mercury、Muse、SolUF、V4Pro、神秘模型） | **MIT**；不含第 1–9 集 ZipZipPipe 旧形象与小叶子XIYZ 原三视图 |

### 3.3 REF-02 四项明确排除项（不适用 MIT）

1. **第 1–9 集旧头像（`renderer/assets/avatars/`）**：源自 ZipZipPipe 等画师旧图，沿用原作者非商用协议，**不适用 MIT**。
2. **生图任务单中提到的第三方原始参考图（`refs/tri_*.jpg`、`refs/logo_*.png`）**：小叶子XIYZ 原三视图及各科技公司商标图，上游仓库未收录，本仓库亦不得收录。
3. **豆包（Doubao）原形象**：原形象著作权归其权利人，仅节目衍生表情差分随上游提供。
4. **品牌与商标免责**：角色名中的模型名、公司名（Anthropic/Claude、Google/Gemini、OpenAI/ChatGPT 等）及发饰造型均属各自权利人所有，仅作对应指代，不代表任何官方认可或合作。

---

## 4. 下游引用与自动透传模板

### 4.1 文档 / 视频简介标准署名模板

```markdown
- Claude / Gemini 角色形象参考：原始作者 ZipZipPipe（胖次狐，https://space.bilibili.com/4168597），设定图集参考 lmy414/ai-chan-sheets（https://github.com/lmy414/ai-chan-sheets，#11 Claude 娘 / #10 Gemini 娘，CC BY-NC-SA 4.0，仅限非商业使用并保留署名）。
- ChatGPT（GPT 娘）角色形象参考：角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫（https://github.com/chen-006/meow-ai-arena，MIT 许可）。
```

### 4.2 管线输出清单（`manifest.json`）自动透传规则

每次运行 `aichan-tts build-pack` 或 `aichan-tts synth-line` 生成本地输出目录时，管线必须自动把所涉角色在 `characters/<id>.yaml` 中声明的 `visual_reference.repo`、`entry`、`original_author`、`attribution_text`、`license` 写入 `manifest.json` 的 `attributions` 字段，确保任何下游消费方（IDE 插件、字幕视频工具、桌面伴侣）均不会遗失署名信息。
