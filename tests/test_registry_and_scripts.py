"""Contract & compliance tests for character registry, attributions, and tri-lingual voice packs."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from aichan_tts.errors import AiChanError
from aichan_tts.registry import CharacterRegistry, load_voice_pack, repo_root

EXPECTED_EVENTS = {
    "greeting",
    "task_started",
    "task_complete",
    "approval_needed",
    "quota_exhausted",
    "quota_resumed",
    "error",
    "review_passed",
    "idle_reminder",
    "goodbye",
}


def test_registry_loads_all_three_characters_with_exact_attributions() -> None:
    registry = CharacterRegistry.load()
    ids = {p.id for p in registry.all()}
    assert ids == {"claude", "gemini", "chatgpt"}

    claude = registry.get("claude")
    assert claude.status == "active"
    assert claude.enabled is True
    assert claude.source_ref_lang == "ja"
    assert "lmy414/ai-chan-sheets" in claude.visual_reference.repo
    assert "ZipZipPipe" in claude.visual_reference.attribution_text
    assert "Makima" in claude.archetype

    gemini = registry.get("gemini")
    assert gemini.status == "active"
    assert gemini.enabled is True
    assert gemini.source_ref_lang == "ja"
    assert "lmy414/ai-chan-sheets" in gemini.visual_reference.repo
    assert "ZipZipPipe" in gemini.visual_reference.attribution_text
    assert "Keqing" in gemini.archetype

    chatgpt = registry.get("chatgpt")
    assert chatgpt.status == "deferred"
    assert chatgpt.enabled is False
    assert chatgpt.feature_flag == "enable_chatgpt_voice"
    assert "chen-006/meow-ai-arena" in chatgpt.visual_reference.repo
    assert "小叶子XIYZ" in chatgpt.visual_reference.attribution_text
    assert "喵了个猫了个咪了个猫" in chatgpt.visual_reference.attribution_text
    assert any("ai-chan-sheets" in src for src in chatgpt.visual_reference.excluded_sources)


def test_chatgpt_synthesis_refused_by_default_and_gated_by_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AICHAN_ENABLE_CHATGPT_VOICE", raising=False)
    registry = CharacterRegistry.load()
    with pytest.raises(AiChanError) as exc_info:
        registry.require_synthesizable("chatgpt")
    assert exc_info.value.code == "E_CHARACTER_DEFERRED"
    assert exc_info.value.exit_code == 3

    # Explicit opt-in flag unlocks when Owner decides to enable in future.
    unlocked = registry.require_synthesizable("chatgpt", enable_chatgpt_voice=True)
    assert unlocked.id == "chatgpt"


def test_tampered_chatgpt_using_ai_chan_sheets_is_rejected(tmp_path: Path) -> None:
    src = repo_root() / "characters" / "chatgpt.yaml"
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    data["visual_reference"]["repo"] = "https://github.com/lmy414/ai-chan-sheets"
    bad_file = tmp_path / "chatgpt.yaml"
    bad_file.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")

    with pytest.raises(AiChanError) as exc_info:
        CharacterRegistry.load(tmp_path)
    assert exc_info.value.code == "E_SCHEMA_INVALID"


def test_tampered_chatgpt_missing_meow_attribution_is_rejected(tmp_path: Path) -> None:
    src = repo_root() / "characters" / "chatgpt.yaml"
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    data["visual_reference"]["attribution_text"] = "missing credits"
    bad_file = tmp_path / "chatgpt.yaml"
    bad_file.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")

    with pytest.raises(AiChanError) as exc_info:
        CharacterRegistry.load(tmp_path)
    assert exc_info.value.code == "E_SCHEMA_INVALID"


def test_builtin_agent_events_pack_has_exact_60_trilingual_lines() -> None:
    registry = CharacterRegistry.load()
    pack = load_voice_pack(repo_root() / "scripts" / "packs" / "agent_events.yaml", registry=registry)
    assert pack.pack_id == "agent_events"
    assert len(pack.lines) == 60

    matrix = {(line.event, line.character, line.lang) for line in pack.lines}
    assert len(matrix) == 60
    assert {line.event for line in pack.lines} == EXPECTED_EVENTS
    assert {line.character for line in pack.lines} == {"claude", "gemini"}
    assert {line.lang for line in pack.lines} == {"zh", "ja", "en"}


def test_custom_dialogue_example_pack_is_valid() -> None:
    registry = CharacterRegistry.load()
    pack = load_voice_pack(
        repo_root() / "scripts" / "examples" / "custom_dialogue.yaml",
        registry=registry,
    )
    assert pack.pack_id == "custom_dialogue_demo"
    assert len(pack.lines) >= 4


def test_visual_spec_anchors_expression_maps_and_citation_docs_sync() -> None:
    registry = CharacterRegistry.load()

    claude = registry.get("claude")
    assert claude.visual_reference.accent_color == "#C4622D"
    assert len(claude.visual_reference.canonical_anchors) >= 3
    assert set(claude.visual_reference.expression_map) == set(claude.emotions)
    assert any("meow-ai-arena" in src for src in claude.visual_reference.alternative_sources)

    gemini = registry.get("gemini")
    assert gemini.visual_reference.accent_color == "#7B5CD6"
    assert len(gemini.visual_reference.canonical_anchors) >= 3
    assert set(gemini.visual_reference.expression_map) == set(gemini.emotions)
    assert any("meow-ai-arena" in src for src in gemini.visual_reference.alternative_sources)

    chatgpt = registry.get("chatgpt")
    assert chatgpt.visual_reference.accent_color == "#3FB984"
    assert len(chatgpt.visual_reference.canonical_anchors) >= 2
    assert set(chatgpt.visual_reference.expression_map) == set(chatgpt.emotions)

    # Verify visual citations and spec documents carry both upstream repos and verbatim attributions.
    root = repo_root()
    for rel in (
        "THIRD_PARTY_NOTICES.md",
        "characters/LICENSE.md",
        "docs/03-specs/character/ai-chan-visual-citations-neon.md",
        "docs/03-specs/character/ai-chan-visual-spec-neon.md",
    ):
        text = (root / rel).read_text(encoding="utf-8")
        assert "https://github.com/lmy414/ai-chan-sheets" in text, rel
        assert "https://github.com/chen-006/meow-ai-arena" in text, rel
        assert "ZipZipPipe" in text, rel
        assert "角色形象设计参考：小叶子XIYZ；美术和制作：喵了个猫了个咪了个猫" in text, rel


def test_invalid_visual_accent_color_and_unknown_expression_emotion_are_rejected(
    tmp_path: Path,
) -> None:
    src = repo_root() / "characters" / "claude.yaml"
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    data["visual_reference"]["accent_color"] = "orange"
    bad_color = tmp_path / "claude.yaml"
    bad_color.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")

    with pytest.raises(AiChanError) as exc_info:
        CharacterRegistry.load(tmp_path)
    assert exc_info.value.code == "E_SCHEMA_INVALID"

    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    data["visual_reference"]["expression_map"]["nonexistent_emotion"] = "B01_表情_自然微笑"
    bad_color.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")

    with pytest.raises(AiChanError) as exc_info:
        CharacterRegistry.load(tmp_path)
    assert exc_info.value.code == "E_SCHEMA_INVALID"
