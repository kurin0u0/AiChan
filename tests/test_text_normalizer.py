"""Tests for cross-lingual pronunciation lexicon and text safety normalization."""

from __future__ import annotations

import pytest

from aichan_tts.errors import AiChanError
from aichan_tts.text_normalizer import PronunciationLexicon


def test_zh_ja_en_lexicon_normalization_respects_word_boundaries() -> None:
    lexicon = PronunciationLexicon.load()

    raw_zh, norm_zh = lexicon.normalize("请检查 API 和 CI 状态，RAPID 保持不变。", "zh")
    assert "A P I" in norm_zh
    assert "C I" in norm_zh
    assert "RAPID" in norm_zh
    assert raw_zh == "请检查 API 和 CI 状态，RAPID 保持不变。"

    _, norm_ja = lexicon.normalize("GitHub の PR と refiLLMe を確認します。", "ja")
    assert "ギットハブ" in norm_ja
    assert "プルリクエスト" in norm_ja
    assert "リフィルミー" in norm_ja

    _, norm_en = lexicon.normalize("This PR passed CI for refiLLMe.", "en")
    assert "pull request" in norm_en
    assert "C I" in norm_en
    assert "refill me" in norm_en


def test_normalize_can_skip_lexicon() -> None:
    lexicon = PronunciationLexicon.load()
    raw, norm = lexicon.normalize("API PR CI", "zh", apply_lexicon=False)
    assert raw == "API PR CI"
    assert norm == "API PR CI"


def test_control_chars_empty_and_overlong_texts_are_rejected() -> None:
    lexicon = PronunciationLexicon.load()

    with pytest.raises(AiChanError) as empty_err:
        lexicon.normalize("   ", "zh")
    assert empty_err.value.code == "E_TEXT_INVALID"

    with pytest.raises(AiChanError) as ctrl_err:
        lexicon.normalize("hello\x00world", "en")
    assert ctrl_err.value.code == "E_TEXT_INVALID"

    with pytest.raises(AiChanError) as long_err:
        lexicon.normalize("a" * 501, "en")
    assert long_err.value.code == "E_TEXT_INVALID"
