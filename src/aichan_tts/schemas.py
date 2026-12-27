"""Validated domain schemas for characters, voice packs, references, and mastering."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SUPPORTED_LANGS = ("zh", "ja", "en")
SUPPORTED_FORMATS = ("wav", "mp3", "ogg")
LINE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
CHAR_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


@dataclass(frozen=True)
class VisualReference:
    repo: str
    entry: str
    original_author: str
    attribution_text: str
    license: str
    excluded_sources: tuple[str, ...] = ()
    accent_color: str | None = None
    canonical_anchors: tuple[str, ...] = ()
    expression_map: dict[str, str] = field(default_factory=dict)
    alternative_sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class EmotionPreset:
    name: str
    speed: float
    instruct: str
    ref_clip: str | None = None
    edge_rate: str | None = None
    edge_pitch: str | None = None
    edge_volume: str | None = None


@dataclass(frozen=True)
class CharacterProfile:
    id: str
    display_name: str
    model_family: str
    status: str  # "active" | "deferred"
    enabled: bool
    feature_flag: str | None
    visual_reference: VisualReference
    archetype: str
    source_ref_lang: str
    supported_langs: tuple[str, ...]
    default_emotion: str
    base_speed: float
    persona_summary: str
    emotions: dict[str, EmotionPreset]
    fallback_voices: dict[str, Any] = field(default_factory=dict)
    voice_design_persona: str = ""

    def get_emotion(self, emotion: str | None) -> EmotionPreset:
        if emotion is None:
            return self.emotions[self.default_emotion]
        if emotion not in self.emotions:
            from aichan_tts.errors import AiChanError

            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"unknown emotion '{emotion}' for character '{self.id}' "
                f"(available: {', '.join(sorted(self.emotions))})",
            )
        return self.emotions[emotion]


@dataclass(frozen=True)
class VoiceLine:
    id: str
    event: str
    character: str
    lang: str
    emotion: str
    text: str
    pause_after_ms: int = 350
    rate_override: str | None = None
    pitch_override: str | None = None
    volume_override: str | None = None
    instruct_override: str | None = None


@dataclass(frozen=True)
class VoicePack:
    schema_version: str
    pack_id: str
    title: str
    description: str
    lines: tuple[VoiceLine, ...]
    source_path: Path | None = None


@dataclass(frozen=True)
class ReferenceAudioEntry:
    character: str
    emotion: str
    audio_path: Path
    prompt_lang: str
    prompt_text: str
    non_commercial_ack: bool


@dataclass(frozen=True)
class ValidatedReference:
    entry: ReferenceAudioEntry
    sha256: str
    duration_sec: float
    sample_rate: int
    channels: int
    mean_volume_db: float
    max_volume_db: float


@dataclass(frozen=True)
class MasteringConfig:
    target_lufs: float = -16.0
    true_peak_db: float = -1.5
    lra: float = 11.0
    sample_rate: int = 24000
    channels: int = 1
    trim_silence: bool = True
    vocal_warmth: bool = False
    formats: tuple[str, ...] = ("wav",)

    def as_dict(self) -> dict[str, Any]:
        return {
            "target_lufs": self.target_lufs,
            "true_peak_db": self.true_peak_db,
            "lra": self.lra,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "trim_silence": self.trim_silence,
            "vocal_warmth": self.vocal_warmth,
            "formats": list(self.formats),
        }


@dataclass(frozen=True)
class OutputFileRecord:
    path: str
    sha256: str
    bytes: int
    duration_sec: float
    sample_rate: int
    channels: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "sha256": self.sha256,
            "bytes": self.bytes,
            "duration_sec": self.duration_sec,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
        }


@dataclass(frozen=True)
class SynthesisItemResult:
    id: str
    event: str
    character: str
    lang: str
    emotion: str
    text: str
    normalized_text: str
    cache_key: str
    cached: bool
    files: dict[str, OutputFileRecord]

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "event": self.event,
            "character": self.character,
            "lang": self.lang,
            "emotion": self.emotion,
            "text": self.text,
            "normalized_text": self.normalized_text,
            "cache_key": self.cache_key,
            "cached": self.cached,
            "files": {fmt: rec.as_dict() for fmt, rec in self.files.items()},
        }
