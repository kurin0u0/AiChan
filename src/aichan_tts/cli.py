"""Command-line interface for AiChan TTS voiceover pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from aichan_tts.errors import AiChanError
from aichan_tts.pipeline import build_voice_pack, synthesize_single_line
from aichan_tts.providers import PROVIDER_NAMES, VALID_MLX_MODES
from aichan_tts.reference_validator import (
    init_local_refs_scaffold,
    load_refs_manifest,
    validate_reference_entry,
)
from aichan_tts.registry import CharacterRegistry, load_voice_pack, repo_root
from aichan_tts.schemas import SUPPORTED_FORMATS, SUPPORTED_LANGS, MasteringConfig
from aichan_tts.text_normalizer import PronunciationLexicon


def _parse_csv(raw: str | None) -> set[str] | None:
    if not raw:
        return None
    values = {part.strip().lower() for part in raw.split(",") if part.strip()}
    return values or None


def _parse_formats(raw: str) -> tuple[str, ...]:
    items = tuple(part.strip().lower() for part in raw.split(",") if part.strip())
    if not items:
        raise AiChanError("E_SCHEMA_INVALID", "at least one output format is required")
    for fmt in items:
        if fmt not in SUPPORTED_FORMATS:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"unsupported format '{fmt}' (supported: {', '.join(SUPPORTED_FORMATS)})",
            )
    return items


def _cmd_list_characters(args: argparse.Namespace) -> int:
    registry = CharacterRegistry.load()
    profiles = registry.all()
    if args.json:
        payload = [
            {
                "id": p.id,
                "display_name": p.display_name,
                "status": p.status,
                "enabled": p.enabled,
                "feature_flag": p.feature_flag,
                "archetype": p.archetype,
                "source_ref_lang": p.source_ref_lang,
                "supported_langs": list(p.supported_langs),
                "visual_reference": {
                    "repo": p.visual_reference.repo,
                    "entry": p.visual_reference.entry,
                    "original_author": p.visual_reference.original_author,
                    "attribution": p.visual_reference.attribution_text,
                    "license": p.visual_reference.license,
                    "accent_color": p.visual_reference.accent_color,
                    "canonical_anchors": list(p.visual_reference.canonical_anchors),
                    "expression_map": dict(p.visual_reference.expression_map),
                    "alternative_sources": list(p.visual_reference.alternative_sources),
                    "excluded_sources": list(p.visual_reference.excluded_sources),
                },
            }
            for p in profiles
        ]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    for p in profiles:
        state = "ACTIVE" if p.enabled else f"DEFERRED (flag={p.feature_flag})"
        print(f"- {p.id} ({p.display_name}) [{state}]")
        print(f"  voice: {p.archetype} | source_ref_lang={p.source_ref_lang} | langs={','.join(p.supported_langs)}")
        print(f"  visual: {p.visual_reference.repo} ({p.visual_reference.entry})")
        print(f"  attribution: {p.visual_reference.attribution_text}")
    return 0


def _cmd_validate_scripts(args: argparse.Namespace) -> int:
    registry = CharacterRegistry.load()
    lexicon = PronunciationLexicon.load()
    root = repo_root()
    pack_paths = [Path(args.pack)] if args.pack else sorted((root / "scripts").rglob("*.yaml"))
    if not pack_paths:
        raise AiChanError("E_SCHEMA_INVALID", "no script YAML files found to validate")

    total_lines = 0
    for pack_path in pack_paths:
        pack = load_voice_pack(pack_path, registry=registry)
        for line in pack.lines:
            lexicon.normalize(line.text, line.lang)
        total_lines += len(pack.lines)
        print(f"ok: {pack_path.name} (pack_id={pack.pack_id}, lines={len(pack.lines)})")
    print(f"validated {len(pack_paths)} pack(s), {total_lines} line(s), {len(registry.all())} character(s)")
    return 0


def _cmd_init_local_refs(args: argparse.Namespace) -> int:
    refs_dir = Path(args.refs_dir)
    example_path = init_local_refs_scaffold(refs_dir)
    print(f"initialized gitignored BYOR refs scaffold at {refs_dir}")
    print(f"template manifest: {example_path}")
    return 0


def _cmd_validate_refs(args: argparse.Namespace) -> int:
    entries = load_refs_manifest(Path(args.manifest))
    for entry in entries:
        validated = validate_reference_entry(entry)
        print(
            f"ok: {entry.character}/{entry.emotion} "
            f"duration={validated.duration_sec}s sr={validated.sample_rate}Hz "
            f"mean={validated.mean_volume_db}dB max={validated.max_volume_db}dB "
            f"sha256={validated.sha256[:12]}..."
        )
    print(f"validated {len(entries)} local BYOR reference clip(s)")
    return 0


def _cmd_synth_line(args: argparse.Namespace) -> int:
    mastering = MasteringConfig(
        target_lufs=args.target_lufs,
        sample_rate=args.sample_rate,
        trim_silence=not args.no_trim,
        vocal_warmth=args.vocal_warmth,
        formats=_parse_formats(args.formats),
    )
    result = synthesize_single_line(
        character_id=args.character,
        lang=args.lang,
        text=args.text,
        out_dir=Path(args.out_dir),
        line_id=args.line_id,
        emotion=args.emotion,
        provider_name=args.provider,
        mastering=mastering,
        refs_manifest=Path(args.refs_manifest) if args.refs_manifest else None,
        apply_lexicon=not args.no_lexicon,
        endpoint=args.endpoint,
        allow_remote=args.allow_remote,
        model_id=args.model,
        mlx_mode=args.mlx_mode,
    )
    print(json.dumps(result.as_dict(), ensure_ascii=False, indent=2))
    return 0


def _cmd_build_pack(args: argparse.Namespace) -> int:
    mastering = MasteringConfig(
        target_lufs=args.target_lufs,
        sample_rate=args.sample_rate,
        trim_silence=not args.no_trim,
        vocal_warmth=args.vocal_warmth,
        formats=_parse_formats(args.formats),
    )
    summary = build_voice_pack(
        pack_path=Path(args.pack),
        out_dir=Path(args.out_dir),
        provider_name=args.provider,
        mastering=mastering,
        characters_filter=_parse_csv(args.characters),
        langs_filter=_parse_csv(args.langs),
        events_filter=_parse_csv(args.events),
        force=args.force,
        stitch=args.stitch,
        refs_manifest=Path(args.refs_manifest) if args.refs_manifest else None,
        apply_lexicon=not args.no_lexicon,
        endpoint=args.endpoint,
        allow_remote=args.allow_remote,
        model_id=args.model,
        mlx_mode=args.mlx_mode,
    )
    print(
        f"built pack '{summary.pack_id}' via {summary.provider}: "
        f"total={summary.total}, synthesized={summary.synthesized}, cached={summary.cached}"
    )
    for track_key, fmt_recs in summary.stitched_tracks.items():
        for fmt, rec in fmt_recs.items():
            print(f"stitched [{track_key}] ({fmt}): {summary.out_dir / rec.path} ({rec.duration_sec}s)")
    print(f"manifest: {summary.manifest_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aichan-tts",
        description="AiChan compliance-first character TTS pipeline and AI Agent voice pack builder.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list-characters", help="List registered characters and attribution metadata")
    p_list.add_argument("--json", action="store_true", help="Output JSON")
    p_list.set_defaults(func=_cmd_list_characters)

    p_val_scripts = sub.add_parser("validate-scripts", help="Validate characters, lexicon, and script packs")
    p_val_scripts.add_argument("--pack", help="Optional specific YAML pack path")
    p_val_scripts.set_defaults(func=_cmd_validate_scripts)

    p_init_refs = sub.add_parser("init-local-refs", help="Scaffold gitignored refs_local/ BYOR directory")
    p_init_refs.add_argument("--refs-dir", default="refs_local", help="Target local reference directory")
    p_init_refs.set_defaults(func=_cmd_init_local_refs)

    p_val_refs = sub.add_parser("validate-refs", help="Validate local BYOR Japanese reference clips")
    p_val_refs.add_argument("--manifest", default="refs_local/refs_manifest.yaml", help="BYOR refs manifest YAML")
    p_val_refs.set_defaults(func=_cmd_validate_refs)

    p_line = sub.add_parser("synth-line", help="Synthesize a single custom line")
    p_line.add_argument("--character", required=True, help="Character ID (e.g. claude, gemini)")
    p_line.add_argument("--lang", required=True, choices=SUPPORTED_LANGS, help="Target language")
    p_line.add_argument("--text", required=True, help="Line text to synthesize")
    p_line.add_argument("--emotion", default=None, help="Emotion preset name")
    p_line.add_argument("--line-id", default="single_line", help="Output file stem")
    p_line.add_argument("--provider", default="mock", choices=PROVIDER_NAMES, help="TTS provider")
    p_line.add_argument("--out-dir", default="dist/single", help="Output directory")
    p_line.add_argument("--formats", default="wav", help="Comma-separated formats: wav,mp3,ogg")
    p_line.add_argument("--sample-rate", type=int, default=24000, help="Output sample rate in Hz")
    p_line.add_argument("--target-lufs", type=float, default=-16.0, help="EBU R128 loudness target")
    p_line.add_argument("--no-trim", action="store_true", help="Disable leading/trailing silence trimming")
    p_line.add_argument("--vocal-warmth", action="store_true", help="Apply warm close-mic vocal EQ")
    p_line.add_argument("--no-lexicon", action="store_true", help="Disable pronunciation lexicon")
    p_line.add_argument("--refs-manifest", default=None, help="Path to local BYOR refs_manifest.yaml")
    p_line.add_argument("--model", default=None, help="Override MLX model repo ID (for mlx-qwen3-tts)")
    p_line.add_argument(
        "--mlx-mode",
        default=None,
        choices=VALID_MLX_MODES,
        help="Qwen3-TTS MLX mode: auto|voice-design|voice-clone",
    )
    p_line.add_argument("--endpoint", default=None, help="Override local HTTP provider endpoint")
    p_line.add_argument("--allow-remote", action="store_true", help="Allow non-loopback HTTP endpoint")
    p_line.set_defaults(func=_cmd_synth_line)

    p_pack = sub.add_parser("build-pack", help="Batch-synthesize a voice pack YAML with manifest.json")
    p_pack.add_argument("--pack", default="scripts/packs/agent_events.yaml", help="Voice pack YAML")
    p_pack.add_argument("--out-dir", default="dist", help="Output root directory")
    p_pack.add_argument("--provider", default="mock", choices=PROVIDER_NAMES, help="TTS provider")
    p_pack.add_argument("--characters", default=None, help="Comma-separated character filter")
    p_pack.add_argument("--langs", default=None, help="Comma-separated language filter (zh,ja,en)")
    p_pack.add_argument("--events", default=None, help="Comma-separated event filter")
    p_pack.add_argument("--formats", default="wav", help="Comma-separated formats: wav,mp3,ogg")
    p_pack.add_argument("--sample-rate", type=int, default=24000, help="Output sample rate in Hz")
    p_pack.add_argument("--target-lufs", type=float, default=-16.0, help="EBU R128 loudness target")
    p_pack.add_argument("--no-trim", action="store_true", help="Disable silence trimming")
    p_pack.add_argument("--vocal-warmth", action="store_true", help="Apply warm close-mic vocal EQ")
    p_pack.add_argument("--stitch", action="store_true", help="Stitch ordered segments into full narration track")
    p_pack.add_argument("--no-lexicon", action="store_true", help="Disable pronunciation lexicon")
    p_pack.add_argument("--force", action="store_true", help="Ignore idempotent cache and resynthesize")
    p_pack.add_argument("--refs-manifest", default=None, help="Path to local BYOR refs_manifest.yaml")
    p_pack.add_argument("--model", default=None, help="Override MLX model repo ID (for mlx-qwen3-tts)")
    p_pack.add_argument(
        "--mlx-mode",
        default=None,
        choices=VALID_MLX_MODES,
        help="Qwen3-TTS MLX mode: auto|voice-design|voice-clone",
    )
    p_pack.add_argument("--endpoint", default=None, help="Override local HTTP provider endpoint")
    p_pack.add_argument("--allow-remote", action="store_true", help="Allow non-loopback HTTP endpoint")
    p_pack.set_defaults(func=_cmd_build_pack)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except AiChanError as exc:
        print(f"[{exc.code}] {exc.message}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
