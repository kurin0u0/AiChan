"""End-to-end tests for FFmpeg mastering, idempotent caching, manifests, and CLI."""

from __future__ import annotations

import json
from pathlib import Path

from aichan_tts.cli import main as cli_main
from aichan_tts.pipeline import build_voice_pack, synthesize_single_line
from aichan_tts.registry import repo_root
from aichan_tts.schemas import MasteringConfig


def test_single_line_multiformat_mastering_and_cli(tmp_path: Path) -> None:
    res = synthesize_single_line(
        character_id="claude",
        lang="zh",
        text="任务完成，请检查 API 与 CI 结果。",
        out_dir=tmp_path / "single",
        line_id="test_line",
        emotion="pleased",
        provider_name="mock",
        mastering=MasteringConfig(formats=("wav", "mp3", "ogg")),
    )
    assert set(res.files.keys()) == {"wav", "mp3", "ogg"}
    for fmt, rec in res.files.items():
        full = tmp_path / "single" / rec.path
        assert full.is_file()
        assert rec.bytes > 0
        assert rec.duration_sec > 0.3
        assert len(rec.sha256) == 64
        assert rec.path.endswith(f".{fmt}")
    assert "A P I" in res.normalized_text


def test_build_pack_filtering_idempotency_and_manifest(tmp_path: Path) -> None:
    pack_yaml = repo_root() / "scripts" / "packs" / "agent_events.yaml"
    out_root = tmp_path / "dist"

    summary1 = build_voice_pack(
        pack_path=pack_yaml,
        out_dir=out_root,
        provider_name="mock",
        characters_filter={"claude", "gemini"},
        langs_filter={"zh", "ja"},
        events_filter={"greeting", "task_complete"},
        mastering=MasteringConfig(formats=("wav", "mp3")),
    )
    assert summary1.total == 8
    assert summary1.synthesized == 8
    assert summary1.cached == 0
    assert summary1.manifest_path.is_file()

    manifest = json.loads(summary1.manifest_path.read_text(encoding="utf-8"))
    assert manifest["pack_id"] == "agent_events"
    assert set(manifest["attributions"].keys()) == {"claude", "gemini"}
    assert "ZipZipPipe" in manifest["attributions"]["claude"]["attribution"]
    assert len(manifest["items"]) == 8

    # Second run with identical parameters hits SHA-256 cache 100%.
    summary2 = build_voice_pack(
        pack_path=pack_yaml,
        out_dir=out_root,
        provider_name="mock",
        characters_filter={"claude", "gemini"},
        langs_filter={"zh", "ja"},
        events_filter={"greeting", "task_complete"},
        mastering=MasteringConfig(formats=("wav", "mp3")),
    )
    assert summary2.total == 8
    assert summary2.synthesized == 0
    assert summary2.cached == 8

    # --force invalidates cache and resynthesizes all 8 lines.
    summary3 = build_voice_pack(
        pack_path=pack_yaml,
        out_dir=out_root,
        provider_name="mock",
        characters_filter={"claude", "gemini"},
        langs_filter={"zh", "ja"},
        events_filter={"greeting", "task_complete"},
        mastering=MasteringConfig(formats=("wav", "mp3")),
        force=True,
    )
    assert summary3.synthesized == 8
    assert summary3.cached == 0


def test_cli_commands_and_deferred_chatgpt_exit_code(tmp_path: Path) -> None:
    assert cli_main(["list-characters", "--json"]) == 0
    assert cli_main(["validate-scripts"]) == 0

    exit_code = cli_main(
        [
            "synth-line",
            "--character",
            "chatgpt",
            "--lang",
            "zh",
            "--text",
            "hello",
            "--out-dir",
            str(tmp_path / "blocked"),
        ]
    )
    assert exit_code == 3
    assert not (tmp_path / "blocked").exists()

    rc_build = cli_main(
        [
            "build-pack",
            "--pack",
            str(repo_root() / "scripts" / "examples" / "custom_dialogue.yaml"),
            "--out-dir",
            str(tmp_path / "demo_out"),
            "--provider",
            "mock",
            "--formats",
            "wav",
        ]
    )
    assert rc_build == 0
    assert (tmp_path / "demo_out" / "custom_dialogue_demo" / "manifest.json").is_file()


def test_security_and_edge_cases_path_traversal_emotion_and_opus_rate(tmp_path: Path) -> None:
    import pytest

    from aichan_tts.errors import AiChanError

    # 1. Path traversal in line_id blocked
    with pytest.raises(AiChanError) as trav:
        synthesize_single_line(
            character_id="claude",
            lang="zh",
            text="安全测试",
            out_dir=tmp_path / "out",
            line_id="../../escape",
            provider_name="mock",
        )
    assert trav.value.code == "E_SCHEMA_INVALID"

    # 2. Unknown emotion fails explicitly instead of silent fallback
    with pytest.raises(AiChanError) as bad_emo:
        synthesize_single_line(
            character_id="claude",
            lang="zh",
            text="情绪测试",
            out_dir=tmp_path / "out",
            line_id="emo_test",
            emotion="nonexistent_emotion",
            provider_name="mock",
        )
    assert bad_emo.value.code == "E_SCHEMA_INVALID"

    # 3. 44.1kHz + ogg snaps Opus rate to 48kHz without failing
    res = synthesize_single_line(
        character_id="gemini",
        lang="ja",
        text="サンプリングレート互換テストよ。",
        out_dir=tmp_path / "opus44k",
        line_id="opus_compat",
        emotion="crisp",
        provider_name="mock",
        mastering=MasteringConfig(sample_rate=44100, formats=("wav", "ogg")),
    )
    assert res.files["wav"].sample_rate == 44100
    assert res.files["ogg"].sample_rate == 48000


def test_longform_charades_narration_stitch_and_warmth_eq(tmp_path: Path) -> None:
    pack_yaml = repo_root() / "scripts" / "examples" / "charades_readme.yaml"
    summary = build_voice_pack(
        pack_path=pack_yaml,
        out_dir=tmp_path / "narr",
        provider_name="mock",
        events_filter={"opening", "prop_7", "epilogue"},
        stitch=True,
        mastering=MasteringConfig(formats=("wav", "mp3"), vocal_warmth=True),
    )
    assert summary.total == 7
    assert "claude/zh" in summary.stitched_tracks
    stitched_wav = summary.out_dir / summary.stitched_tracks["claude/zh"]["wav"].path
    stitched_mp3 = summary.out_dir / summary.stitched_tracks["claude/zh"]["mp3"].path
    assert stitched_wav.is_file()
    assert stitched_mp3.is_file()
    # Stitched duration must exceed the sum of pauses alone (~5.6s) + spoken audio.
    assert summary.stitched_tracks["claude/zh"]["wav"].duration_sec > 7.0
    manifest = json.loads(summary.manifest_path.read_text(encoding="utf-8"))
    assert "claude/zh" in manifest["stitched_tracks"]
    # Verify pronunciation fixes applied to CharADEs README lines.
    opening_norm = {item["id"]: item["normalized_text"] for item in manifest["items"]}
    assert "比画" in opening_norm["s02_tagline"]
    assert "A D E" in opening_norm["s03_subtitle"]
    assert "Charades" in opening_norm["s01_title"]


