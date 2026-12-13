"""Identify moved audio inside the configured root without relying on filenames."""

import hashlib
import shutil
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Any

import mutagen


def fingerprint(path: Path) -> str:
    """Use a full content digest so equal sizes alone never identify a recording."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def recording_code(path: Path) -> str:
    """Read common FLAC, MP4 and ID3 recording identifiers."""
    try:
        audio: Any = mutagen.File(path)
        if audio:
            for key in ("isrc", "TSRC", "----:com.apple.iTunes:ISRC"):
                value = audio.get(key)
                if value:
                    first = value[0] if isinstance(value, list) else value
                    return (first.decode() if isinstance(first, bytes) else str(first)).strip().upper()
    except (OSError, ValueError, TypeError, mutagen.MutagenError):
        return ""
    return ""


def audio_paths(base: Path) -> Iterator[Path]:
    """Yield only regular audio files under the chosen directory."""
    for path in base.rglob("*"):
        if path.suffix.lower() not in {".flac", ".m4a", ".mp3", ".ogg", ".alac", ".mp4"}:
            continue
        try:
            if not path.is_symlink() and path.is_file() and path.resolve().is_relative_to(base):
                yield path
        except (OSError, RuntimeError):
            continue


def scan_library(base: Path, database: Path, codes: set[str]) -> dict[str, list[Path]]:
    """Relink missing receipts by digest and index requested ISRCs on demand."""
    found: dict[str, list[Path]] = {}
    pending: dict[int, dict[str, list[int]]] = {}
    updates: list[tuple[str, int]] = []
    with closing(sqlite3.connect(database)) as db:
        for receipt, name, size, digest in db.execute("SELECT id,path,size,digest FROM files WHERE digest != ''"):
            if not Path(name).is_file():
                pending.setdefault(size, {}).setdefault(digest, []).append(receipt)
    for path in audio_paths(base):
        try:
            matches = pending.get(path.stat().st_size)
            if matches:
                receipts = matches.pop(fingerprint(path), [])
                updates.extend((str(path), receipt) for receipt in receipts)
            if codes:
                code = recording_code(path)
                if code and code in codes:
                    found.setdefault(code, []).append(path)
        except (OSError, RuntimeError):
            continue
    if updates:
        with closing(sqlite3.connect(database)) as db, db:
            db.executemany("UPDATE OR IGNORE files SET path=? WHERE id=?", updates)
    return found


def estimate_space(base: Path, rows: list[dict[str, Any]], quality: str, alac: bool) -> dict[str, int]:
    """Estimate audio bytes from duration and a conservative average encoded rate."""
    rate = {"LOW": 96, "HIGH": 320, "LOSSLESS": 1000, "HI_RES_LOSSLESS": 3500}.get(quality, 1000)
    if alac:
        rate = max(rate, 1000)
    seconds = sum(int(row.get("duration") or 0) for row in rows if row.get("kind") == "track")
    while not base.exists() and base != base.parent:
        base = base.parent
    try:
        free = shutil.disk_usage(base).free
    except OSError:
        free = -1
    return {"estimated": seconds * rate * 125, "free": free}
