"""Broadcast-style FFmpeg audio mastering (-16 LUFS, silence trim) and atomic export."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import wave
from pathlib import Path

from aichan_tts.errors import AiChanError
from aichan_tts.reference_validator import file_sha256
from aichan_tts.schemas import SUPPORTED_FORMATS, MasteringConfig, OutputFileRecord

MIN_TRIMMED_DURATION_SEC = 0.15
VOCAL_WARMTH_EQ = (
    "highpass=f=75,"
    "equalizer=f=220:width_type=q:width=1.2:g=1.5,"
    "equalizer=f=5500:width_type=q:width=2.0:g=-1.5"
)


def ffprobe_summary(path: Path) -> tuple[float, int, int]:
    """Return (duration_sec, sample_rate, channels) for an audio file."""
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=sample_rate,channels:format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise AiChanError("E_MASTERING_FAILED", "ffprobe is not installed or not in PATH") from exc
    if proc.returncode != 0:
        raise AiChanError(
            "E_MASTERING_FAILED",
            f"ffprobe failed on {path.name}: {proc.stderr.strip()[:200]}",
        )
    try:
        data = json.loads(proc.stdout)
        stream = data["streams"][0]
        duration = float(data["format"]["duration"])
        return round(duration, 3), int(stream["sample_rate"]), int(stream["channels"])
    except (KeyError, IndexError, ValueError, TypeError, json.JSONDecodeError) as exc:
        raise AiChanError("E_MASTERING_FAILED", f"invalid ffprobe output: {exc}") from exc


OPUS_VALID_RATES = {8000, 12000, 16000, 24000, 48000}


def _run_ffmpeg_export(
    input_path: Path,
    dest_path: Path,
    fmt: str,
    filter_chain: str,
    config: MasteringConfig,
) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.parent / f".{dest_path.name}.tmp.{os.getpid()}.{fmt}"
    target_sr = config.sample_rate
    codec_args: list[str]
    if fmt == "wav":
        codec_args = ["-c:a", "pcm_s16le"]
    elif fmt == "mp3":
        codec_args = ["-c:a", "libmp3lame", "-b:a", "192k"]
    elif fmt == "ogg":
        codec_args = ["-c:a", "libopus", "-b:a", "96k"]
        if target_sr not in OPUS_VALID_RATES:
            target_sr = 48000
    else:
        raise AiChanError("E_SCHEMA_INVALID", f"unsupported output format '{fmt}'")

    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(input_path),
        "-af",
        filter_chain,
        "-ar",
        str(target_sr),
        "-ac",
        str(config.channels),
        *codec_args,
        str(tmp_path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not tmp_path.is_file() or tmp_path.stat().st_size == 0:
            raise AiChanError(
                "E_MASTERING_FAILED",
                f"ffmpeg failed exporting {fmt}: {proc.stderr.strip()[:240]}",
            )
        os.replace(tmp_path, dest_path)
    except FileNotFoundError as exc:
        raise AiChanError("E_MASTERING_FAILED", "ffmpeg is not installed or not in PATH") from exc
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def master_audio(
    raw_input_path: Path,
    dest_stem_path: Path,
    out_root: Path,
    config: MasteringConfig,
) -> dict[str, OutputFileRecord]:
    """Master raw TTS audio to -16 LUFS / -1.5 dBTP and export all requested formats atomically."""
    if not raw_input_path.is_file() or raw_input_path.stat().st_size == 0:
        raise AiChanError("E_MASTERING_FAILED", f"missing or empty raw audio: {raw_input_path.name}")

    for fmt in config.formats:
        if fmt not in SUPPORTED_FORMATS:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"unsupported output format '{fmt}' (expected one of {SUPPORTED_FORMATS})",
            )

    loudnorm = f"loudnorm=I={config.target_lufs}:TP={config.true_peak_db}:LRA={config.lra}"
    eq_prefix = f"{VOCAL_WARMTH_EQ}," if config.vocal_warmth else ""
    trim_filter = (
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04:"
        "stop_periods=-1:stop_threshold=-45dB:stop_silence=0.12"
    )
    active_filter = f"{eq_prefix}{trim_filter},{loudnorm}" if config.trim_silence else f"{eq_prefix}{loudnorm}"

    # First produce a temporary mastered WAV to verify trim did not swallow ultra-short words.
    mastered_wav = dest_stem_path.parent / f".{dest_stem_path.name}.master.{os.getpid()}.wav"
    try:
        _run_ffmpeg_export(raw_input_path, mastered_wav, "wav", active_filter, config)
        duration, _, _ = ffprobe_summary(mastered_wav)
        if config.trim_silence and duration < MIN_TRIMMED_DURATION_SEC:
            _run_ffmpeg_export(raw_input_path, mastered_wav, "wav", f"{eq_prefix}{loudnorm}", config)

        records: dict[str, OutputFileRecord] = {}
        for fmt in config.formats:
            dest_file = dest_stem_path.with_suffix(f".{fmt}")
            if fmt == "wav":
                # Re-wrap atomically from mastered_wav via copy/replace.
                tmp_wav = dest_file.parent / f".{dest_file.name}.tmp.{os.getpid()}.wav"
                try:
                    tmp_wav.write_bytes(mastered_wav.read_bytes())
                    os.replace(tmp_wav, dest_file)
                finally:
                    tmp_wav.unlink(missing_ok=True)
            else:
                _run_ffmpeg_export(mastered_wav, dest_file, fmt, "anull", config)

            dur, sr, ch = ffprobe_summary(dest_file)
            rel_path = dest_file.resolve().relative_to(out_root.resolve()).as_posix()
            records[fmt] = OutputFileRecord(
                path=rel_path,
                sha256=file_sha256(dest_file),
                bytes=dest_file.stat().st_size,
                duration_sec=dur,
                sample_rate=sr,
                channels=ch,
            )
        return records
    finally:
        mastered_wav.unlink(missing_ok=True)


def _percent_volume_to_db(volume: str | None) -> float:
    """Convert Edge-style relative volume strings (e.g. '-6%') into subtle mastering dB offsets."""
    if not volume:
        return 0.0
    stripped = volume.strip()
    if not stripped.endswith("%"):
        return 0.0
    try:
        pct = float(stripped[:-1])
    except ValueError:
        return 0.0
    # Map -10%..+10% gently to roughly -3.5 dB..+2.0 dB for natural narrative dynamics.
    return max(-6.0, min(3.0, pct * 0.35))


def stitch_narration(
    segments: list[tuple[Path, int] | tuple[Path, int, float]],
    dest_stem_path: Path,
    out_root: Path,
    config: MasteringConfig,
) -> dict[str, OutputFileRecord]:
    """Concatenate ordered audio segments with anti-click fades, relative gain, and pause_after_ms gaps."""
    if not segments:
        raise AiChanError("E_MASTERING_FAILED", "no segments supplied for narration stitching")

    for fmt in config.formats:
        if fmt not in SUPPORTED_FORMATS:
            raise AiChanError(
                "E_SCHEMA_INVALID",
                f"unsupported output format '{fmt}' (expected one of {SUPPORTED_FORMATS})",
            )

    with tempfile.TemporaryDirectory(prefix="aichan_stitch_") as tmp_dir:
        tmp_root = Path(tmp_dir)
        joined_pcm = bytearray()

        for idx, seg_spec in enumerate(segments):
            if len(seg_spec) == 3:
                seg_path, pause_ms, gain_db = seg_spec
            else:
                seg_path, pause_ms = seg_spec
                gain_db = 0.0
            if not seg_path.is_file():
                raise AiChanError("E_MASTERING_FAILED", f"missing segment for stitch: {seg_path.name}")
            seg_dur, _, _ = ffprobe_summary(seg_path)
            fade_out_start = max(0.0, seg_dur - 0.015)
            filters = [
                "afade=t=in:st=0:d=0.012",
                f"afade=t=out:st={fade_out_start:.3f}:d=0.015",
            ]
            if abs(gain_db) >= 0.1:
                filters.append(f"volume={gain_db:.2f}dB")
            norm_seg = tmp_root / f"seg_{idx:04d}.wav"
            _run_ffmpeg_export(seg_path, norm_seg, "wav", ",".join(filters), config)
            with wave.open(str(norm_seg), "rb") as w_in:
                joined_pcm.extend(w_in.readframes(w_in.getnframes()))
            if pause_ms > 0:
                silence_frames = int(round((pause_ms / 1000.0) * config.sample_rate))
                joined_pcm.extend(b"\x00\x00" * (silence_frames * config.channels))

        stitched_raw = tmp_root / "stitched_raw.wav"
        with wave.open(str(stitched_raw), "wb") as w_out:
            w_out.setnchannels(config.channels)
            w_out.setsampwidth(2)
            w_out.setframerate(config.sample_rate)
            w_out.writeframes(bytes(joined_pcm))

        # Use wider LRA (14 LU) on the full track so intentional whisper-to-thesis dynamics survive mastering.
        track_config = MasteringConfig(
            target_lufs=config.target_lufs,
            true_peak_db=config.true_peak_db,
            lra=max(config.lra, 14.0),
            sample_rate=config.sample_rate,
            channels=config.channels,
            trim_silence=False,
            vocal_warmth=False,  # Segments already carry vocal warmth EQ if enabled
            formats=config.formats,
        )
        return master_audio(stitched_raw, dest_stem_path, out_root, track_config)

