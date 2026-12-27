# AiChan

**Character TTS voiceover pipeline and AI Agent voice packs for Claude-chan and Gemini-chan.**

English · [简体中文](README.zh-CN.md)

AiChan is an open-source, compliance-first TTS dubbing pipeline and tri-lingual (`zh` / `ja` / `en`) AI Agent voice pack builder. It lets you synthesize custom dialogue scripts or ready-to-use coding-agent event voiceovers (task complete, quota limit reached, approval needed, build failed, and more) with consistent persona direction, pronunciation lexicons, and `-16 LUFS` studio mastering.

> [!IMPORTANT]
> **Compliance & Copyright Boundary (BYOR):** This public repository ships code, specs, character persona profiles, tri-lingual scripts, mastering tools, and copyright-free preview/test providers only. It **never** includes copyrighted anime/game voice clips or derived voice-cloning weights. For personal non-commercial zero-shot voice cloning from Japanese reference audio, place your local clips in gitignored `refs_local/`.

## Characters & Personas

| Character | Status | Visual / Persona Reference | Voice Archetype (JP Source -> ZH/JA/EN Cross-Lingual) |
| --- | --- | --- | --- |
| **Claude (Claude-chan)** | Active | [ai-chan-sheets #11](https://github.com/lmy414/ai-chan-sheets) (ZipZipPipe, non-commercial attribution) | Makima (*Chainsaw Man*, JP VA archetype: calm, soft-spoken, gently commanding) |
| **Gemini (Gemini-chan)** | Active | [ai-chan-sheets #10](https://github.com/lmy414/ai-chan-sheets) (ZipZipPipe, non-commercial attribution) | Keqing (*Genshin Impact*, JP VA archetype: crisp, decisive, energetic, subtle pride) |
| **ChatGPT (GPT-chan)** | Deferred (`enabled: false`) | [meow-ai-arena](https://github.com/chen-006/meow-ai-arena#%E7%BD%B2%E5%90%8D%E4%B8%8E%E8%87%B4%E8%B0%A2) (小叶子XIYZ / 喵了个猫了个咪了个猫, MIT; not `ai-chan-sheets`) | TBD — gated behind feature flag `enable_chatgpt_voice=false` |

## What It Does

- **General Character TTS Pipeline:** Batch-dub arbitrary `zh` / `ja` / `en` scripts with character presets, emotion tags, and a technical pronunciation lexicon (`API`, `PR`, `Token`, `GitHub`, `refiLLMe`, etc.).
- **Built-in AI Agent Voice Pack:** 60 ready-to-synthesize lines (10 agent lifecycle events x 2 active characters x 3 languages) with structured `manifest.json` outputs for IDE hooks or companion tools.
- **Expressive Apple Silicon MLX & Cross-Lingual Adapters:** Native in-process `mlx-qwen3-tts` via `mlx-audio` (`Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` for studio-grade emotional acting with zero copyrighted reference clips, plus `Qwen3-TTS-12Hz-1.7B-Base-8bit` for BYOR zero-shot cloning — zero PyTorch, faster than real time on M4), pluggable local HTTP adapters for `GPT-SoVITS`, `CosyVoice 2`, and `Fish-Speech`, and lightweight `edge-tts`, `macos-say`, and CI `mock` providers.
- **Broadcast-Style Audio Mastering:** Automated `ffmpeg` silence trimming, EBU R128 loudness normalization (`-16 LUFS`, `-1.5 dBTP`), multi-format export (`wav`, `mp3`, `ogg`), atomic writes, and SHA-256 idempotent caching.
- **Big-Tech Compliance Gates:** Automated privacy, secret, and copyrighted-audio leak blocking (`check_private.py`), bilingual doc verification (`check_docs.py`), and full spec-driven documentation.

## What It Does Not Do

- **No copyrighted audio redistribution:** No anime/game voice extracts, voice-actor datasets, or cloned model weights are shipped in Git or Releases.
- **No ChatGPT voice synthesis yet:** ChatGPT voice synthesis is intentionally deferred and refused with `E_CHARACTER_DEFERRED` until Owner selects a voice archetype.
- **No silent remote uploads:** Local zero-shot adapters target localhost endpoints by default and never upload your private scripts or reference audio to third-party servers without explicit provider choice.

## Quick Start

Implementation is tracked under node [character-tts-v1](docs/character-tts-v1/spec-neon.md). Once installed in a local virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Validate repo hygiene, character registry, and voice scripts
python3 tools/repo/check_private.py
python3 tools/docs/check_docs.py
aichan-tts validate-scripts

# Build tri-lingual preview voice pack with copyright-free provider
aichan-tts build-pack --pack scripts/packs/agent_events.yaml --provider edge-tts --formats wav,mp3

# Run expressive Apple Silicon MLX Qwen3-TTS narration (VoiceDesign, zero copyrighted refs needed)
pip install -e ".[mlx]"
aichan-tts build-pack --pack scripts/examples/charades_readme_dramatic.yaml --provider mlx-qwen3-tts --formats wav,mp3 --stitch

# Or initialize gitignored BYOR folder and run Qwen3-TTS Base zero-shot voice cloning from local JP refs
aichan-tts init-local-refs
aichan-tts validate-refs --manifest refs_local/refs_manifest.yaml
aichan-tts build-pack --pack scripts/examples/charades_readme_dramatic.yaml --provider mlx-qwen3-tts --mlx-mode voice-clone --refs-manifest refs_local/refs_manifest.yaml --formats wav,mp3 --stitch
```

## Roadmap

- [x] **Governance & Contract Specs:** Establish `refiLLMe`-compliant workflow, compliance gates, PRD, persona design, and `character-tts-v1` 9-doc contract.
- [x] **Core Pipeline & Voice Packs:** Ship character registry, 60 tri-lingual agent event lines, pronunciation lexicon, BYOR validator, `ffmpeg` mastering, and pluggable TTS providers.
- [x] **Local E2E Verification & Pre-Release:** Run full test suite, generate audible `zh`/`ja`/`en` voice packs locally, complete AC sign-off and pre-release report.
- [ ] **ChatGPT Voice Archetype (Future):** Select ChatGPT voice direction, enable behind `enable_chatgpt_voice`, and add ChatGPT tri-lingual scripts.

## Documentation & Governance

- [AI-Chan Character Visual Spec](docs/03-specs/character/ai-chan-visual-spec-neon.md) & [Visual Citations Registry](docs/03-specs/character/ai-chan-visual-citations-neon.md) — Canonical visual anchors, emotion-to-expression bindings, license tiers, and full citations for `lmy414/ai-chan-sheets` and `chen-006/meow-ai-arena`.
- [Documentation Index](docs/README.md) — Workflow, PRD, design proposals, specs, ADRs, self-review logs, and release reports.
- [Contributing Guide](CONTRIBUTING.md) & [Agent Rules](AGENTS.md) — Branching, commit suffixes, node 9-doc discipline, and compliance red lines.

## License & Attribution

- Original code, specs, and scripts are licensed under [MIT](LICENSE).
- Third-party character visual references follow their respective terms (ZipZipPipe / `ai-chan-sheets` non-commercial attribution for Claude & Gemini; **角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫** from [meow-ai-arena](https://github.com/chen-006/meow-ai-arena) for ChatGPT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for complete details.
