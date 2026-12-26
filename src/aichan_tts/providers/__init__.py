"""Provider factory and exports."""

from __future__ import annotations

from aichan_tts.errors import AiChanError
from aichan_tts.providers.base import ProviderResult, SynthesisRequest, TTSProvider
from aichan_tts.providers.edge_tts_provider import EdgeTTSProvider
from aichan_tts.providers.local_http import (
    CosyVoiceProvider,
    FishSpeechProvider,
    GptSoVitsProvider,
    ensure_safe_endpoint,
)
from aichan_tts.providers.macos_say import MacOSSayProvider
from aichan_tts.providers.mlx_qwen3_tts import (
    DEFAULT_MLX_VOICE_CLONE_MODEL,
    DEFAULT_MLX_VOICE_DESIGN_MODEL,
    VALID_MLX_MODES,
    MlxQwen3TTSProvider,
)
from aichan_tts.providers.mock import MockTTSProvider

PROVIDER_NAMES = (
    "mock",
    "macos-say",
    "edge-tts",
    "mlx-qwen3-tts",
    "gpt-sovits",
    "cosyvoice",
    "fish-speech",
)


def create_provider(
    name: str,
    *,
    endpoint: str | None = None,
    allow_remote: bool = False,
    timeout_sec: float = 60.0,
    model_id: str | None = None,
    mlx_mode: str | None = None,
) -> TTSProvider:
    key = name.strip().lower()
    if key == "mock":
        return MockTTSProvider()
    if key == "macos-say":
        return MacOSSayProvider()
    if key == "edge-tts":
        return EdgeTTSProvider()
    if key == "mlx-qwen3-tts":
        return MlxQwen3TTSProvider(model_id=model_id, mode=mlx_mode)
    if key == "gpt-sovits":
        return GptSoVitsProvider(endpoint=endpoint, allow_remote=allow_remote, timeout_sec=timeout_sec)
    if key == "cosyvoice":
        return CosyVoiceProvider(endpoint=endpoint, allow_remote=allow_remote, timeout_sec=timeout_sec)
    if key == "fish-speech":
        return FishSpeechProvider(endpoint=endpoint, allow_remote=allow_remote, timeout_sec=timeout_sec)
    raise AiChanError(
        "E_SCHEMA_INVALID",
        f"unknown provider '{name}' (available: {', '.join(PROVIDER_NAMES)})",
    )


__all__ = [
    "DEFAULT_MLX_VOICE_CLONE_MODEL",
    "DEFAULT_MLX_VOICE_DESIGN_MODEL",
    "PROVIDER_NAMES",
    "VALID_MLX_MODES",
    "CosyVoiceProvider",
    "EdgeTTSProvider",
    "FishSpeechProvider",
    "GptSoVitsProvider",
    "MacOSSayProvider",
    "MlxQwen3TTSProvider",
    "MockTTSProvider",
    "ProviderResult",
    "SynthesisRequest",
    "TTSProvider",
    "create_provider",
    "ensure_safe_endpoint",
]
