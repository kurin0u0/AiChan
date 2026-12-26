"""Copyright-free macOS built-in `say` offline preview provider."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from aichan_tts.errors import AiChanError
from aichan_tts.providers.base import ProviderResult, SynthesisRequest, TTSProvider

DEFAULT_MACOS_VOICES: dict[str, str] = {
    "zh": "Tingting",
    "ja": "Kyoko",
    "en": "Samantha",
}


class MacOSSayProvider(TTSProvider):
    """Offline macOS native speech synthesizer (zero network, zero copyrighted VA clips)."""

    name = "macos-say"
    requires_reference = False

    def _voice_and_rate(self, request: SynthesisRequest) -> tuple[str, int]:
        cfg = (request.character.fallback_voices.get("macos_say") or {}).get(request.lang) or {}
        voice = str(cfg.get("voice") or DEFAULT_MACOS_VOICES[request.lang])
        base_rate = int(cfg.get("rate") or int(180 * request.emotion.speed))
        return voice, max(110, min(260, base_rate))

    def cache_signature(self, request: SynthesisRequest) -> dict[str, Any]:
        voice, rate = self._voice_and_rate(request)
        return {"provider": self.name, "voice": voice, "rate": rate}

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        if sys.platform != "darwin" or not shutil.which("say"):
            raise AiChanError("E_PROVIDER_ERROR", "macos-say provider is only available on macOS")

        voice, rate = self._voice_and_rate(request)
        output_raw_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_aiff = output_raw_path.parent / f".{output_raw_path.name}.tmp.{os.getpid()}.aiff"
        tmp_wav = output_raw_path.parent / f".{output_raw_path.name}.tmp.{os.getpid()}.wav"
        try:
            say_proc = subprocess.run(
                ["say", "-v", voice, "-r", str(rate), "-o", str(tmp_aiff), "--", request.normalized_text],
                capture_output=True,
                text=True,
                check=False,
            )
            if say_proc.returncode != 0 or not tmp_aiff.is_file():
                raise AiChanError(
                    "E_PROVIDER_ERROR",
                    f"macOS say failed for voice '{voice}': {say_proc.stderr.strip()[:200]}",
                )
            conv = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(tmp_aiff),
                    "-ac",
                    "1",
                    "-ar",
                    "24000",
                    "-c:a",
                    "pcm_s16le",
                    str(tmp_wav),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if conv.returncode != 0 or not tmp_wav.is_file():
                raise AiChanError(
                    "E_PROVIDER_ERROR",
                    f"ffmpeg failed converting macOS say output: {conv.stderr.strip()[:200]}",
                )
            os.replace(tmp_wav, output_raw_path)
        finally:
            tmp_aiff.unlink(missing_ok=True)
            tmp_wav.unlink(missing_ok=True)

        return ProviderResult(
            provider=self.name,
            raw_audio_path=output_raw_path,
            metadata={"voice": voice, "rate": rate},
        )
