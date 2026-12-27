"""Tests for BYOR local Japanese reference audio compliance and acoustic quality checks."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from aichan_tts.errors import AiChanError
from aichan_tts.reference_validator import (
    init_local_refs_scaffold,
    load_refs_manifest,
    validate_reference_entry,
)
from aichan_tts.schemas import ReferenceAudioEntry


def _make_wav(
    dest: Path,
    *,
    duration: float = 5.0,
    sample_rate: int = 24000,
    amplitude: float = 0.25,
    silence: bool = False,
) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    src_filter = (
        f"anullsrc=r={sample_rate}:cl=mono"
        if silence
        else f"sine=frequency=330:sample_rate={sample_rate}:duration={duration}"
    )
    af = f"volume={amplitude}" if not silence else "anull"
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        src_filter,
        "-t",
        str(duration),
        "-af",
        af,
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(dest),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    return dest


def test_valid_untracked_japanese_reference_passes(tmp_path: Path) -> None:
    wav = _make_wav(tmp_path / "refs_local" / "claude" / "makima_ja_calm.wav", duration=5.0)
    entry = ReferenceAudioEntry(
        character="claude",
        emotion="calm",
        audio_path=wav,
        prompt_lang="ja",
        prompt_text="今日はいい天気ですね。",
        non_commercial_ack=True,
    )
    res = validate_reference_entry(entry)
    assert 4.8 <= res.duration_sec <= 5.2
    assert res.sample_rate == 24000
    assert len(res.sha256) == 64


def test_git_tracked_reference_triggers_compliance_error(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    wav = _make_wav(repo / "leaked_ref.wav", duration=4.5)
    subprocess.run(["git", "add", "leaked_ref.wav"], cwd=repo, check=True, capture_output=True)

    entry = ReferenceAudioEntry(
        character="claude",
        emotion="calm",
        audio_path=wav,
        prompt_lang="ja",
        prompt_text="テスト音声です。",
        non_commercial_ack=True,
    )
    with pytest.raises(AiChanError) as exc_info:
        validate_reference_entry(entry)
    assert exc_info.value.code == "E_COMPLIANCE_TRACKED_REF"
    assert exc_info.value.exit_code == 6


def test_reference_rejects_short_silent_clipped_low_sr_and_missing_ack(tmp_path: Path) -> None:
    short_wav = _make_wav(tmp_path / "short.wav", duration=1.5)
    with pytest.raises(AiChanError) as err_short:
        validate_reference_entry(
            ReferenceAudioEntry("claude", "calm", short_wav, "ja", "テスト", True)
        )
    assert err_short.value.code == "E_REF_AUDIO_INVALID"

    silent_wav = _make_wav(tmp_path / "silent.wav", duration=5.0, silence=True)
    with pytest.raises(AiChanError) as err_silent:
        validate_reference_entry(
            ReferenceAudioEntry("claude", "calm", silent_wav, "ja", "テスト", True)
        )
    assert err_silent.value.code == "E_REF_AUDIO_INVALID"

    clipped_wav = _make_wav(tmp_path / "clipped.wav", duration=5.0, amplitude=25.0)
    with pytest.raises(AiChanError) as err_clip:
        validate_reference_entry(
            ReferenceAudioEntry("claude", "calm", clipped_wav, "ja", "テスト", True)
        )
    assert err_clip.value.code == "E_REF_AUDIO_INVALID"

    low_sr_wav = _make_wav(tmp_path / "low_sr.wav", duration=5.0, sample_rate=8000)
    with pytest.raises(AiChanError) as err_sr:
        validate_reference_entry(
            ReferenceAudioEntry("claude", "calm", low_sr_wav, "ja", "テスト", True)
        )
    assert err_sr.value.code == "E_REF_AUDIO_INVALID"

    good_wav = _make_wav(tmp_path / "good.wav", duration=5.0)
    with pytest.raises(AiChanError) as err_ack:
        validate_reference_entry(
            ReferenceAudioEntry("claude", "calm", good_wav, "ja", "テスト", False)
        )
    assert err_ack.value.code == "E_REF_AUDIO_INVALID"

    with pytest.raises(AiChanError) as err_lang:
        validate_reference_entry(
            ReferenceAudioEntry("claude", "calm", good_wav, "zh", "测试", True)
        )
    assert err_lang.value.code == "E_REF_AUDIO_INVALID"


def test_init_local_refs_scaffold_and_manifest_load(tmp_path: Path) -> None:
    refs_dir = tmp_path / "refs_local"
    example = init_local_refs_scaffold(refs_dir)
    assert example.is_file()
    assert (refs_dir / "claude").is_dir()
    assert (refs_dir / "gemini").is_dir()
    entries = load_refs_manifest(example)
    assert len(entries) == 2
    assert {e.character for e in entries} == {"claude", "gemini"}
    assert all(e.prompt_lang == "ja" for e in entries)
