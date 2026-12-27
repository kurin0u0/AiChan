"""End-to-end voice synthesis pipeline with SHA-256 idempotent caching and atomic manifests."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aichan_tts.errors import AiChanError
from aichan_tts.mastering import _percent_volume_to_db, master_audio, stitch_narration
from aichan_tts.providers import SynthesisRequest, TTSProvider, create_provider
from aichan_tts.reference_validator import file_sha256, load_refs_manifest, validate_reference_entry
from aichan_tts.registry import CharacterRegistry, load_voice_pack
from aichan_tts.schemas import (
    LINE_ID_RE,
    MasteringConfig,
    OutputFileRecord,
    SynthesisItemResult,
    ValidatedReference,
    VoiceLine,
    VoicePack,
)
from aichan_tts.text_normalizer import PronunciationLexicon

COMPLIANCE_NOTICE = (
    "Generated locally by AiChan. Third-party character references keep their original licenses "
    "and attributions (see THIRD_PARTY_NOTICES.md). Do not commit or commercially redistribute "
    "copyrighted voice-cloning samples or derived weights."
)


@dataclass(frozen=True)
class PackBuildSummary:
    pack_id: str
    out_dir: Path
    manifest_path: Path
    provider: str
    total: int
    synthesized: int
    cached: int
    items: tuple[SynthesisItemResult, ...]
    stitched_tracks: dict[str, dict[str, OutputFileRecord]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.stitched_tracks is None:
            object.__setattr__(self, "stitched_tracks", {})


def _compute_cache_key(
    request: SynthesisRequest,
    provider: TTSProvider,
    mastering: MasteringConfig,
) -> str:
    payload = {
        "v": 1,
        "character": request.character.id,
        "lang": request.lang,
        "emotion": request.emotion.name,
        "normalized_text": request.normalized_text,
        "provider_sig": provider.cache_signature(request),
        "mastering": mastering.as_dict(),
    }
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _load_existing_manifest(manifest_path: Path) -> dict[str, dict[str, Any]]:
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        items = data.get("items") or []
        return {
            str(item["id"]): item
            for item in items
            if isinstance(item, dict) and "id" in item
        }
    except (OSError, ValueError, TypeError):
        return {}


def _try_reuse_cached(
    line: VoiceLine,
    normalized_text: str,
    cache_key: str,
    existing_items: dict[str, dict[str, Any]],
    out_dir: Path,
    formats: tuple[str, ...],
) -> SynthesisItemResult | None:
    prev = existing_items.get(line.id)
    if not prev or prev.get("cache_key") != cache_key:
        return None
    prev_files = prev.get("files")
    if not isinstance(prev_files, dict):
        return None
    if set(prev_files.keys()) != set(formats):
        return None

    verified_records: dict[str, OutputFileRecord] = {}
    for fmt in formats:
        meta = prev_files.get(fmt)
        if not isinstance(meta, dict) or "path" not in meta or "sha256" not in meta:
            return None
        file_path = (out_dir / str(meta["path"])).resolve()
        try:
            file_path.relative_to(out_dir.resolve())
        except ValueError:
            return None
        if not file_path.is_file():
            return None
        if file_sha256(file_path) != str(meta["sha256"]):
            return None
        verified_records[fmt] = OutputFileRecord(
            path=str(meta["path"]),
            sha256=str(meta["sha256"]),
            bytes=int(meta["bytes"]),
            duration_sec=float(meta["duration_sec"]),
            sample_rate=int(meta["sample_rate"]),
            channels=int(meta["channels"]),
        )
    return SynthesisItemResult(
        id=line.id,
        event=line.event,
        character=line.character,
        lang=line.lang,
        emotion=line.emotion,
        text=line.text,
        normalized_text=normalized_text,
        cache_key=cache_key,
        cached=True,
        files=verified_records,
    )


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f".{path.name}.tmp.{os.getpid()}.json"
    try:
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)


def _index_validated_refs(
    refs_manifest: Path | None,
) -> dict[tuple[str, str], ValidatedReference]:
    if refs_manifest is None:
        return {}
    entries = load_refs_manifest(refs_manifest)
    indexed: dict[tuple[str, str], ValidatedReference] = {}
    for entry in entries:
        validated = validate_reference_entry(entry)
        indexed[(entry.character, entry.emotion)] = validated
        indexed.setdefault((entry.character, "default"), validated)
    return indexed


def _pick_reference(
    refs_index: dict[tuple[str, str], ValidatedReference],
    character_id: str,
    emotion: str,
    default_emotion: str,
) -> ValidatedReference | None:
    for key in (
        (character_id, emotion),
        (character_id, default_emotion),
        (character_id, "default"),
    ):
        if key in refs_index:
            return refs_index[key]
    return None


def synthesize_single_line(
    *,
    character_id: str,
    lang: str,
    text: str,
    out_dir: Path,
    line_id: str = "single_line",
    event: str = "custom",
    emotion: str | None = None,
    provider_name: str = "mock",
    provider: TTSProvider | None = None,
    mastering: MasteringConfig | None = None,
    refs_manifest: Path | None = None,
    registry: CharacterRegistry | None = None,
    lexicon: PronunciationLexicon | None = None,
    apply_lexicon: bool = True,
    endpoint: str | None = None,
    allow_remote: bool = False,
    model_id: str | None = None,
    mlx_mode: str | None = None,
    enable_chatgpt_voice: bool | None = None,
) -> SynthesisItemResult:
    """Synthesize a single arbitrary line through normalization, TTS, and FFmpeg mastering."""
    if not LINE_ID_RE.fullmatch(line_id):
        raise AiChanError("E_SCHEMA_INVALID", f"invalid line_id '{line_id}' (must match {LINE_ID_RE.pattern})")
    reg = registry or CharacterRegistry.load()
    lex = lexicon or PronunciationLexicon.load()
    profile = reg.require_synthesizable(character_id, enable_chatgpt_voice=enable_chatgpt_voice)
    if lang not in profile.supported_langs:
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"lang '{lang}' is not supported by '{profile.id}' (supported: {profile.supported_langs})",
        )
    emo = profile.get_emotion(emotion)
    raw_text, normalized_text = lex.normalize(text, lang, apply_lexicon=apply_lexicon)
    active_provider = provider or create_provider(
        provider_name,
        endpoint=endpoint,
        allow_remote=allow_remote,
        model_id=model_id,
        mlx_mode=mlx_mode,
    )
    active_mastering = mastering or MasteringConfig()
    refs_index = (
        _index_validated_refs(refs_manifest)
        if (active_provider.requires_reference or refs_manifest is not None)
        else {}
    )
    ref = _pick_reference(refs_index, profile.id, emo.name, profile.default_emotion)

    req = SynthesisRequest(
        line_id=line_id,
        character=profile,
        lang=lang,
        emotion=emo,
        raw_text=raw_text,
        normalized_text=normalized_text,
        reference=ref,
    )
    cache_key = _compute_cache_key(req, active_provider, active_mastering)

    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aichan_raw_") as tmp_dir:
        raw_wav = Path(tmp_dir) / f"{line_id}.raw.wav"
        active_provider.synthesize(req, raw_wav)
        dest_stem = out_dir / profile.id / lang / line_id
        file_records = master_audio(raw_wav, dest_stem, out_dir, active_mastering)

    return SynthesisItemResult(
        id=line_id,
        event=event,
        character=profile.id,
        lang=lang,
        emotion=emo.name,
        text=raw_text,
        normalized_text=normalized_text,
        cache_key=cache_key,
        cached=False,
        files=file_records,
    )


def build_voice_pack(
    *,
    pack_path: Path | None = None,
    pack: VoicePack | None = None,
    out_dir: Path,
    provider_name: str = "mock",
    provider: TTSProvider | None = None,
    mastering: MasteringConfig | None = None,
    characters_filter: set[str] | None = None,
    langs_filter: set[str] | None = None,
    events_filter: set[str] | None = None,
    force: bool = False,
    stitch: bool = False,
    refs_manifest: Path | None = None,
    registry: CharacterRegistry | None = None,
    lexicon: PronunciationLexicon | None = None,
    apply_lexicon: bool = True,
    endpoint: str | None = None,
    allow_remote: bool = False,
    model_id: str | None = None,
    mlx_mode: str | None = None,
    enable_chatgpt_voice: bool | None = None,
) -> PackBuildSummary:
    """Batch-synthesize a voice pack with idempotent caching and atomic manifest output."""
    reg = registry or CharacterRegistry.load()
    lex = lexicon or PronunciationLexicon.load()
    if pack is None:
        if pack_path is None:
            raise AiChanError("E_SCHEMA_INVALID", "either pack or pack_path must be supplied")
        pack = load_voice_pack(pack_path, registry=reg)

    selected_lines = [
        line
        for line in pack.lines
        if (not characters_filter or line.character in characters_filter)
        and (not langs_filter or line.lang in langs_filter)
        and (not events_filter or line.event in events_filter)
    ]
    if not selected_lines:
        raise AiChanError("E_SCHEMA_INVALID", "no lines matched the requested filters")

    # Enforce deferred-character gating upfront before touching any filesystem outputs.
    used_profiles = {
        line.character: reg.require_synthesizable(
            line.character,
            enable_chatgpt_voice=enable_chatgpt_voice,
        )
        for line in selected_lines
    }

    active_provider = provider or create_provider(
        provider_name,
        endpoint=endpoint,
        allow_remote=allow_remote,
        model_id=model_id,
        mlx_mode=mlx_mode,
    )
    active_mastering = mastering or MasteringConfig()
    if stitch and "wav" not in active_mastering.formats:
        active_mastering = MasteringConfig(
            target_lufs=active_mastering.target_lufs,
            true_peak_db=active_mastering.true_peak_db,
            lra=active_mastering.lra,
            sample_rate=active_mastering.sample_rate,
            channels=active_mastering.channels,
            trim_silence=active_mastering.trim_silence,
            vocal_warmth=active_mastering.vocal_warmth,
            formats=("wav", *active_mastering.formats),
        )
    refs_index = (
        _index_validated_refs(refs_manifest)
        if (active_provider.requires_reference or refs_manifest is not None)
        else {}
    )

    pack_out_dir = out_dir / pack.pack_id
    pack_out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = pack_out_dir / "manifest.json"
    existing_items = {} if force else _load_existing_manifest(manifest_path)

    results: list[SynthesisItemResult] = []
    synthesized_count = 0
    cached_count = 0

    with tempfile.TemporaryDirectory(prefix="aichan_pack_") as tmp_dir:
        tmp_root = Path(tmp_dir)
        for line in selected_lines:
            profile = used_profiles[line.character]
            emo = profile.get_emotion(line.emotion)
            raw_text, normalized_text = lex.normalize(
                line.text,
                line.lang,
                apply_lexicon=apply_lexicon,
            )
            ref = _pick_reference(refs_index, profile.id, emo.name, profile.default_emotion)
            req = SynthesisRequest(
                line_id=line.id,
                character=profile,
                lang=line.lang,
                emotion=emo,
                raw_text=raw_text,
                normalized_text=normalized_text,
                reference=ref,
                rate_override=line.rate_override,
                pitch_override=line.pitch_override,
                volume_override=line.volume_override,
                instruct_override=line.instruct_override,
            )
            cache_key = _compute_cache_key(req, active_provider, active_mastering)

            reused = None
            if not force:
                reused = _try_reuse_cached(
                    line,
                    normalized_text,
                    cache_key,
                    existing_items,
                    pack_out_dir,
                    active_mastering.formats,
                )
            if reused is not None:
                results.append(reused)
                cached_count += 1
                continue

            raw_wav = tmp_root / f"{line.id}.raw.wav"
            active_provider.synthesize(req, raw_wav)
            dest_stem = pack_out_dir / profile.id / line.lang / line.id
            file_records = master_audio(raw_wav, dest_stem, pack_out_dir, active_mastering)
            results.append(
                SynthesisItemResult(
                    id=line.id,
                    event=line.event,
                    character=profile.id,
                    lang=line.lang,
                    emotion=emo.name,
                    text=raw_text,
                    normalized_text=normalized_text,
                    cache_key=cache_key,
                    cached=False,
                    files=file_records,
                )
            )
            synthesized_count += 1

    attributions = {
        char_id: {
            "display_name": prof.display_name,
            "visual_reference_repo": prof.visual_reference.repo,
            "visual_reference_entry": prof.visual_reference.entry,
            "attribution": prof.visual_reference.attribution_text,
            "license": prof.visual_reference.license,
            "voice_archetype": prof.archetype,
            "source_ref_lang": prof.source_ref_lang,
        }
        for char_id, prof in sorted(used_profiles.items())
    }

    stitched_tracks: dict[str, dict[str, OutputFileRecord]] = {}
    if stitch:
        line_by_id = {line.id: line for line in selected_lines}
        grouped: dict[tuple[str, str], list[tuple[Path, int, float]]] = {}
        for item in results:
            wav_rec = item.files["wav"]
            line = line_by_id[item.id]
            emo_preset = used_profiles[item.character].get_emotion(item.emotion)
            vol_spec = line.volume_override or emo_preset.edge_volume
            gain_db = _percent_volume_to_db(vol_spec)
            grouped.setdefault((item.character, item.lang), []).append(
                (pack_out_dir / wav_rec.path, line.pause_after_ms, gain_db)
            )
        for (char_id, lang), segs in sorted(grouped.items()):
            stem = pack_out_dir / char_id / lang / f"{pack.pack_id}_full"
            stitched_tracks[f"{char_id}/{lang}"] = stitch_narration(
                segs,
                stem,
                pack_out_dir,
                active_mastering,
            )

    manifest_payload = {
        "schema_version": "1.0",
        "pack_id": pack.pack_id,
        "title": pack.title,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "provider": active_provider.name,
        "mastering": active_mastering.as_dict(),
        "compliance_notice": COMPLIANCE_NOTICE,
        "attributions": attributions,
        "stats": {
            "total": len(results),
            "synthesized": synthesized_count,
            "cached": cached_count,
        },
        "stitched_tracks": {
            key: {fmt: rec.as_dict() for fmt, rec in recs.items()}
            for key, recs in stitched_tracks.items()
        },
        "items": [item.as_dict() for item in results],
    }
    _atomic_write_json(manifest_path, manifest_payload)

    return PackBuildSummary(
        pack_id=pack.pack_id,
        out_dir=pack_out_dir,
        manifest_path=manifest_path,
        provider=active_provider.name,
        total=len(results),
        synthesized=synthesized_count,
        cached=cached_count,
        items=tuple(results),
        stitched_tracks=stitched_tracks,
    )
