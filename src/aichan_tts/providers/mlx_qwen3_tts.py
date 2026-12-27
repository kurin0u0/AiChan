"""Native Apple Silicon MLX Qwen3-TTS expressive acting & zero-shot cloning provider.

Powered by `mlx-audio` (Apache 2.0):
  - `voice-design` (default when no BYOR reference is supplied):
      Uses `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` with rich character
      timbre + scene acting directions (`generate_voice_design`), requiring ZERO
      copyrighted reference audio while delivering studio-grade emotional acting.
  - `voice-clone` (when a validated BYOR `--refs-manifest` is supplied):
      Uses `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit` with 24 kHz mono resampled
      Japanese reference audio + transcript for cross-lingual zh/ja/en cloning.
"""

from __future__ import annotations

import array
import os
import re
import subprocess
import tempfile
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

from aichan_tts.errors import AiChanError
from aichan_tts.providers.base import ProviderResult, SynthesisRequest, TTSProvider

DEFAULT_MLX_VOICE_DESIGN_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit"
DEFAULT_MLX_VOICE_CLONE_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit"
VALID_MLX_MODES = ("auto", "voice-design", "voice-clone")
HF_MODEL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*$")

QWEN3_LANG_NAMES: dict[str, str] = {
    "zh": "Chinese",
    "ja": "Japanese",
    "en": "English",
}

_MODEL_CACHE: dict[str, Any] = {}


def _load_mlx_model(model_id: str) -> Any:
    if model_id in _MODEL_CACHE:
        return _MODEL_CACHE[model_id]
    try:
        import mlx.core  # noqa: F401
    except ImportError as exc:
        raise AiChanError(
            "E_PROVIDER_ERROR",
            "mlx-qwen3-tts requires Apple Silicon with `pip install -e '.[mlx]'`",
        ) from exc
    try:
        from mlx_audio.tts.utils import load_model
    except ImportError as exc:
        raise AiChanError(
            "E_PROVIDER_ERROR",
            "mlx-audio is not installed; run `pip install -e '.[mlx]'`",
        ) from exc
    try:
        model = load_model(model_id)
    except Exception as exc:
        raise AiChanError(
            "E_PROVIDER_ERROR",
            f"failed loading MLX Qwen3-TTS model '{model_id}': {exc}",
        ) from exc
    _MODEL_CACHE[model_id] = model
    return model


