"""Native Apple Silicon MLX CosyVoice 2 / 3 zero-shot cross-lingual provider.

Runs `mlx-community/CosyVoice2-0.5B-8bit` (or CosyVoice 3 MLX models) in-process via
`mlx-audio-plus` with zero PyTorch dependency, automatic 24 kHz mono resampling of
local BYOR Japanese reference audio, and empirically tuned cross-lingual mode routing:
  - ja -> ja: zero-shot (ref_audio + ref_text) for highest speaker fidelity
  - ja -> zh (with emotion instruct): instruct (ref_audio + instruct_text) for natural pacing
  - ja -> en (or no instruct): cross-lingual (ref_audio only)
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import types
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

from aichan_tts.errors import AiChanError
from aichan_tts.providers.base import ProviderResult, SynthesisRequest, TTSProvider

DEFAULT_MLX_COSYVOICE_MODEL = "mlx-community/CosyVoice2-0.5B-8bit"
VALID_MLX_MODES = ("auto", "instruct", "zero-shot", "cross-lingual")
HF_MODEL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*$")

# Concise CosyVoice2-native instruct prompts (<= 12 chars) prevent the 0.5B LLM from
# leaking long multi-clause director notes into spoken speech tokens.
COSYVOICE_INSTRUCT_PROMPTS: dict[str, str] = {
    "calm": "用平静柔和的语气说",
    "gentle_control": "用温柔缓慢的语气说",
    "pleased": "用温和微笑的语气说",
    "warning": "用冷静严肃的语气说",
    "crisp": "用清脆干脆的语气说",
    "proud": "用自信轻快的语气说",
    "urgent": "用认真干脆的语气说",
    "serious": "用坚定严肃的语气说",
    "thesis": "用沉稳缓慢的语气说",
    "narrative": "用温和自然的语气说",
    "vivid": "用轻快生动的语气说",
    "turning_point": "用冷静克制的语气说",
    "punchline": "用清晰笃定的语气说",
    "intimate": "用温柔轻声的语气说",
}


def format_cosyvoice_instruct(request: SynthesisRequest) -> str:
    """Return a concise, leak-safe CosyVoice2 instruct directive for the requested emotion."""
    mapped = COSYVOICE_INSTRUCT_PROMPTS.get(request.emotion.name)
    if mapped:
        return mapped
    first_clause = re.split(r"[，,。.;；!！?？]", request.emotion.instruct.strip())[0][:12]
    return f"用{first_clause}的语气说" if first_clause else "用平静自然的语气说"

_MODEL_CACHE: dict[str, Any] = {}


def _ensure_cosyvoice2_no_torch_shim() -> None:
    """Avoid forcing a 1.5 GB PyTorch install solely for mlx-audio-plus's unused convert CLI."""
    if "torch" in sys.modules or "mlx_audio.tts.models.cosyvoice2.scripts.convert" in sys.modules:
        return
    try:
        import torch  # noqa: F401
    except ImportError:
        scripts_pkg = types.ModuleType("mlx_audio.tts.models.cosyvoice2.scripts")
        scripts_pkg.__path__ = []
        conv_mod = types.ModuleType("mlx_audio.tts.models.cosyvoice2.scripts.convert")
        conv_mod.convert_from_source = None  # type: ignore[attr-defined]
        sys.modules["mlx_audio.tts.models.cosyvoice2.scripts"] = scripts_pkg
        sys.modules["mlx_audio.tts.models.cosyvoice2.scripts.convert"] = conv_mod


def _load_mlx_model(model_id: str) -> Any:
    if model_id in _MODEL_CACHE:
        return _MODEL_CACHE[model_id]
    try:
        import mlx.core  # noqa: F401
    except ImportError as exc:
        raise AiChanError(
            "E_PROVIDER_ERROR",
            "mlx-cosyvoice requires Apple Silicon with `pip install -e '.[mlx]'`",
        ) from exc
    _ensure_cosyvoice2_no_torch_shim()
    try:
        from mlx_audio.tts.utils import load_model
    except ImportError as exc:
        raise AiChanError(
            "E_PROVIDER_ERROR",
            "mlx-audio-plus is not installed; run `pip install -e '.[mlx]'`",
        ) from exc
    try:
        model = load_model(model_id)
    except Exception as exc:
        raise AiChanError(
            "E_PROVIDER_ERROR",
            f"failed loading MLX model '{model_id}': {exc}",
        ) from exc
    _MODEL_CACHE[model_id] = model
    return model


