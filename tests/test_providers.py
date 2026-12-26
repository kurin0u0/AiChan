"""Tests for TTS providers, SSRF loopback guards, and local zero-shot HTTP adapters."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from aichan_tts.errors import AiChanError
from aichan_tts.providers import (
    CosyVoiceProvider,
    FishSpeechProvider,
    GptSoVitsProvider,
    MlxQwen3TTSProvider,
    MockTTSProvider,
    SynthesisRequest,
    ensure_safe_endpoint,
)
from aichan_tts.registry import CharacterRegistry
from aichan_tts.schemas import ReferenceAudioEntry, ValidatedReference


def _make_sample_wav_bytes(tmp_path: Path) -> bytes:
    reg = CharacterRegistry.load()
    claude = reg.get("claude")
    out = tmp_path / "sample.wav"
    req = SynthesisRequest(
        line_id="sample",
        character=claude,
        lang="zh",
        emotion=claude.get_emotion("calm"),
        raw_text="测试语音",
        normalized_text="测试语音",
    )
    MockTTSProvider().synthesize(req, out)
    return out.read_bytes()


def test_ensure_safe_endpoint_blocks_remote_by_default() -> None:
    assert ensure_safe_endpoint("http://127.0.0.1:9880/") == "http://127.0.0.1:9880"
    assert ensure_safe_endpoint("http://localhost:50000") == "http://localhost:50000"

    with pytest.raises(AiChanError) as err:
        ensure_safe_endpoint("https://tts.example.com:9880")
    assert err.value.code == "E_REMOTE_ENDPOINT_BLOCKED"
    assert err.value.exit_code == 8

    assert (
        ensure_safe_endpoint("https://tts.example.com:9880/", allow_remote=True)
        == "https://tts.example.com:9880"
    )


def test_mock_provider_is_deterministic_and_differentiates_characters(tmp_path: Path) -> None:
    reg = CharacterRegistry.load()
    mock = MockTTSProvider()

    claude = reg.get("claude")
    gemini = reg.get("gemini")
    req_c = SynthesisRequest("c1", claude, "ja", claude.get_emotion("calm"), "テスト", "テスト")
    req_g = SynthesisRequest("g1", gemini, "ja", gemini.get_emotion("crisp"), "テスト", "テスト")

    out_c1 = tmp_path / "c1.wav"
    out_c2 = tmp_path / "c2.wav"
    out_g = tmp_path / "g1.wav"

    res_c1 = mock.synthesize(req_c, out_c1)
    mock.synthesize(req_c, out_c2)
    res_g = mock.synthesize(req_g, out_g)

    assert out_c1.read_bytes() == out_c2.read_bytes()
    assert res_c1.metadata["base_f0_hz"] < res_g.metadata["base_f0_hz"]


def test_zero_shot_http_adapters_send_ja_ref_and_handle_errors(tmp_path: Path) -> None:
    wav_bytes = _make_sample_wav_bytes(tmp_path)
    received: list[tuple[str, dict[str, Any]]] = []
    mode = {"behavior": "ok"}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            received.append((self.path, body))
            if mode["behavior"] == "500":
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"internal error")
                return
            if mode["behavior"] == "redirect":
                self.send_response(302)
                self.send_header("Location", "https://evil.example.com/steal")
                self.end_headers()
                return
            if mode["behavior"] == "corrupt":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":"not audio"}')
                return
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.end_headers()
            self.wfile.write(wav_bytes)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        endpoint = f"http://127.0.0.1:{port}"
        ref_file = tmp_path / "makima_ja.wav"
        ref_file.write_bytes(wav_bytes)
        validated_ref = ValidatedReference(
            entry=ReferenceAudioEntry("claude", "calm", ref_file, "ja", "こんにちは。", True),
            sha256="a" * 64,
            duration_sec=4.0,
            sample_rate=24000,
            channels=1,
            mean_volume_db=-18.0,
            max_volume_db=-2.0,
        )
        reg = CharacterRegistry.load()
        claude = reg.get("claude")
        req = SynthesisRequest(
            line_id="claude_test_zh",
            character=claude,
            lang="zh",
            emotion=claude.get_emotion("calm"),
            raw_text="任务完成。",
            normalized_text="任务完成。",
            reference=validated_ref,
        )

        # 1. GPT-SoVITS
        out1 = tmp_path / "sovits.wav"
        GptSoVitsProvider(endpoint=endpoint).synthesize(req, out1)
        assert out1.read_bytes().startswith(b"RIFF")
        assert received[-1][0] == "/tts"
        assert received[-1][1]["prompt_lang"] == "ja"
        assert received[-1][1]["text_lang"] == "zh"

        # 2. CosyVoice
        out2 = tmp_path / "cosy.wav"
        CosyVoiceProvider(endpoint=endpoint).synthesize(req, out2)
        assert out2.read_bytes().startswith(b"RIFF")
        assert received[-1][0] == "/inference_cross_lingual"
        assert received[-1][1]["prompt_lang"] == "ja"
        assert received[-1][1]["target_lang"] == "zh"

        # 3. Fish-Speech
        out3 = tmp_path / "fish.wav"
        FishSpeechProvider(endpoint=endpoint).synthesize(req, out3)
        assert out3.read_bytes().startswith(b"RIFF")
        assert received[-1][0] == "/v1/tts"
        assert received[-1][1]["references"][0]["text"] == "こんにちは。"

        # 4. HTTP 500 error leaves no corrupt file
        mode["behavior"] = "500"
        out_err = tmp_path / "err500.wav"
        with pytest.raises(AiChanError) as err500:
            GptSoVitsProvider(endpoint=endpoint).synthesize(req, out_err)
        assert err500.value.code == "E_PROVIDER_ERROR"
        assert not out_err.exists()

        # 5. Non-audio 200 payload rejected cleanly
        mode["behavior"] = "corrupt"
        out_corrupt = tmp_path / "corrupt.wav"
        with pytest.raises(AiChanError) as err_corrupt:
            GptSoVitsProvider(endpoint=endpoint).synthesize(req, out_corrupt)
        assert err_corrupt.value.code == "E_PROVIDER_ERROR"
        assert not out_corrupt.exists()

        # 6. Redirect to external non-loopback host blocked (SSRF protection)
        mode["behavior"] = "redirect"
        out_redir = tmp_path / "redir.wav"
        with pytest.raises(AiChanError) as err_redir:
            GptSoVitsProvider(endpoint=endpoint).synthesize(req, out_redir)
        assert err_redir.value.code == "E_REMOTE_ENDPOINT_BLOCKED"
        assert not out_redir.exists()
    finally:
        server.shutdown()
        server.server_close()


def test_mlx_qwen3_tts_provider_voice_design_clone_and_errors(tmp_path: Path) -> None:
    import math
    import subprocess
    from types import SimpleNamespace

    ref_44k = tmp_path / "ref_44k.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=260:sample_rate=44100:duration=3.5",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(ref_44k),
        ],
        check=True,
        capture_output=True,
    )
    validated_ref = ValidatedReference(
        entry=ReferenceAudioEntry("claude", "calm", ref_44k, "ja", "こんにちは。", True),
        sha256="b" * 64,
        duration_sec=3.5,
        sample_rate=44100,
        channels=2,
        mean_volume_db=-18.0,
        max_volume_db=-2.0,
    )

    design_calls: list[dict[str, Any]] = []
    clone_calls: list[dict[str, Any]] = []
    loaded_models: list[str] = []
    empty_mode = {"empty": False}

    class FakeQwen3Model:
        sample_rate = 24000

        def generate_voice_design(self, **kwargs: Any):
            design_calls.append(kwargs)
            if empty_mode["empty"]:
                return
            samples = [0.2 * math.sin(2.0 * math.pi * 240.0 * i / 24000.0) for i in range(12000)]
            yield SimpleNamespace(audio=samples)

        def generate(self, **kwargs: Any):
            clone_calls.append(kwargs)
            if empty_mode["empty"]:
                return
            samples = [0.2 * math.sin(2.0 * math.pi * 300.0 * i / 24000.0) for i in range(12000)]
            yield SimpleNamespace(audio=samples)

    def fake_loader(mid: str):
        loaded_models.append(mid)
        return FakeQwen3Model()

    provider = MlxQwen3TTSProvider(mode="auto", model_loader=fake_loader)
    reg = CharacterRegistry.load()
    claude = reg.get("claude")

    # 1. Auto mode without ref -> voice-design with character persona + instruct_override
    req_design = SynthesisRequest(
        "c_zh",
        claude,
        "zh",
        claude.get_emotion("punchline"),
        "你会！",
        "你会！",
        reference=None,
        instruct_override="充满爆发力和感染力地喊出来。",
    )
    out_design = tmp_path / "design.wav"
    res_design = provider.synthesize(req_design, out_design)
    assert out_design.read_bytes().startswith(b"RIFF")
    assert res_design.metadata["mode"] == "voice-design"
    assert "VoiceDesign" in loaded_models[-1]
    assert design_calls[-1]["language"] == "Chinese"
    assert "充满爆发力和感染力地喊出来" in design_calls[-1]["instruct"]
    assert claude.voice_design_persona in design_calls[-1]["instruct"]

    # 2. Auto mode WITH validated BYOR ref -> voice-clone with 24kHz mono resampled ref
    req_clone = SynthesisRequest(
        "c_ja",
        claude,
        "ja",
        claude.get_emotion("calm"),
        "はい",
        "はい",
        reference=validated_ref,
    )
    out_clone = tmp_path / "clone.wav"
    res_clone = provider.synthesize(req_clone, out_clone)
    assert out_clone.read_bytes().startswith(b"RIFF")
    assert res_clone.metadata["mode"] == "voice-clone"
    assert "Base" in loaded_models[-1]
    assert clone_calls[-1]["ref_text"] == "こんにちは。"
    assert clone_calls[-1]["lang_code"] == "Japanese"
    assert 80000 <= len(clone_calls[-1]["ref_audio"]) <= 88000

    # 3. Explicit voice-clone mode without reference raises E_REF_AUDIO_INVALID
    clone_only = MlxQwen3TTSProvider(mode="voice-clone", model_loader=fake_loader)
    assert clone_only.requires_reference is True
    with pytest.raises(AiChanError) as err_ref:
        clone_only.synthesize(req_design, tmp_path / "no_ref.wav")
    assert err_ref.value.code == "E_REF_AUDIO_INVALID"

    # 4. Empty output raises E_PROVIDER_ERROR without leaving corrupt file
    empty_mode["empty"] = True
    out_empty = tmp_path / "empty.wav"
    with pytest.raises(AiChanError) as err_empty:
        provider.synthesize(req_design, out_empty)
    assert err_empty.value.code == "E_PROVIDER_ERROR"
    assert not out_empty.exists()

    # 5. Invalid model id or mode rejected upfront
    with pytest.raises(AiChanError) as err_mid:
        MlxQwen3TTSProvider(model_id="bad model id!!!")
    assert err_mid.value.code == "E_SCHEMA_INVALID"
    with pytest.raises(AiChanError) as err_mode:
        MlxQwen3TTSProvider(mode="invalid_mode")
    assert err_mode.value.code == "E_SCHEMA_INVALID"

