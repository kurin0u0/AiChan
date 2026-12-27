"""Structured error codes and exit codes aligned with docs/03-specs/api/tts-pipeline-api-neon.md."""

from __future__ import annotations

ERROR_EXIT_CODES: dict[str, int] = {
    "E_CHARACTER_NOT_FOUND": 2,
    "E_CHARACTER_DEFERRED": 3,
    "E_SCHEMA_INVALID": 4,
    "E_TEXT_INVALID": 5,
    "E_COMPLIANCE_TRACKED_REF": 6,
    "E_REF_AUDIO_INVALID": 7,
    "E_REMOTE_ENDPOINT_BLOCKED": 8,
    "E_PROVIDER_ERROR": 9,
    "E_MASTERING_FAILED": 10,
}


class AiChanError(Exception):
    """Domain error with stable machine-readable code and CLI exit status."""

    def __init__(self, code: str, message: str, exit_code: int | None = None) -> None:
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.message = message
        self.exit_code = exit_code if exit_code is not None else ERROR_EXIT_CODES.get(code, 1)