def _load_resampled_ref_pcm(audio_path: Path, target_sr: int) -> list[float]:
    """Resample any BYOR reference clip cleanly to mono target_sr float samples in [-1, 1]."""
    with tempfile.TemporaryDirectory(prefix="aichan_mlxref_") as tmp_dir:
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
    import array

    pcm = array.array("h")
    pcm.frombytes(raw)
    return [sample / 32768.0 for sample in pcm]


def _write_float_wav_atomic(samples: list[float], sample_rate: int, dest: Path) -> None:
    import array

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


def resolve_mlx_mode(requested_mode: str, request: SynthesisRequest) -> str:
    """Resolve effective CosyVoice inference mode from requested mode and language pair."""
    if requested_mode != "auto":
        return requested_mode
    ref = request.reference
    if ref is not None and request.lang == ref.entry.prompt_lang:
        return "zero-shot"
    if request.lang == "zh" and request.emotion.instruct.strip():
        return "instruct"
    return "cross-lingual"


class MlxCosyVoiceProvider(TTSProvider):
    """In-process Apple Silicon MLX CosyVoice2 / CosyVoice3 zero-shot provider."""

    name = "mlx-cosyvoice"
    requires_reference = True

    def __init__(
        self,
        *,
        model_id: str | None = None,
        mode: str | None = None,
        temperature: float = 0.6,
        model_loader: Callable[[str], Any] | None = None,
    ) -> None:
        resolved_model = (
            model_id or os.environ.get("AICHAN_MLX_MODEL") or DEFAULT_MLX_COSYVOICE_MODEL
        ).strip()
        if not HF_MODEL_ID_RE.fullmatch(resolved_model) and not Path(resolved_model).is_dir():
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"invalid MLX model identifier or directory: '{resolved_model}'",
            )
        resolved_mode = (
            mode or os.environ.get("AICHAN_MLX_COSYVOICE_MODE") or "auto"
        ).strip().lower()
        if resolved_mode not in VALID_MLX_MODES:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"invalid mlx-cosyvoice mode '{resolved_mode}' (expected one of {VALID_MLX_MODES})",
            )
        self.model_id = resolved_model
        self.mode = resolved_mode
        self.temperature = float(temperature)
        self._model_loader = model_loader or _load_mlx_model

    def _require_ref(self, request: SynthesisRequest):
        if request.reference is None:
            raise AiChanError(
                "E_REF_AUDIO_INVALID",
                "provider 'mlx-cosyvoice' requires validated local BYOR Japanese reference audio "
                "(--refs-manifest refs_local/refs_manifest.yaml)",
            )
        return request.reference

    def cache_signature(self, request: SynthesisRequest) -> dict[str, Any]:
        ref = self._require_ref(request)
        effective_mode = resolve_mlx_mode(self.mode, request)
        return {
            "provider": self.name,
            "model_id": self.model_id,
            "mode": effective_mode,
            "prompt_lang": ref.entry.prompt_lang,
            "ref_sha256": ref.sha256,
            "prompt_text": ref.entry.prompt_text if effective_mode == "zero-shot" else None,
            "instruct": format_cosyvoice_instruct(request) if effective_mode == "instruct" else None,
            "speed": request.emotion.speed,
            "temperature": self.temperature,
        }

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        ref = self._require_ref(request)
        effective_mode = resolve_mlx_mode(self.mode, request)
        model = self._model_loader(self.model_id)
        model_sr = int(getattr(model, "sample_rate", 24000))

        ref_samples = _load_resampled_ref_pcm(ref.entry.audio_path, model_sr)
        try:
            import mlx.core as mx

            ref_array: Any = mx.array(ref_samples, dtype=mx.float32)
        except ImportError:
            ref_array = ref_samples

        ref_text = ref.entry.prompt_text if effective_mode == "zero-shot" else None
        instruct_text = format_cosyvoice_instruct(request) if effective_mode == "instruct" else None

        collected: list[float] = []
        try:
            for chunk in model.generate(
                text=request.normalized_text,
                ref_audio=ref_array,
                ref_text=ref_text,
                instruct_text=instruct_text,
                speed=request.emotion.speed,
                temperature=self.temperature,
                verbose=False,
            ):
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
                f"mlx-cosyvoice generation failed ({effective_mode}): {exc}",
            ) from exc

        if not collected:
            raise AiChanError(
                "E_PROVIDER_ERROR",
                f"mlx-cosyvoice returned empty audio for line '{request.line_id}'",
            )

        _write_float_wav_atomic(collected, model_sr, output_raw_path)
        return ProviderResult(
            provider=self.name,
            raw_audio_path=output_raw_path,
            metadata={
                "model_id": self.model_id,
                "mode": effective_mode,
                "sample_rate": model_sr,
                "ref_sha256": ref.sha256,
            },
        )
