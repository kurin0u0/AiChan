"""Cross-lingual pronunciation lexicon and safe text normalization."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from aichan_tts.errors import AiChanError
from aichan_tts.registry import repo_root
from aichan_tts.schemas import SUPPORTED_LANGS

MAX_TEXT_LENGTH = 500
ASCII_WORD_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


class PronunciationLexicon:
    """Language-scoped technical term pronunciation map."""

    def __init__(self, languages: dict[str, dict[str, str]]) -> None:
        self._languages = {lang: dict(mapping) for lang, mapping in languages.items()}

    @classmethod
    def load(cls, path: Path | None = None) -> PronunciationLexicon:
        lex_path = path or (repo_root() / "characters" / "pronunciation_lexicon.yaml")
        try:
            raw = yaml.safe_load(lex_path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            raise AiChanError("E_SCHEMA_INVALID", f"failed to load lexicon {lex_path}: {exc}") from exc
        if not isinstance(raw, dict) or not isinstance(raw.get("languages"), dict):
            raise AiChanError("E_SCHEMA_INVALID", f"{lex_path}: missing 'languages' mapping")
        parsed: dict[str, dict[str, str]] = {}
        for lang, mapping in raw["languages"].items():
            if lang not in SUPPORTED_LANGS:
                raise AiChanError("E_SCHEMA_INVALID", f"{lex_path}: unsupported lang '{lang}'")
            if not isinstance(mapping, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in mapping.items()
            ):
                raise AiChanError("E_SCHEMA_INVALID", f"{lex_path}: invalid entries for '{lang}'")
            parsed[lang] = dict(mapping)
        return cls(parsed)

    def normalize(self, text: str, lang: str, *, apply_lexicon: bool = True) -> tuple[str, str]:
        """Validate safety constraints and apply language-scoped pronunciation hints."""
        if lang not in SUPPORTED_LANGS:
            raise AiChanError("E_SCHEMA_INVALID", f"unsupported language '{lang}'")
        if not isinstance(text, str):
            raise AiChanError("E_TEXT_INVALID", "text must be a string")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
            raise AiChanError("E_TEXT_INVALID", "text contains forbidden ASCII control characters")
        cleaned = " ".join(text.strip().split())
        if not cleaned:
            raise AiChanError("E_TEXT_INVALID", "text must not be empty")
        if len(cleaned) > MAX_TEXT_LENGTH:
            raise AiChanError(
                "E_TEXT_INVALID",
                f"text length {len(cleaned)} exceeds max limit {MAX_TEXT_LENGTH}",
            )

        if not apply_lexicon:
            return cleaned, cleaned

        entries = self._languages.get(lang, {})
        normalized = cleaned
        # Apply longest terms first to prevent partial overlap collisions.
        for term in sorted(entries, key=len, reverse=True):
            replacement = entries[term]
            if term == replacement:
                continue
            if ASCII_WORD_RE.fullmatch(term):
                pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])")
            else:
                pattern = re.compile(re.escape(term))
            normalized = pattern.sub(replacement, normalized)
        return cleaned, normalized
