# Third-Party Notices & Intellectual Property Compliance

Code, configuration schemas, workflow documentation, and original voice-line scripts written for **AiChan** are licensed under the [MIT License](LICENSE).

Third-party character design references, voice archetypes, and brand trademarks are **not** transferred under MIT and remain the property of their respective rights holders.

## 1. Character Visual & Persona References

For the complete 19-entry / 23-sheet catalog of `ai-chan-sheets`, the full episode-10 & v2 portrait/expression/voxel inventory of `meow-ai-arena`, license-risk tiers, and emotion-to-expression bindings, see:

- **Full Visual Citations & Attribution Registry**: [docs/03-specs/character/ai-chan-visual-citations-neon.md](docs/03-specs/character/ai-chan-visual-citations-neon.md)
- **AI-Chan Character Visual Spec**: [docs/03-specs/character/ai-chan-visual-spec-neon.md](docs/03-specs/character/ai-chan-visual-spec-neon.md)

| Character | Reference Source | Attribution & License Terms | Included Assets in This Repo |
| --- | --- | --- | --- |
| **Claude (Claude娘)** | [lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) (`11_Claude娘_Anthropic`) | Character design & original illustration copyright belongs to **ZipZipPipe（胖次狐）** (<https://space.bilibili.com/4168597>). Reference sheet completions in `ai-chan-sheets` (19 entries / 23 sheets total) are non-commercial derivative works under `CC BY-NC-SA 4.0`. **Non-commercial use only; retain author attribution.** | Text persona metadata, visual anchors, expression map, and external links only (no third-party artwork copied). |
| **Gemini (Gemini娘)** | [lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) (`10_Gemini娘`) | Character design & original illustration copyright belongs to **ZipZipPipe（胖次狐）** (<https://space.bilibili.com/4168597>). Reference sheet completions in `ai-chan-sheets` are non-commercial derivative works under `CC BY-NC-SA 4.0`. **Non-commercial use only; retain author attribution.** | Text persona metadata, visual anchors, expression map, and external links only (no third-party artwork copied). |
| **ChatGPT (GPT娘, voice deferred)** | [chen-006/meow-ai-arena](https://github.com/chen-006/meow-ai-arena#%E7%BD%B2%E5%90%8D%E4%B8%8E%E8%87%B4%E8%B0%A2) (`art/portraits/GPT_大_Astra.png`, `GPT_小_Sol.png`, `art/v2/expressions/Astra/`, `art/v2/portraits/GPT63.png`) | **角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫**（仓库：<https://github.com/chen-006/meow-ai-arena>，第 10 集起新版立绘/差分/体素采用 MIT 许可；不含第 1–9 集旧图、原三视图与豆包原形象）。Explicitly does **not** use `ai-chan-sheets` GPT designs (`#02`, `#13`). | Text persona metadata, visual anchors, expression map, and external links only; voice synthesis is disabled by default (`enable_chatgpt_voice=false`). |

## 2. Voice Archetype & Zero-Shot BYOR Policy

- **Claude voice archetype**: Makima (*Chainsaw Man*, Japanese original VA reference).
- **Gemini voice archetype**: Keqing (*Genshin Impact*, Japanese original VA reference).

**Strict Public Repository Boundary:**

1. This repository **never stores or distributes** copyrighted anime/game voice clips, extracted game assets, commercial voice-actor recordings, or fine-tuned voice-cloning model weights (`*.wav`, `*.mp3`, `*.ogg`, `*.ckpt`, `*.pth`, `*.safetensors`, `refs_local/`).
2. Automated hygiene checks (`tools/repo/check_private.py`) fail CI if any reference audio or model weight file is tracked by Git.
3. Users choosing local zero-shot cross-lingual synthesis (BYOR: Bring Your Own Reference) are solely responsible for ensuring their local reference clips comply with applicable copyright, publicity/voice rights, and strictly non-commercial personal research or fan-work terms.
4. For CI tests and clean copyright-free local previews, AiChan ships a deterministic synthetic `mock` provider and copyright-free OS/neural fallback adapters (`macos-say`, `edge-tts`) that require zero third-party voice-actor samples.

## 3. Trademarks, Brand Ornaments & Takedown

- Names and brand-resembling ornaments such as **Claude** / **Anthropic** (chrysanthemum mark), **Gemini** / **Google** (four-pointed star mark), **ChatGPT** / **OpenAI** (six-fold knot badge), **Chainsaw Man**, and **Genshin Impact** belong to their respective owners and are referenced solely to identify model/character personas without implying endorsement or affiliation.
- Original ZipZipPipe reuse notices: [Bilibili announcement](https://www.bilibili.com/video/BV1bARXBYEZz/) and [Pixiv attribution/non-commercial terms](https://www.pixiv.net/artworks/148186519). The verbatim MIT License text of `chen-006/meow-ai-arena` is preserved in [characters/LICENSE.md](characters/LICENSE.md).
- If any rights holder believes any reference, text, ornament description, or link in this repository is inappropriate, please open a [Voice / Compliance Issue](https://github.com/kurin0u0/AiChan/issues/new?template=0-voice-issue.yml) and we will promptly remove or amend it.
