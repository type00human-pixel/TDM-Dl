"""Separate catalog hints from stream and file verification."""

import re
import subprocess
from pathlib import Path
from typing import Any

import mutagen

from tdm_dl.helper.ffmpeg import resolve_ffmpeg

SUFFIX = " [Dolby Atmos]"
UNAVAILABLE = "Atmos stream unavailable"
UNVERIFIED = "Cannot verify Dolby Atmos"


def available(media: Any) -> bool:
    """Use the same catalog flags for badges, previews and downloads."""
    return any("DOLBY_ATMOS" in (getattr(media, key, None) or []) for key in ("audio_modes", "media_metadata_tags"))


def compatible(stream: Any, manifest: Any) -> bool:
    """Reject explicit stereo and non-E-AC-3 manifests before transferring audio."""
    codec = str(manifest.codecs).upper().replace("-", "")
    mode = getattr(stream, "audio_mode", None)
    return codec in {"EC3", "EAC3", "EAC3JOC"} and mode in (None, "", "DOLBY_ATMOS")


def verified(path: Path, configured: str) -> bool:
    """Require the Atmos profile on the first audio stream and successful decoding."""
    decoder = resolve_ffmpeg(configured)
    if not decoder:
        return False
    try:
        result = subprocess.run(  # noqa: S603 - local audio only
            [
                decoder,
                "-nostdin",
                "-hide_banner",
                "-nostats",
                "-xerror",
                "-protocol_whitelist",
                "file",
                "-i",
                str(path),
                "-map",
                "0:a:0",
                "-f",
                "null",
                "-",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    first = re.search(rb"^\s*Stream #0:[^\r\n]*?Audio: ([^,\r\n]+)", result.stderr, re.MULTILINE)
    return result.returncode == 0 and bool(first and re.match(rb"eac3 \([^)]*Atmos\)", first[1], re.I))


def audio_label(path: Path) -> str:
    """Read the actual saved codec and sample rate for history."""
    try:
        audio: Any = mutagen.File(path, easy=True)
        if audio is None:
            return ""
        info = audio.info
        codec = str(getattr(info, "codec", "") or type(audio).__name__).upper()
        if codec.startswith("MP4A.40"):
            codec = "AAC"
        bits = getattr(info, "bits_per_sample", 0)
        depth = f" {bits}-bit" if bits and codec in ("FLAC", "ALAC") else ""
        return f"{codec}{depth} {info.sample_rate / 1000:g} kHz"
    except (OSError, ValueError, AttributeError, TypeError, mutagen.MutagenError):
        return ""