def _load_resampled_ref_pcm(audio_path: Path, target_sr: int) -> list[float]:
    """Resample any BYOR reference clip cleanly to mono target_sr float samples in [-1, 1]."""
    with tempfile.TemporaryDirectory(prefix="aichan_q3ref_") as tmp_dir:
        wav_path = Path(tmp_dir) / "ref_24k.wav"
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(audio_path),
                "-ac",
                "1",
                "-ar",
                str(target_sr),
                "-c:a",
                "pcm_s16le",
                str(wav_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0 or not wav_path.is_file():
            raise AiChanError(
                "E_REF_AUDIO_INVALID",
                f"ffmpeg failed resampling reference '{audio_path.name}': {proc.stderr.strip()[:200]}",
            )
        with wave.open(str(wav_path), "rb") as w_in:
            raw = w_in.readframes(w_in.getnframes())
    pcm = array.array("h")
    pcm.frombytes(raw)
    return [sample / 32768.0 for sample in pcm]


def _write_float_wav_atomic(samples: list[float], sample_rate: int, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    pcm = array.array(
        "h",
        (max(-32767, min(32767, int(round(s * 32767.0)))) for s in samples),
    )
    tmp_path = dest.parent / f".{dest.name}.tmp.{os.getpid()}.wav"
    try:
        with wave.open(str(tmp_path), "wb") as w_out:
            w_out.setnchannels(1)
            w_out.setsampwidth(2)
            w_out.setframerate(sample_rate)
            w_out.writeframes(pcm.tobytes())
        os.replace(tmp_path, dest)
    finally:
        tmp_path.unlink(missing_ok=True)


def build_voice_design_instruct(request: SynthesisRequest) -> str:
    """Combine locked character timbre identity with expressive scene acting direction."""
    persona = (
        request.character.voice_design_persona or request.character.persona_summary
    ).strip()
    acting = (request.instruct_override or request.emotion.instruct).strip()
    if acting and acting not in persona:
        return f"{persona}{acting}"
    return persona


def _validate_model_id(model_id: str) -> str:
    cleaned = model_id.strip()
    if not HF_MODEL_ID_RE.fullmatch(cleaned) and not Path(cleaned).is_dir():
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"invalid MLX model identifier or directory: '{cleaned}'",
        )
    return cleaned


class MlxQwen3TTSProvider(TTSProvider):
    """In-process Apple Silicon MLX Qwen3-TTS provider (VoiceDesign + BYOR VoiceClone)."""

    name = "mlx-qwen3-tts"
    requires_reference = False

    def __init__(
        self,
        *,
        model_id: str | None = None,
        mode: str | None = None,
        temperature: float = 0.82,
        model_loader: Callable[[str], Any] | None = None,
    ) -> None:
        resolved_mode = (mode or os.environ.get("AICHAN_MLX_MODE") or "auto").strip().lower()
        if resolved_mode not in VALID_MLX_MODES:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"invalid mlx-qwen3-tts mode '{resolved_mode}' (expected one of {VALID_MLX_MODES})",
            )
        self.mode = resolved_mode
        self.explicit_model_id = _validate_model_id(model_id) if model_id else None
        self.temperature = float(temperature)
        self._model_loader = model_loader or _load_mlx_model
        # Require reference upfront only when caller explicitly forces voice-clone mode.
        self.requires_reference = self.mode == "voice-clone"

    def _effective_mode(self, request: SynthesisRequest) -> str:
        if self.mode == "auto":
            return "voice-clone" if request.reference is not None else "voice-design"
        return self.mode

    def _resolve_model_id(self, effective_mode: str) -> str:
        if self.explicit_model_id:
            return self.explicit_model_id
        if effective_mode == "voice-clone":
            return _validate_model_id(
                os.environ.get("AICHAN_MLX_CLONE_MODEL") or DEFAULT_MLX_VOICE_CLONE_MODEL
            )
        return _validate_model_id(
            os.environ.get("AICHAN_MLX_MODEL") or DEFAULT_MLX_VOICE_DESIGN_MODEL
        )

    def cache_signature(self, request: SynthesisRequest) -> dict[str, Any]:
        eff_mode = self._effective_mode(request)
        model_id = self._resolve_model_id(eff_mode)
        if eff_mode == "voice-clone":
            if request.reference is None:
                raise AiChanError(
                    "E_REF_AUDIO_INVALID",
                    "mlx-qwen3-tts voice-clone mode requires validated BYOR reference audio "
                    "(--refs-manifest refs_local/refs_manifest.yaml)",
                )
            return {
                "provider": self.name,
                "mode": eff_mode,
                "model_id": model_id,
                "lang": request.lang,
                "ref_sha256": request.reference.sha256,
                "prompt_text": request.reference.entry.prompt_text,
                "temperature": self.temperature,
            }
        return {
            "provider": self.name,
            "mode": eff_mode,
            "model_id": model_id,
            "lang": request.lang,
            "instruct": build_voice_design_instruct(request),
            "temperature": self.temperature,
        }

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        eff_mode = self._effective_mode(request)
        model_id = self._resolve_model_id(eff_mode)
        model = self._model_loader(model_id)
        model_sr = int(getattr(model, "sample_rate", 24000))
        language_name = QWEN3_LANG_NAMES.get(request.lang, "auto")

        collected: list[float] = []
        meta: dict[str, Any] = {
            "model_id": model_id,
            "mode": eff_mode,
            "sample_rate": model_sr,
        }

        try:
            if eff_mode == "voice-clone":
                if request.reference is None:
                    raise AiChanError(
                        "E_REF_AUDIO_INVALID",
                        "mlx-qwen3-tts voice-clone mode requires validated BYOR reference audio "
                        "(--refs-manifest refs_local/refs_manifest.yaml)",
                    )
                ref_samples = _load_resampled_ref_pcm(request.reference.entry.audio_path, model_sr)
                try:
                    import mlx.core as mx

                    ref_array: Any = mx.array(ref_samples, dtype=mx.float32)
                except ImportError:
                    ref_array = ref_samples
                meta["ref_sha256"] = request.reference.sha256
                gen = model.generate(
                    text=request.normalized_text,
                    ref_audio=ref_array,
                    ref_text=request.reference.entry.prompt_text,
                    lang_code=language_name,
                    temperature=self.temperature,
                    verbose=False,
                )
            else:
                instruct = build_voice_design_instruct(request)
                meta["instruct"] = instruct
                gen = model.generate_voice_design(
                    text=request.normalized_text,
                    instruct=instruct,
                    language=language_name,
                    temperature=self.temperature,
                    verbose=False,
                )

            for chunk in gen:
                audio_data = getattr(chunk, "audio", chunk)
                if hasattr(audio_data, "tolist"):
                    vals = audio_data.tolist()
                    if vals and isinstance(vals[0], list):
                        vals = [v for row in vals for v in row]
                    collected.extend(float(v) for v in vals)
                else:
                    collected.extend(float(v) for v in audio_data)
        except AiChanError:
            raise
        except Exception as exc:
            raise AiChanError(
                "E_PROVIDER_ERROR",
                f"mlx-qwen3-tts generation failed ({eff_mode}): {exc}",
            ) from exc

        if not collected:
            raise AiChanError(
                "E_PROVIDER_ERROR",
                f"mlx-qwen3-tts returned empty audio for line '{request.line_id}'",
            )

        _write_float_wav_atomic(collected, model_sr, output_raw_path)
        return ProviderResult(provider=self.name, raw_audio_path=output_raw_path, metadata=meta)
