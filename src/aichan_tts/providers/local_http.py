"""Local zero-shot cross-lingual HTTP TTS adapters (GPT-SoVITS, CosyVoice 2, Fish-Speech).

All adapters drive zh/ja/en synthesis from local BYOR Japanese reference audio (`prompt_lang=ja`),
enforce loopback-only endpoints by default to prevent SSRF or accidental reference audio leakage,
and validate returned audio magic bytes before atomic write.
"""

from __future__ import annotations

import base64
import ipaddress
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from aichan_tts.errors import AiChanError
from aichan_tts.providers.base import ProviderResult, SynthesisRequest, TTSProvider

LOOPBACK_HOSTS = {"localhost"}


def _is_loopback_host(hostname: str) -> bool:
    lower = hostname.lower()
    if lower in LOOPBACK_HOSTS:
        return True
    try:
        return ipaddress.ip_address(lower).is_loopback
    except ValueError:
        return False


def ensure_safe_endpoint(endpoint: str, *, allow_remote: bool = False) -> str:
    """Validate URL scheme and block non-loopback hosts unless explicitly opted in."""
    parsed = urlparse(endpoint.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise AiChanError("E_REMOTE_ENDPOINT_BLOCKED", f"invalid TTS endpoint URL: '{endpoint}'")
    if not allow_remote and not _is_loopback_host(parsed.hostname):
        raise AiChanError(
            "E_REMOTE_ENDPOINT_BLOCKED",
            f"endpoint host '{parsed.hostname}' is non-loopback; refusing to transmit local "
            "scripts or BYOR reference audio without explicit --allow-remote",
        )
    return endpoint.rstrip("/")


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, *, allow_remote: bool) -> None:
        self._allow_remote = allow_remote

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        ensure_safe_endpoint(newurl, allow_remote=self._allow_remote)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _looks_like_audio(payload: bytes) -> bool:
    if len(payload) < 12:
        return False
    return (
        payload.startswith(b"RIFF")
        or payload.startswith(b"OggS")
        or payload.startswith(b"fLaC")
        or payload.startswith(b"ID3")
        or payload[:2] in {b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"}
    )


def _post_json_audio(
    url: str,
    body: dict[str, Any],
    timeout_sec: float,
    output_raw_path: Path,
    *,
    allow_remote: bool = False,
) -> None:
    encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={"Content-Type": "application/json", "Accept": "audio/wav, audio/*"},
        method="POST",
    )
    opener = urllib.request.build_opener(_SafeRedirectHandler(allow_remote=allow_remote))
    try:
        with opener.open(req, timeout=timeout_sec) as resp:
            status = getattr(resp, "status", 200)
            payload = resp.read()
    except AiChanError:
        raise
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:200]
        raise AiChanError("E_PROVIDER_ERROR", f"HTTP {exc.code} from {url}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise AiChanError("E_PROVIDER_ERROR", f"failed contacting {url}: {exc}") from exc

    if status != 200:
        raise AiChanError("E_PROVIDER_ERROR", f"unexpected HTTP status {status} from {url}")
    if not _looks_like_audio(payload):
        raise AiChanError(
            "E_PROVIDER_ERROR",
            f"response from {url} is not valid audio (received {len(payload)} bytes)",
        )

    output_raw_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_raw_path.parent / f".{output_raw_path.name}.tmp.{os.getpid()}.raw"
    try:
        tmp_path.write_bytes(payload)
        os.replace(tmp_path, output_raw_path)
    finally:
        tmp_path.unlink(missing_ok=True)


class _LocalZeroShotBase(TTSProvider):
    requires_reference = True

    def __init__(
        self,
        endpoint: str,
        *,
        allow_remote: bool = False,
        timeout_sec: float = 60.0,
    ) -> None:
        self.allow_remote = allow_remote
        self.endpoint = ensure_safe_endpoint(endpoint, allow_remote=allow_remote)
        self.timeout_sec = timeout_sec

    def _require_ref(self, request: SynthesisRequest):
        if request.reference is None:
            raise AiChanError(
                "E_REF_AUDIO_INVALID",
                f"provider '{self.name}' requires validated local BYOR Japanese reference audio "
                "(--refs-manifest refs_local/refs_manifest.yaml)",
            )
        return request.reference

    def cache_signature(self, request: SynthesisRequest) -> dict[str, Any]:
        ref = self._require_ref(request)
        return {
            "provider": self.name,
            "prompt_lang": ref.entry.prompt_lang,
            "ref_sha256": ref.sha256,
            "prompt_text": ref.entry.prompt_text,
            "speed": request.emotion.speed,
            "instruct": request.emotion.instruct,
        }


class GptSoVitsProvider(_LocalZeroShotBase):
    """GPT-SoVITS HTTP API v2 adapter (`POST /tts`) for JP-ref -> zh/ja/en cross-lingual cloning."""

    name = "gpt-sovits"

    def __init__(
        self,
        endpoint: str | None = None,
        *,
        allow_remote: bool = False,
        timeout_sec: float = 60.0,
    ) -> None:
        super().__init__(
            endpoint or os.environ.get("AICHAN_GPT_SOVITS_URL", "http://127.0.0.1:9880"),
            allow_remote=allow_remote,
            timeout_sec=timeout_sec,
        )

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        ref = self._require_ref(request)
        payload = {
            "text": request.normalized_text,
            "text_lang": request.lang,
            "ref_audio_path": str(ref.entry.audio_path),
            "prompt_lang": ref.entry.prompt_lang,
            "prompt_text": ref.entry.prompt_text,
            "speed_factor": request.emotion.speed,
            "media_type": "wav",
            "streaming_mode": False,
        }
        _post_json_audio(
            f"{self.endpoint}/tts",
            payload,
            self.timeout_sec,
            output_raw_path,
            allow_remote=self.allow_remote,
        )
        return ProviderResult(
            provider=self.name,
            raw_audio_path=output_raw_path,
            metadata={"endpoint": self.endpoint, "ref_sha256": ref.sha256},
        )


class CosyVoiceProvider(_LocalZeroShotBase):
    """CosyVoice 2 local HTTP API adapter (`POST /inference_cross_lingual`) with instruct control."""

    name = "cosyvoice"

    def __init__(
        self,
        endpoint: str | None = None,
        *,
        allow_remote: bool = False,
        timeout_sec: float = 60.0,
    ) -> None:
        super().__init__(
            endpoint or os.environ.get("AICHAN_COSYVOICE_URL", "http://127.0.0.1:50000"),
            allow_remote=allow_remote,
            timeout_sec=timeout_sec,
        )

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        ref = self._require_ref(request)
        ref_b64 = base64.b64encode(ref.entry.audio_path.read_bytes()).decode("ascii")
        payload = {
            "tts_text": request.normalized_text,
            "target_lang": request.lang,
            "prompt_lang": ref.entry.prompt_lang,
            "prompt_text": ref.entry.prompt_text,
            "instruct_text": request.emotion.instruct,
            "speed": request.emotion.speed,
            "prompt_wav_base64": ref_b64,
        }
        _post_json_audio(
            f"{self.endpoint}/inference_cross_lingual",
            payload,
            self.timeout_sec,
            output_raw_path,
            allow_remote=self.allow_remote,
        )
        return ProviderResult(
            provider=self.name,
            raw_audio_path=output_raw_path,
            metadata={"endpoint": self.endpoint, "ref_sha256": ref.sha256},
        )


class FishSpeechProvider(_LocalZeroShotBase):
    """Fish-Speech / OpenAudio local HTTP API adapter (`POST /v1/tts`)."""

    name = "fish-speech"

    def __init__(
        self,
        endpoint: str | None = None,
        *,
        allow_remote: bool = False,
        timeout_sec: float = 60.0,
    ) -> None:
        super().__init__(
            endpoint or os.environ.get("AICHAN_FISH_SPEECH_URL", "http://127.0.0.1:8080"),
            allow_remote=allow_remote,
            timeout_sec=timeout_sec,
        )

    def synthesize(self, request: SynthesisRequest, output_raw_path: Path) -> ProviderResult:
        ref = self._require_ref(request)
        ref_b64 = base64.b64encode(ref.entry.audio_path.read_bytes()).decode("ascii")
        payload = {
            "text": request.normalized_text,
            "references": [{"audio": ref_b64, "text": ref.entry.prompt_text}],
            "format": "wav",
            "normalize": True,
        }
        _post_json_audio(
            f"{self.endpoint}/v1/tts",
            payload,
            self.timeout_sec,
            output_raw_path,
            allow_remote=self.allow_remote,
        )
        return ProviderResult(
            provider=self.name,
            raw_audio_path=output_raw_path,
            metadata={"endpoint": self.endpoint, "ref_sha256": ref.sha256},
        )
