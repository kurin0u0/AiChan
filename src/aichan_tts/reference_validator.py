"""BYOR local Japanese reference audio compliance and acoustic quality validator."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml

from aichan_tts.errors import AiChanError
from aichan_tts.schemas import ReferenceAudioEntry, ValidatedReference

MIN_REF_DURATION_SEC = 3.0
MAX_REF_DURATION_SEC = 15.0
MIN_SAMPLE_RATE = 16000
MIN_MEAN_VOLUME_DB = -45.0
MAX_PEAK_VOLUME_DB = -0.05

MEAN_VOL_RE = re.compile(r"mean_volume:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*dB")
MAX_VOL_RE = re.compile(r"max_volume:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*dB")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_git_tracked(path: Path) -> bool:
    """Return True if path is tracked by Git in its containing repository."""
    resolved = path.resolve()
    parent = resolved.parent if resolved.parent.exists() else Path.cwd()
    probe = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=parent,
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        return False
    git_root = Path(probe.stdout.strip()).resolve()
    try:
        rel = resolved.relative_to(git_root)
    except ValueError:
        return False
    check = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", rel.as_posix()],
        cwd=git_root,
        capture_output=True,
        text=True,
        check=False,
    )
    return check.returncode == 0


def probe_audio_metrics(path: Path) -> tuple[float, int, int, float, float]:
    """Extract duration, sample_rate, channels, mean_volume_db, and max_volume_db via ffprobe/ffmpeg."""
    try:
        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=sample_rate,channels:format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise AiChanError("E_MASTERING_FAILED", "ffprobe is not installed or not in PATH") from exc
    if probe.returncode != 0:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"ffprobe failed for {path.name}: {probe.stderr.strip()}",
        )
    try:
        info = json.loads(probe.stdout)
        streams = info.get("streams") or []
        if not streams:
            raise ValueError("no audio stream found")
        sample_rate = int(streams[0]["sample_rate"])
        channels = int(streams[0]["channels"])
        duration_sec = float(info["format"]["duration"])
    except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"unable to parse ffprobe audio metadata for {path.name}: {exc}",
        ) from exc

    try:
        vol = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise AiChanError("E_MASTERING_FAILED", "ffmpeg is not installed or not in PATH") from exc
    if vol.returncode != 0:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"ffmpeg volumedetect failed for {path.name}: {vol.stderr.strip()[:200]}",
        )
    mean_match = MEAN_VOL_RE.search(vol.stderr)
    max_match = MAX_VOL_RE.search(vol.stderr)
    if not mean_match or not max_match:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"unable to determine volume metrics for {path.name}",
        )
    return (
        duration_sec,
        sample_rate,
        channels,
        float(mean_match.group(1)),
        float(max_match.group(1)),
    )


def validate_reference_entry(entry: ReferenceAudioEntry) -> ValidatedReference:
    """Validate compliance (untracked + non-commercial ack + ja prompt) and acoustic quality."""
    if not entry.audio_path.is_file():
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"reference audio file not found: {entry.audio_path.name}",
        )
    if is_git_tracked(entry.audio_path):
        raise AiChanError(
            "E_COMPLIANCE_TRACKED_REF",
            f"BYOR reference audio '{entry.audio_path.name}' is tracked by Git! "
            "Remove it from Git index immediately and keep all reference clips inside refs_local/.",
        )
    if not entry.non_commercial_ack:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"{entry.character}/{entry.emotion}: non_commercial_ack must be true for BYOR cloning",
        )
    if entry.prompt_lang != "ja":
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"{entry.character}/{entry.emotion}: prompt_lang must be 'ja' (got '{entry.prompt_lang}')",
        )
    if not entry.prompt_text.strip():
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"{entry.character}/{entry.emotion}: prompt_text (Japanese transcript) must not be empty",
        )

    duration, sample_rate, channels, mean_db, max_db = probe_audio_metrics(entry.audio_path)
    if not (MIN_REF_DURATION_SEC <= duration <= MAX_REF_DURATION_SEC):
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"{entry.character}/{entry.emotion}: duration {duration:.2f}s outside "
            f"[{MIN_REF_DURATION_SEC:.1f}s, {MAX_REF_DURATION_SEC:.1f}s]",
        )
    if sample_rate < MIN_SAMPLE_RATE:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"{entry.character}/{entry.emotion}: sample_rate {sample_rate} Hz < {MIN_SAMPLE_RATE} Hz",
        )
    if mean_db <= MIN_MEAN_VOLUME_DB:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"{entry.character}/{entry.emotion}: mean volume {mean_db:.1f} dB looks silent "
            f"(must be > {MIN_MEAN_VOLUME_DB:.1f} dB)",
        )
    if max_db >= MAX_PEAK_VOLUME_DB:
        raise AiChanError(
            "E_REF_AUDIO_INVALID",
            f"{entry.character}/{entry.emotion}: max volume {max_db:.2f} dB indicates hard clipping "
            f"(must be < {MAX_PEAK_VOLUME_DB:.2f} dB)",
        )

    return ValidatedReference(
        entry=entry,
        sha256=file_sha256(entry.audio_path),
        duration_sec=round(duration, 3),
        sample_rate=sample_rate,
        channels=channels,
        mean_volume_db=round(mean_db, 2),
        max_volume_db=round(max_db, 2),
    )


def load_refs_manifest(manifest_path: Path) -> list[ReferenceAudioEntry]:
    """Load local BYOR reference manifest YAML (never tracked in Git)."""
    if not manifest_path.is_file():
        raise AiChanError("E_REF_AUDIO_INVALID", f"refs manifest not found: {manifest_path}")
    try:
        raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise AiChanError("E_SCHEMA_INVALID", f"failed to parse refs manifest: {exc}") from exc
    if not isinstance(raw, dict):
        raise AiChanError("E_SCHEMA_INVALID", "refs manifest must be a YAML mapping")

    global_ack = bool(raw.get("non_commercial_ack", False))
    refs_raw: Any = raw.get("references")
    if not isinstance(refs_raw, list) or not refs_raw:
        raise AiChanError("E_SCHEMA_INVALID", "refs manifest must contain non-empty 'references' list")

    base_dir = manifest_path.parent.resolve()
    entries: list[ReferenceAudioEntry] = []
    for idx, item in enumerate(refs_raw, 1):
        if not isinstance(item, dict):
            raise AiChanError("E_SCHEMA_INVALID", f"references[{idx}] must be a mapping")
        char_id = str(item.get("character", "")).strip().lower()
        emotion = str(item.get("emotion", "default")).strip()
        rel_audio = str(item.get("audio_path", "")).strip()
        prompt_lang = str(item.get("prompt_lang", "")).strip().lower()
        prompt_text = str(item.get("prompt_text", "")).strip()
        item_ack = bool(item.get("non_commercial_ack", global_ack))
        if not char_id or not rel_audio:
            raise AiChanError("E_SCHEMA_INVALID", f"references[{idx}] requires character and audio_path")
        audio_path = Path(rel_audio)
        if not audio_path.is_absolute():
            audio_path = (base_dir / audio_path).resolve()
        entries.append(
            ReferenceAudioEntry(
                character=char_id,
                emotion=emotion,
                audio_path=audio_path,
                prompt_lang=prompt_lang,
                prompt_text=prompt_text,
                non_commercial_ack=item_ack,
            )
        )
    return entries


def init_local_refs_scaffold(refs_dir: Path) -> Path:
    """Create gitignored refs_local/ folder layout and template manifest for BYOR cloning."""
    (refs_dir / "claude").mkdir(parents=True, exist_ok=True)
    (refs_dir / "gemini").mkdir(parents=True, exist_ok=True)

    readme = refs_dir / "README.md"
    readme.write_text(
        "# Local BYOR Japanese Reference Audio (GITIGNORED — NEVER COMMIT)\n\n"
        "Place clean 3–15s dry Japanese vocal clips here for personal non-commercial zero-shot\n"
        "cross-lingual synthesis (`ja` reference -> `zh` / `ja` / `en` output):\n\n"
        "- `claude/makima_ja_calm.wav` (Makima JP VA clean vocal clip)\n"
        "- `gemini/keqing_ja_crisp.wav` (Keqing JP VA clean vocal clip)\n\n"
        "Then copy `refs_manifest.example.yaml` to `refs_manifest.yaml`, fill in exact Japanese\n"
        "`prompt_text`, set `non_commercial_ack: true`, and run:\n\n"
        "```bash\n"
        "aichan-tts validate-refs --manifest refs_local/refs_manifest.yaml\n"
        "```\n",
        encoding="utf-8",
    )

    example = refs_dir / "refs_manifest.example.yaml"
    example.write_text(
        "# Copy to refs_manifest.yaml locally (never commit this directory to Git)\n"
        "non_commercial_ack: false\n"
        "references:\n"
        "  - character: claude\n"
        "    emotion: calm\n"
        "    audio_path: claude/makima_ja_calm.wav\n"
        "    prompt_lang: ja\n"
        "    prompt_text: \"ここに参照音声と完全一致する日本語の書き起こしを入れてください。\"\n"
        "  - character: gemini\n"
        "    emotion: crisp\n"
        "    audio_path: gemini/keqing_ja_crisp.wav\n"
        "    prompt_lang: ja\n"
        "    prompt_text: \"ここに参照音声と完全一致する日本語の書き起こしを入れてください。\"\n",
        encoding="utf-8",
    )
    return example
