"""Read-only filename previews and audio checks for desktop track lists."""

import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from typing import Any

import mutagen
from tidalapi.media import Track

from tdm_dl.desktop.downloads import DownloadJournal
from tdm_dl.desktop.library import fingerprint, scan_library
from tdm_dl.helper import atmos
from tdm_dl.helper.ffmpeg import resolve_ffmpeg
from tdm_dl.helper.path import format_path_media, get_format_template, path_file_sanitize


def check_decode(decoder: str, path: Path, status: str) -> str:
    """Discard decoded samples and retain only the result code."""
    try:
        check = subprocess.run(  # noqa: S603 - local audio under download root, configured FFmpeg
            [
                decoder,
                "-nostdin",
                "-v",
                "error",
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
            stderr=subprocess.DEVNULL,
            timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if check.returncode:
            status = "Unreadable audio"
    except (OSError, subprocess.TimeoutExpired):
        status = "Cannot check file"
    return status


def audio_report(path: Path, requested: str, duration: int = 0, decoder: str = "") -> dict[str, str]:
    """Read container properties, without guessing the provenance of the audio."""
    try:
        audio: Any = mutagen.File(path, easy=True)
        if audio is None or not audio.info:
            return {"status": "Unreadable audio"}
        info = audio.info
        codec = str(getattr(info, "codec", "") or type(audio).__name__).upper()
        bits = int(getattr(info, "bits_per_sample", 0) or 0)
        rate = int(getattr(info, "sample_rate", 0) or 0)
        bitrate = int(getattr(info, "bitrate", 0) or 0)
        lossless = codec in {"FLAC", "ALAC"}
        properties = [codec]
        if bits and lossless:
            properties.append(f"{bits}-bit")
        if rate:
            properties.append(f"{rate / 1000:g} kHz")
        if bitrate and not lossless:
            properties.append(f"{round(bitrate / 1000)} kbps")
        status = "File found"
        if "LOSSLESS" in requested and (codec.startswith(("MP4A", "AAC")) or "MP3" in codec):
            status = "Lossy audio"
        elif requested == "HI_RES_LOSSLESS" and lossless and bits and bits <= 16 and rate <= 48000:
            status = "Below Hi-Res"
        actual_duration = float(getattr(info, "length", 0) or 0)
        if duration and abs(actual_duration - duration) > max(3, duration * 0.02):
            status = "Duration mismatch"
        if decoder:
            status = check_decode(decoder, path, status)
        tags = " · ".join(str(value)[:256] for key in ("title", "artist", "album") for value in audio.get(key, []))
        return {"status": status, "audio": " · ".join(properties), "tags": tags, "actual": path.name}
    except (mutagen.MutagenError, OSError, ValueError, TypeError, AttributeError):
        return {"status": "Unreadable audio"}


def locate_audio(
    base: Path,
    expected: Path,
    recorded: list[Path],
    requested: str,
    duration: int = 0,
    decoder: str = "",
    receipts: dict[Path, tuple[int, str]] | None = None,
) -> dict[str, str]:
    """Look only under the configured download directory, including previous formats."""
    for candidate in [expected, *recorded]:
        try:
            path = candidate.resolve(strict=True)
            if path.is_relative_to(base) and path.is_file():
                report = audio_report(path, requested, duration, decoder)
                saved = (receipts or {}).get(candidate)
                if saved and (saved[0] != path.stat().st_size or (saved[1] and fingerprint(path) != saved[1])):
                    report["status"] = "File changed"
                return report
        except FileNotFoundError:
            continue
        except (RuntimeError, OSError):
            return {"status": "Cannot check file"}
    return {"status": "Missing"}


def inspect_tracks(
    dl: Any, journal: DownloadJournal, media: Any, children: list[Any], rows: list[dict[str, Any]], deep: bool = False
) -> None:
    """Use the downloader's collection and track format rules on the worker thread."""
    cfg = dl.settings.data
    base = Path(dl.path_base).expanduser().resolve()
    template = str(get_format_template(media, dl.settings))
    options: dict[str, Any] = {
        "delimiter_artist": cfg.filename_delimiter_artist,
        "delimiter_album_artist": cfg.filename_delimiter_album_artist,
        "use_primary_album_artist": cfg.use_primary_album_artist,
    }
    single = isinstance(media, Track)
    if not single:
        template = format_path_media(template, media, **options)
    codes = {str(getattr(track, "isrc", "") or "").upper() for track in children}
    moved = scan_library(base, journal.path, codes - {""})
    journal.scanned = {}
    decoder = resolve_ffmpeg(cfg.path_binary_ffmpeg) if deep else ""
    with closing(sqlite3.connect(journal.path)) as db:
        for index, (track, row) in enumerate(zip(children, rows, strict=True), 1):
            if row["kind"] != "track":
                continue
            report: dict[str, str] = {"status": "Cannot check file"}
            row["inspection"] = report
            report["isrc"] = str(getattr(track, "isrc", "") or "")
            report["number"] = str(getattr(track, "track_num", "") or index)
            try:
                stem = format_path_media(
                    template,
                    track,
                    cfg.album_track_num_pad_min,
                    0 if single else index,
                    0 if single else len(children),
                    **options,
                )
                ext = (
                    ".m4a"
                    if dl._use_alac(track)
                    else dl.extension_guess(cfg.quality_audio, track.media_metadata_tags or [], False)
                )
                immersive = cfg.download_dolby_atmos and atmos.available(track)
                if immersive:
                    stem += atmos.SUFFIX
                    ext = ".m4a"
                expected = path_file_sanitize(base / (stem + ext), adapt=True)
                if not expected.resolve().is_relative_to(base):
                    continue
                report["filename"] = str(expected.relative_to(base))
                receipts = {
                    Path(name): (size, digest)
                    for name, size, digest in db.execute(
                        "SELECT path,size,digest FROM files WHERE media=? ORDER BY saved DESC", (f"Track:{track.id}",)
                    )
                }
                candidates = [*receipts, *moved.get(report["isrc"].upper(), [])]
                candidates = [path for path in candidates if (atmos.SUFFIX in path.stem) == immersive]
                report.update(
                    locate_audio(
                        base, expected, candidates, str(cfg.quality_audio), row.get("duration", 0), decoder, receipts
                    )
                )
                if deep and not decoder and report["status"] != "Missing":
                    report["status"] = "Decoder unavailable"
                code = report["isrc"].upper()
                if report["status"] == "File found" and len(moved.get(code, [])) == 1:
                    candidate = moved[code][0]
                    if candidate.name == report.get("actual"):
                        journal.scanned[code] = [candidate]
            except (ValueError, TypeError, OSError, AttributeError, RuntimeError):
                continue
