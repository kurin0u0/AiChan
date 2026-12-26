"""Security and copyright compliance gate tests for tools/repo/check_private.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from aichan_tts.registry import repo_root


def _load_check_private():
    script = repo_root() / "tools" / "repo" / "check_private.py"
    spec = importlib.util.spec_from_file_location("check_private", script)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_check_private_blocks_audio_weights_and_byor_dirs() -> None:
    mod = _load_check_private()
    assert mod.path_problem("refs_local/claude/makima.wav") is not None
    assert mod.path_problem("models/makima.safetensors") is not None
    assert mod.path_problem("dist/agent_events/claude/zh/a.mp3") is not None
    assert mod.path_problem("random/clip.mp4") is not None
    assert mod.path_problem("checkpoint.ckpt") is not None
    assert mod.path_problem(".env") is not None

    assert mod.path_problem(".env.example") is None
    assert mod.path_problem("characters/claude.yaml") is None
    assert mod.path_problem("scripts/packs/agent_events.yaml") is None


def test_check_private_blocks_personal_paths_emails_and_secrets() -> None:
    mod = _load_check_private()
    # Construct negative test inputs dynamically so literal patterns never sit in tracked source.
    fake_home = "/Users/" + "alice/Desktop/a.txt"
    fake_email = "private.user" + "@" + "gmail.com"
    fake_api_key = "sk-" + "a1b2c3d4" * 5
    assert "home folder path" in mod.line_problems(f"path = {fake_home}")
    assert "e-mail address" in mod.line_problems(f"contact: {fake_email}")
    assert "API key" in mod.line_problems(f"key = {fake_api_key}")

    # Placeholders and GitHub noreply addresses remain clean.
    assert mod.line_problems("example path: /Users/you/AiChan") == []
    assert mod.line_problems("author: 232376910+kurin0u0@users.noreply.github.com") == []
    assert mod.line_problems("contact: name@example.com") == []
    assert Path(repo_root() / "tools" / "repo" / "check_private.py").is_file()
