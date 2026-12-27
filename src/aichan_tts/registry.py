"""Character registry, attribution compliance validation, and voice pack loader."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from aichan_tts.errors import AiChanError
from aichan_tts.schemas import (
    CHAR_ID_RE,
    HEX_COLOR_RE,
    LINE_ID_RE,
    SUPPORTED_LANGS,
    CharacterProfile,
    EmotionPreset,
    VisualReference,
    VoiceLine,
    VoicePack,
)


def repo_root() -> Path:
    """Resolve repository root containing characters/ and scripts/."""
    env_root = os.environ.get("AICHAN_REPO_ROOT")
    if env_root:
        return Path(env_root).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "characters").is_dir() and (parent / "scripts").is_dir():
            return parent
    return Path.cwd().resolve()


def _require_str(mapping: dict[str, Any], key: str, ctx: str) -> str:
    val = mapping.get(key)
    if not isinstance(val, str) or not val.strip():
        raise AiChanError("E_SCHEMA_INVALID", f"{ctx}: missing or invalid string field '{key}'")
    return val.strip()


def _parse_character(path: Path) -> CharacterProfile:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: failed to parse YAML: {exc}") from exc
    if not isinstance(raw, dict):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: top-level YAML must be a mapping")

    char_id = _require_str(raw, "id", path.name)
    if not CHAR_ID_RE.fullmatch(char_id):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: invalid character id '{char_id}'")
    display_name = _require_str(raw, "display_name", path.name)
    model_family = _require_str(raw, "model_family", path.name)
    status = _require_str(raw, "status", path.name)
    if status not in ("active", "deferred"):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: status must be 'active' or 'deferred'")
    enabled = raw.get("enabled")
    if not isinstance(enabled, bool):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: 'enabled' must be boolean")
    if status == "deferred" and enabled:
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: deferred character must have enabled=false")
    feature_flag = raw.get("feature_flag")
    if feature_flag is not None and (not isinstance(feature_flag, str) or not feature_flag.strip()):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: invalid feature_flag")

    vr_raw = raw.get("visual_reference")
    if not isinstance(vr_raw, dict):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: missing visual_reference mapping")
    excluded_raw = vr_raw.get("excluded_sources", [])
    if not isinstance(excluded_raw, list) or not all(isinstance(x, str) for x in excluded_raw):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: excluded_sources must be list of strings")

    accent_color = vr_raw.get("accent_color")
    if accent_color is not None:
        if not isinstance(accent_color, str) or not HEX_COLOR_RE.fullmatch(accent_color.strip()):
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{path.name}: accent_color must be a 6-digit hex color like '#C4622D'",
            )
        accent_color = accent_color.strip()

    anchors_raw = vr_raw.get("canonical_anchors", [])
    if not isinstance(anchors_raw, list) or not all(
        isinstance(x, str) and x.strip() for x in anchors_raw
    ):
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"{path.name}: canonical_anchors must be a list of non-empty strings",
        )

    alt_sources_raw = vr_raw.get("alternative_sources", [])
    if not isinstance(alt_sources_raw, list) or not all(
        isinstance(x, str) and x.strip() for x in alt_sources_raw
    ):
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"{path.name}: alternative_sources must be a list of non-empty strings",
        )

    expr_map_raw = vr_raw.get("expression_map", {})
    if not isinstance(expr_map_raw, dict) or not all(
        isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip()
        for k, v in expr_map_raw.items()
    ):
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"{path.name}: expression_map must be a mapping of non-empty emotion -> expression strings",
        )

    visual_ref = VisualReference(
        repo=_require_str(vr_raw, "repo", f"{path.name}.visual_reference"),
        entry=_require_str(vr_raw, "entry", f"{path.name}.visual_reference"),
        original_author=_require_str(vr_raw, "original_author", f"{path.name}.visual_reference"),
        attribution_text=_require_str(vr_raw, "attribution_text", f"{path.name}.visual_reference"),
        license=_require_str(vr_raw, "license", f"{path.name}.visual_reference"),
        excluded_sources=tuple(excluded_raw),
        accent_color=accent_color,
        canonical_anchors=tuple(x.strip() for x in anchors_raw),
        expression_map={k.strip(): v.strip() for k, v in expr_map_raw.items()},
        alternative_sources=tuple(x.strip() for x in alt_sources_raw),
    )

    vp_raw = raw.get("voice_profile")
    if not isinstance(vp_raw, dict):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: missing voice_profile mapping")
    archetype = _require_str(vp_raw, "archetype", f"{path.name}.voice_profile")
    source_ref_lang = _require_str(vp_raw, "source_ref_lang", f"{path.name}.voice_profile")
    if source_ref_lang not in SUPPORTED_LANGS:
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"{path.name}: source_ref_lang '{source_ref_lang}' must be one of {SUPPORTED_LANGS}",
        )
    langs_raw = vp_raw.get("supported_langs")
    if not isinstance(langs_raw, list) or not langs_raw or not all(
        lang in SUPPORTED_LANGS for lang in langs_raw
    ):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: invalid supported_langs")

    default_emotion = _require_str(vp_raw, "default_emotion", f"{path.name}.voice_profile")
    base_speed = vp_raw.get("base_speed", 1.0)
    if not isinstance(base_speed, (int, float)) or not (0.5 <= float(base_speed) <= 2.0):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: base_speed must be in [0.5, 2.0]")
    persona_summary = _require_str(vp_raw, "persona_summary", f"{path.name}.voice_profile")
    voice_design_persona = str(vp_raw.get("voice_design_persona") or persona_summary).strip()

    emotions_raw = vp_raw.get("emotions")
    if not isinstance(emotions_raw, dict) or default_emotion not in emotions_raw:
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"{path.name}: emotions must include default_emotion '{default_emotion}'",
        )
    emotions: dict[str, EmotionPreset] = {}
    for emo_name, emo_cfg in emotions_raw.items():
        if not isinstance(emo_cfg, dict):
            raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: emotion '{emo_name}' must be mapping")
        spd = emo_cfg.get("speed", base_speed)
        if not isinstance(spd, (int, float)) or not (0.5 <= float(spd) <= 2.0):
            raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: emotion '{emo_name}' invalid speed")
        instruct = _require_str(emo_cfg, "instruct", f"{path.name}.emotions.{emo_name}")
        ref_clip = emo_cfg.get("ref_clip")
        if ref_clip is not None and not isinstance(ref_clip, str):
            raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: emotion '{emo_name}' invalid ref_clip")
        edge_rate = emo_cfg.get("edge_rate")
        edge_pitch = emo_cfg.get("edge_pitch")
        edge_volume = emo_cfg.get("edge_volume")
        for opt_key, opt_val in (
            ("edge_rate", edge_rate),
            ("edge_pitch", edge_pitch),
            ("edge_volume", edge_volume),
        ):
            if opt_val is not None and not isinstance(opt_val, str):
                raise AiChanError(
                    "E_SCHEMA_INVALID",
                    f"{path.name}: emotion '{emo_name}' invalid {opt_key}",
                )
        emotions[emo_name] = EmotionPreset(
            name=emo_name,
            speed=float(spd),
            instruct=instruct,
            ref_clip=ref_clip,
            edge_rate=edge_rate,
            edge_pitch=edge_pitch,
            edge_volume=edge_volume,
        )

    fallback_voices = vp_raw.get("fallback_voices", {})
    if not isinstance(fallback_voices, dict):
        raise AiChanError("E_SCHEMA_INVALID", f"{path.name}: fallback_voices must be mapping")

    unknown_expr_keys = sorted(set(visual_ref.expression_map) - set(emotions))
    if unknown_expr_keys:
        raise AiChanError(
            "E_SCHEMA_INVALID",
            f"{path.name}: visual_reference.expression_map references unknown emotions: "
            f"{', '.join(unknown_expr_keys)}",
        )

    profile = CharacterProfile(
        id=char_id,
        display_name=display_name,
        model_family=model_family,
        status=status,
        enabled=enabled,
        feature_flag=feature_flag,
        visual_reference=visual_ref,
        archetype=archetype,
        source_ref_lang=source_ref_lang,
        supported_langs=tuple(langs_raw),
        default_emotion=default_emotion,
        base_speed=float(base_speed),
        persona_summary=persona_summary,
        emotions=emotions,
        fallback_voices=fallback_voices,
        voice_design_persona=voice_design_persona,
    )
    _enforce_attribution_compliance(profile, path.name)
    return profile


def _enforce_attribution_compliance(profile: CharacterProfile, filename: str) -> None:
    """Enforce mandatory persona source & copyright attribution boundaries."""
    vr = profile.visual_reference
    if profile.id in {"claude", "gemini"}:
        if "lmy414/ai-chan-sheets" not in vr.repo:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{filename}: '{profile.id}' must reference lmy414/ai-chan-sheets",
            )
        if "ZipZipPipe" not in vr.original_author or "ZipZipPipe" not in vr.attribution_text:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{filename}: '{profile.id}' must attribute ZipZipPipe",
            )
        if profile.source_ref_lang != "ja":
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{filename}: '{profile.id}' must set source_ref_lang='ja' for JP VA reference",
            )
    elif profile.id == "chatgpt":
        if "chen-006/meow-ai-arena" not in vr.repo:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{filename}: 'chatgpt' must reference chen-006/meow-ai-arena",
            )
        if "ai-chan-sheets" in vr.repo.lower():
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{filename}: 'chatgpt' must NOT use lmy414/ai-chan-sheets",
            )
        if "小叶子XIYZ" not in vr.attribution_text or "喵了个猫了个咪了个猫" not in vr.attribution_text:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{filename}: 'chatgpt' missing required meow-ai-arena attribution (小叶子XIYZ / 喵了个猫了个咪了个猫)",
            )
        if not any("ai-chan-sheets" in src for src in vr.excluded_sources):
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{filename}: 'chatgpt' must explicitly list ai-chan-sheets in excluded_sources",
            )


class CharacterRegistry:
    """In-memory validated character registry with feature-flag gating."""

    def __init__(self, profiles: dict[str, CharacterProfile]) -> None:
        self._profiles = dict(profiles)

    @classmethod
    def load(cls, characters_dir: Path | None = None) -> CharacterRegistry:
        directory = characters_dir or (repo_root() / "characters")
        if not directory.is_dir():
            raise AiChanError("E_SCHEMA_INVALID", f"characters directory not found: {directory}")
        profiles: dict[str, CharacterProfile] = {}
        for path in sorted(directory.glob("*.yaml")):
            if path.name == "pronunciation_lexicon.yaml":
                continue
            profile = _parse_character(path)
            if profile.id in profiles:
                raise AiChanError("E_SCHEMA_INVALID", f"duplicate character id '{profile.id}'")
            profiles[profile.id] = profile
        if not profiles:
            raise AiChanError("E_SCHEMA_INVALID", f"no character definitions found in {directory}")
        return cls(profiles)

    def all(self) -> list[CharacterProfile]:
        return [self._profiles[k] for k in sorted(self._profiles)]

    def get(self, character_id: str) -> CharacterProfile:
        key = character_id.strip().lower()
        if key not in self._profiles:
            raise AiChanError("E_CHARACTER_NOT_FOUND", f"unknown character '{character_id}'")
        return self._profiles[key]

    def require_synthesizable(
        self,
        character_id: str,
        *,
        enable_chatgpt_voice: bool | None = None,
    ) -> CharacterProfile:
        profile = self.get(character_id)
        if profile.enabled and profile.status == "active":
            return profile
        flag_enabled = False
        if profile.feature_flag == "enable_chatgpt_voice":
            if enable_chatgpt_voice is not None:
                flag_enabled = enable_chatgpt_voice
            else:
                flag_enabled = os.environ.get("AICHAN_ENABLE_CHATGPT_VOICE", "").lower() in {
                    "1",
                    "true",
                    "yes",
                }
        if not flag_enabled:
            raise AiChanError(
                "E_CHARACTER_DEFERRED",
                f"character '{profile.id}' is deferred and disabled by default "
                f"(feature_flag={profile.feature_flag or 'none'})",
            )
        return profile


def load_voice_pack(path: Path, registry: CharacterRegistry | None = None) -> VoicePack:
    """Load and validate a voice script YAML pack."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise AiChanError("E_SCHEMA_INVALID", f"{path}: failed to parse YAML: {exc}") from exc
    if not isinstance(raw, dict):
        raise AiChanError("E_SCHEMA_INVALID", f"{path}: top-level YAML must be a mapping")

    schema_version = _require_str(raw, "schema_version", str(path))
    pack_id = _require_str(raw, "pack_id", str(path))
    if not LINE_ID_RE.fullmatch(pack_id):
        raise AiChanError("E_SCHEMA_INVALID", f"{path}: invalid pack_id '{pack_id}'")
    title = _require_str(raw, "title", str(path))
    description = _require_str(raw, "description", str(path))
    lines_raw = raw.get("lines")
    if not isinstance(lines_raw, list) or not lines_raw:
        raise AiChanError("E_SCHEMA_INVALID", f"{path}: 'lines' must be a non-empty list")

    seen_ids: set[str] = set()
    lines: list[VoiceLine] = []
    for idx, item in enumerate(lines_raw, 1):
        ctx = f"{path}:lines[{idx}]"
        if not isinstance(item, dict):
            raise AiChanError("E_SCHEMA_INVALID", f"{ctx}: entry must be a mapping")
        line_id = _require_str(item, "id", ctx)
        if not LINE_ID_RE.fullmatch(line_id):
            raise AiChanError("E_SCHEMA_INVALID", f"{ctx}: invalid line id '{line_id}'")
        if line_id in seen_ids:
            raise AiChanError("E_SCHEMA_INVALID", f"{ctx}: duplicate line id '{line_id}'")
        seen_ids.add(line_id)

        event = _require_str(item, "event", ctx)
        character = _require_str(item, "character", ctx).lower()
        lang = _require_str(item, "lang", ctx).lower()
        if lang not in SUPPORTED_LANGS:
            raise AiChanError("E_SCHEMA_INVALID", f"{ctx}: unsupported lang '{lang}'")
        emotion = _require_str(item, "emotion", ctx)
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            raise AiChanError("E_SCHEMA_INVALID", f"{ctx}: missing or empty text")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
            raise AiChanError("E_TEXT_INVALID", f"{ctx}: control character found in line text")
        if len(text.strip()) > 500:
            raise AiChanError("E_TEXT_INVALID", f"{ctx}: line text exceeds 500 characters")

        if registry is not None:
            profile = registry.get(character)
            if lang not in profile.supported_langs:
                raise AiChanError(
                    "E_SCHEMA_INVALID",
                    f"{ctx}: lang '{lang}' not supported by character '{character}'",
                )
            if emotion not in profile.emotions:
                raise AiChanError(
                    "E_SCHEMA_INVALID",
                    f"{ctx}: unknown emotion '{emotion}' for character '{character}'",
                )

        pause_raw = item.get("pause_after_ms", 350)
        if not isinstance(pause_raw, int) or isinstance(pause_raw, bool) or not (0 <= pause_raw <= 5000):
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"{ctx}: pause_after_ms must be integer in [0, 5000]",
            )
        rate_override = item.get("rate_override")
        pitch_override = item.get("pitch_override")
        volume_override = item.get("volume_override")
        instruct_override = item.get("instruct_override")
        for opt_key, opt_val in (
            ("rate_override", rate_override),
            ("pitch_override", pitch_override),
            ("volume_override", volume_override),
            ("instruct_override", instruct_override),
        ):
            if opt_val is not None and not isinstance(opt_val, str):
                raise AiChanError("E_SCHEMA_INVALID", f"{ctx}: invalid {opt_key}")

        lines.append(
            VoiceLine(
                id=line_id,
                event=event,
                character=character,
                lang=lang,
                emotion=emotion,
                text=text.strip(),
                pause_after_ms=pause_raw,
                rate_override=rate_override,
                pitch_override=pitch_override,
                volume_override=volume_override,
                instruct_override=instruct_override,
            )
        )

    return VoicePack(
        schema_version=schema_version,
        pack_id=pack_id,
        title=title,
        description=description,
        lines=tuple(lines),
        source_path=path.resolve(),
    )
