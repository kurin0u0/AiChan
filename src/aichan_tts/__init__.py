"""AiChan compliance-first character TTS voiceover pipeline."""

from aichan_tts.errors import AiChanError
from aichan_tts.pipeline import build_voice_pack, synthesize_single_line
from aichan_tts.registry import CharacterRegistry

__all__ = [
    "AiChanError",
    "CharacterRegistry",
    "build_voice_pack",
    "synthesize_single_line",
]
__version__ = "0.1.0"
