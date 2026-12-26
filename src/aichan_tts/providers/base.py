"""Abstract TTS provider interface and synthesis request/metadata models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from aichan_tts.schemas import CharacterProfile, EmotionPreset, ValidatedReference


@dataclass(frozen=True)
class SynthesisRequest:
    line_id: str
    character: CharacterProfile
    lang: str
    emotion: EmotionPreset
    raw_text: str
    normalized_text: str
    reference: ValidatedReference | None = None
    rate_override: str | None = None
    pitch_override: str | None = None
    volume_override: str | None = None
    instruct_override: str | None = None


@dataclass(frozen=True)
class ProviderResult:
    provider: str
    raw_audio_path: Path
    metadata: dict[str, Any] = field(default_factory=dict)


class TTSProvider(ABC):
    """Plugin interface for all copyright-free and local zero-shot TTS backends."""

    name: str
    requires_reference: bool = False

    @abstractmethod
    def cache_signature(self, request: SynthesisRequest) -> dict[str, Any]:
        """Return deterministic provider-specific parameters for SHA-256 idempotency keys."""

    @abstractmethod
    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        """Synthesize raw audio into output_raw_path (or raise AiChanError)."""
