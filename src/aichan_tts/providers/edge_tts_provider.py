"""Copyright-free Edge neural TTS preview provider for crisp zh/ja/en audio previews."""

from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path
from typing import Any

from aichan_tts.errors import AiChanError
from aichan_tts.providers.base import ProviderResult, SynthesisRequest, TTSProvider

DEFAULT_EDGE_VOICES: dict[str, dict[str, str]] = {
    "zh": {"voice": "zh-CN-XiaoxiaoNeural", "rate": "+0%", "pitch": "+0Hz"},
    "ja": {"voice": "ja-JP-NanamiNeural", "rate": "+0%", "pitch": "+0Hz"},
    "en": {"voice": "en-US-AriaNeural", "rate": "+0%", "pitch": "+0Hz"},
}


class EdgeTTSProvider(TTSProvider):
    """Copyright-free neural preview provider using edge-tts (no VA cloning)."""

    name = "edge-tts"
    requires_reference = False

    def _voice_params(self, request: SynthesisRequest) -> tuple[str, str, str, str]:
        defaults = DEFAULT_EDGE_VOICES[request.lang]
        cfg = (request.character.fallback_voices.get("edge_tts") or {}).get(request.lang) or {}
        voice = str(cfg.get("voice") or defaults["voice"])
        rate = str(
            request.rate_override
            or request.emotion.edge_rate
            or cfg.get("rate")
            or defaults["rate"]
        )
        pitch = str(
            request.pitch_override
            or request.emotion.edge_pitch
            or cfg.get("pitch")
            or defaults["pitch"]
        )
        volume = str(request.volume_override or request.emotion.edge_volume or "+0%")
        return voice, rate, pitch, volume

    def cache_signature(self, request: SynthesisRequest) -> dict[str, Any]:
        voice, rate, pitch, volume = self._voice_params(request)
        return {
            "provider": self.name,
            "voice": voice,
            "rate": rate,
            "pitch": pitch,
            "volume": volume,
        }

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        try:
            import edge_tts
        except ImportError as exc:
            raise AiChanError(
                "E_PROVIDER_ERROR",
                "edge-tts is not installed; install with `pip install -e '.[preview]'`",
            ) from exc

        voice, rate, pitch, volume = self._voice_params(request)
        output_raw_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_mp3 = output_raw_path.parent / f".{output_raw_path.name}.tmp.{os.getpid()}.mp3"
        tmp_wav = output_raw_path.parent / f".{output_raw_path.name}.tmp.{os.getpid()}.wav"

        async def _run() -> None:
            comm = edge_tts.Communicate(
                request.normalized_text,
                voice=voice,
                rate=rate,
                pitch=pitch,
                volume=volume,
            )
            await comm.save(str(tmp_mp3))

        try:
            asyncio.run(_run())
            if not tmp_mp3.is_file() or tmp_mp3.stat().st_size == 0:
                raise AiChanError("E_PROVIDER_ERROR", f"edge-tts returned empty audio for {request.line_id}")
            conv = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(tmp_mp3),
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
                    f"ffmpeg failed decoding edge-tts output: {conv.stderr.strip()[:200]}",
                )
            os.replace(tmp_wav, output_raw_path)
        except AiChanError:
            raise
        except Exception as exc:
            raise AiChanError("E_PROVIDER_ERROR", f"edge-tts synthesis failed: {exc}") from exc
        finally:
            tmp_mp3.unlink(missing_ok=True)
            tmp_wav.unlink(missing_ok=True)

        return ProviderResult(
            provider=self.name,
            raw_audio_path=output_raw_path,
            metadata={"voice": voice, "rate": rate, "pitch": pitch, "volume": volume},
        )
