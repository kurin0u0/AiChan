"""Deterministic copyright-free acoustic synthesizer for CI and offline E2E regression."""

from __future__ import annotations

import hashlib
import math
import os
import struct
import wave
from pathlib import Path
from typing import Any

from aichan_tts.providers.base import ProviderResult, SynthesisRequest, TTSProvider

BASE_FREQUENCIES: dict[str, float] = {
    "claude": 220.0,  # Calm lower female fundamental
    "gemini": 349.23,  # Crisp higher bright fundamental
    "chatgpt": 293.66,
}

LANG_PITCH_OFFSET: dict[str, float] = {
    "zh": 0.0,
    "ja": 18.0,
    "en": -12.0,
}


class MockTTSProvider(TTSProvider):
    """Pure-Python deterministic tone-envelope WAV synthesizer (zero network, zero copyright)."""

    name = "mock"
    requires_reference = False

    def __init__(self, sample_rate: int = 24000) -> None:
        self._sample_rate = sample_rate

    def cache_signature(self, request: SynthesisRequest) -> dict[str, Any]:
        return {
            "provider": self.name,
            "sample_rate": self._sample_rate,
            "speed": request.emotion.speed,
        }

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        output_raw_path.parent.mkdir(parents=True, exist_ok=True)
        seed_bytes = hashlib.sha256(
            f"{request.character.id}:{request.lang}:{request.emotion.name}:{request.normalized_text}".encode()
        ).digest()
        jitter_hz = (seed_bytes[0] / 255.0) * 16.0 - 8.0
        base_f0 = (
            BASE_FREQUENCIES.get(request.character.id, 260.0)
            + LANG_PITCH_OFFSET.get(request.lang, 0.0)
            + jitter_hz
        )

        # Estimate realistic speech duration scaled by emotion speed (0.7s..3.2s) plus tiny head/tail pad.
        speech_sec = max(0.7, min(3.2, (len(request.normalized_text) * 0.055) / request.emotion.speed))
        pad_sec = 0.08
        total_sec = speech_sec + 2 * pad_sec
        num_frames = int(total_sec * self._sample_rate)
        pad_frames = int(pad_sec * self._sample_rate)
        speech_frames = max(1, num_frames - 2 * pad_frames)

        syllable_hz = 4.2 * request.emotion.speed
        samples = bytearray()
        for idx in range(num_frames):
            if idx < pad_frames or idx >= pad_frames + speech_frames:
                val = 0
            else:
                t = (idx - pad_frames) / self._sample_rate
                rel = (idx - pad_frames) / speech_frames
                fade = min(1.0, rel * 12.0, (1.0 - rel) * 12.0)
                syllable_env = 0.55 + 0.45 * math.sin(2.0 * math.pi * syllable_hz * t)
                f_inst = base_f0 * (1.0 + 0.04 * math.sin(2.0 * math.pi * 1.7 * t))
                sig = (
                    0.65 * math.sin(2.0 * math.pi * f_inst * t)
                    + 0.25 * math.sin(2.0 * math.pi * 2.0 * f_inst * t)
                    + 0.10 * math.sin(2.0 * math.pi * 3.0 * f_inst * t)
                )
                amp = 0.35 * fade * syllable_env * sig
                val = max(-32767, min(32767, int(amp * 32767.0)))
            samples += struct.pack("<h", val)

        tmp_path = output_raw_path.parent / f".{output_raw_path.name}.tmp.{os.getpid()}.wav"
        try:
            with wave.open(str(tmp_path), "wb") as wav_out:
                wav_out.setnchannels(1)
                wav_out.setsampwidth(2)
                wav_out.setframerate(self._sample_rate)
                wav_out.writeframes(bytes(samples))
            os.replace(tmp_path, output_raw_path)
        finally:
            tmp_path.unlink(missing_ok=True)

        return ProviderResult(
            provider=self.name,
            raw_audio_path=output_raw_path,
            metadata={"base_f0_hz": round(base_f0, 2), "synthetic": True},
        )
