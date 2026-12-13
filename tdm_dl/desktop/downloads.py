"""Account-specific queue checkpoints, download receipts and transfer statistics."""

import hashlib
import json
import shutil
import sqlite3
import threading
import time
from collections import deque
from contextlib import closing
from pathlib import Path
from typing import Any

from tdm_dl.desktop.library import fingerprint, scan_library
from tdm_dl.desktop.recovery import ConnectionGate
from tdm_dl.helper import atmos


class DownloadJournal:
    """Keep durable references to media and completed files without storing credentials."""

    def __init__(self, directory: Path, user_id: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        account = hashlib.sha256(user_id.encode()).hexdigest()[:24]
        self.path = directory / f"downloads-{account}.sqlite3"
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS searches (id INTEGER PRIMARY KEY, term TEXT UNIQUE);
                CREATE TABLE IF NOT EXISTS checkpoint (id INTEGER PRIMARY KEY, payload TEXT);
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY, media TEXT, title TEXT, quality TEXT, path TEXT,
                    size INTEGER, saved INTEGER, UNIQUE(media, quality, path)
                );
            """)
            if "digest" not in {row[1] for row in db.execute("PRAGMA table_info(files)")}:
                db.execute("ALTER TABLE files ADD COLUMN digest TEXT NOT NULL DEFAULT ''")
            if "actual" not in {row[1] for row in db.execute("PRAGMA table_info(files)")}:
                db.execute("ALTER TABLE files ADD COLUMN actual TEXT NOT NULL DEFAULT ''")
        self.connection = ConnectionGate()
        self.scanned: dict[str, list[Path]] = {}
        self.scan_lock = threading.Lock()
        self.path.chmod(0o600)
        self.lock = threading.Lock()
        self.local = threading.local()
        self.samples: deque[tuple[float, int]] = deque()
        self.expected = 0
        self.bytes = 0
        self.started = time.monotonic()
        self.errors: dict[int, str] = {}
        self.current_folder: Path | None = None
        self.current_audio = ""
        self.resuming = False
        self.locks = [threading.Lock() for _ in range(64)]

    def searches(self, operation: str, term: str = "") -> list[str]:
        """Keep the latest 15 distinct searches for this account, excluding links."""
        term = term.strip()
        with closing(sqlite3.connect(self.path)) as db, db:
            if operation == "clear":
                db.execute("DELETE FROM searches")
            elif operation == "delete":
                db.execute("DELETE FROM searches WHERE term=?", (term,))
            elif operation == "add" and 0 < len(term) <= 200 and "://" not in term:
                db.execute("DELETE FROM searches WHERE term=? COLLATE NOCASE", (term,))
                db.execute("INSERT INTO searches(term) VALUES(?)", (term,))
                db.execute("DELETE FROM searches WHERE id NOT IN (SELECT id FROM searches ORDER BY id DESC LIMIT 15)")
            return [row[0] for row in db.execute("SELECT term FROM searches ORDER BY id DESC")]

    def save(self, rows: list[dict], paused: bool) -> None:
        """Replace the entire ordered checkpoint atomically."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR REPLACE INTO checkpoint VALUES(1,?)", (json.dumps([rows, paused]),))

    def restore(self) -> tuple[list[dict], bool]:
        """Read pending references and the pause flag."""
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT payload FROM checkpoint WHERE id=1").fetchone()
        return json.loads(row[0]) if row else ([], False)

    def history(self, query: str, offset: int) -> list[dict]:
        """Return a page of receipts without exposing local paths."""
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            return [
                dict(row)
                for row in db.execute(
                    "SELECT id,title,quality,size,saved,actual FROM files WHERE instr(lower(title),lower(?)) "
                    "ORDER BY saved DESC,id DESC LIMIT 51 OFFSET ?",
                    (query, offset),
                )
            ]

    def folder(self, receipt: int) -> Path | None:
        """Only resolve recorded local file locations."""
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT path FROM files WHERE id=?", (receipt,)).fetchone()
        return Path(row[0]).parent if row else None

    def begin(self, resuming: bool) -> None:
        """Reset metrics for a new parent job."""
        with self.lock:
            self.samples.clear()
            self.errors.clear()
            self.expected = 0
            self.bytes = 0
            self.current_folder = None
            self.current_audio = ""
            self.started = time.monotonic()
            self.resuming = resuming

    def advance(self, count: int) -> None:
        """Count actual bytes written by concurrent segment workers."""
        with self.lock:
            self.bytes += count
            now = time.monotonic()
            if not self.samples or now - self.samples[-1][0] >= 0.25:
                self.samples.append((now, self.bytes))
                while self.samples[0][0] < now - 5:
                    self.samples.popleft()

    def metrics(self) -> dict:
        """Calculate aggregate speed over the most recent five seconds."""
        with self.lock:
            now = time.monotonic()
            start, count = self.samples[0] if self.samples else (self.started, 0)
            speed = (self.bytes - count) / max(now - start, 0.25)
            if not self.samples or now - self.samples[-1][0] > 5:
                speed = 0
            return {
                "speed": round(speed),
                "transferred": self.bytes,
                "elapsed": now - self.started,
                "expected": self.expected,
            }

    def _existing(self, base: Path, key: str, profile: str, code: str = "") -> Path | None:
        """Locate identical completed files, refreshing moved paths when needed."""
        with closing(sqlite3.connect(self.path)) as db:
            query = "SELECT path,size,digest FROM files WHERE media=? AND quality=?"
            rows = db.execute(query, (key, profile)).fetchall()
            if rows and not any(Path(row[0]).is_file() for row in rows):
                with self.scan_lock:
                    legacy = code and any(not row[2] for row in rows)
                    found = scan_library(base, self.path, {code} if legacy else set())
                    rows = db.execute(query, (key, profile)).fetchall()
                    # Old receipts lack hashes. Require a unique ISRC, size and container match.
                    for name, size, digest in rows:
                        if digest or not size or Path(name).exists():
                            continue
                        matches = [
                            path
                            for path in found.get(code, [])
                            if path.suffix.lower() == Path(name).suffix.lower() and path.stat().st_size == size
                        ]
                        if len(matches) == 1:
                            path = matches[0]
                            with db:
                                db.execute(
                                    "UPDATE OR IGNORE files SET path=?,digest=? WHERE media=? AND quality=? AND path=?",
                                    (str(path), fingerprint(path), key, profile, name),
                                )
                            return path
            for filename, size, digest in rows:
                path = Path(filename)
                if (
                    path.resolve().is_relative_to(base)
                    and path.is_file()
                    and path.stat().st_size == size
                    and size
                    and (not digest or fingerprint(path) == digest)
                ):
                    return path
        return None

    def _scanned_audio(self, base: Path, media: Any, quality: str, fmt: str, code: str) -> Path | None:
        """Reuse an inspected lossless file only when album, recording and format agree."""
        import mutagen

        from tdm_dl.desktop.library import recording_code

        album = getattr(getattr(media, "album", None), "name", "")
        duration = getattr(media, "duration", 0)
        if not album or not duration or quality not in ("LOSSLESS", "HI_RES_LOSSLESS"):
            return None
        for path in self.scanned.get(code, []):
            if path.is_symlink() or not path.resolve().is_relative_to(base) or recording_code(path) != code:
                continue
            try:
                audio: Any = mutagen.File(path, easy=True)
                if not audio or album not in audio.get("album", []) or abs(audio.info.length - duration) > 3:
                    continue
                codec = (getattr(audio.info, "codec", "") or type(audio).__name__).upper()
                if codec != ("ALAC" if fmt == "alac" else "FLAC"):
                    continue
                if quality == "HI_RES_LOSSLESS" and audio.info.bits_per_sample <= 16:
                    continue
            except (AttributeError, ValueError, mutagen.MutagenError):
                continue
            return path
        return None

    def _find_duplicate(
        self, base: Path, key: str, profile: str, media: Any, quality: str, settings: Any
    ) -> Path | None:
        """Prefer receipts and never override a failed checksum with metadata alone."""
        code = str(getattr(media, "isrc", "") or "").strip().upper()
        try:
            base = base.resolve()
            existing = self._existing(base, key, profile, code)
            if existing or not code or key.startswith("Video:") or settings.download_dolby_atmos:
                return existing
            if code in self.scanned:
                with closing(sqlite3.connect(self.path)) as db:
                    if db.execute("SELECT 1 FROM files WHERE media=? LIMIT 1", (key,)).fetchone():
                        return None
                return self._scanned_audio(base, media, quality, settings.audio_format, code)
        except (OSError, RuntimeError, sqlite3.Error):
            return None
        return None

    @staticmethod
    def _profile(dl: Any, media: Any, kwargs: dict[str, Any]) -> tuple[str, str]:
        """Avoid reusing legacy Atmos requests whose outputs were never verified."""
        video = type(media).__name__ == "Video"
        settings = dl.settings.data
        quality = (
            str(kwargs.get("quality_video") or settings.quality_video)
            if video
            else str(kwargs.get("quality_audio") or settings.quality_audio)
        )
        profile = f"{quality} · " + (
            ("MP4" if settings.video_convert_mp4 else "TS")
            if video
            else f"{settings.audio_format} · {int(settings.download_dolby_atmos)} · {int(settings.extract_flac)}"
        )
        if not video and settings.download_dolby_atmos and atmos.available(media):
            profile = "Atmos verified v1"
        return profile, quality

    def download(self, dl: Any, **kwargs: Any) -> tuple[bool, Path | str]:
        """Serialize duplicate IDs and retry failed transfers at their original position."""
        media = kwargs["media"]
        position = kwargs.get("list_position", 0)
        key = f"{type(media).__name__}:{media.id}"
        settings = dl.settings.data
        profile, quality = self._profile(dl, media, kwargs)
        base = Path(dl.path_base).expanduser().absolute()
        stop = kwargs.get("event_stop")
        with self.locks[hash(key) % len(self.locks)]:
            if self.resuming or (dl.skip_existing and not settings.symlink_to_track):
                existing = self._find_duplicate(base, key, profile, media, quality, settings)
                if existing:
                    self.current_folder = existing.parent
                    return False, existing
            retries = max(0, min(5, settings.auto_retries))
            attempt = 0
            while attempt <= retries:
                if not self.connection.wait(dl, stop):
                    return False, ""
                if dl.event_abort.is_set() or (stop and stop.is_set()):
                    return False, ""
                result = self._attempt(dl, base, key, profile, kwargs)
                if isinstance(result, tuple):
                    self.errors.pop(position, None)
                    return result
                self.errors[position] = result
                if result in (
                    "Insufficient disk space",
                    "Folder access denied",
                    atmos.UNAVAILABLE,
                    atmos.UNVERIFIED,
                    "Stereo stream received",
                    "Atmos track not found",
                ):
                    break
                if result == "Connection interrupted" and self.connection.wait(dl, stop, failed=True):
                    continue
                attempt += 1
                if attempt <= retries and dl.event_abort.wait(2 ** (attempt - 1)):
                    return False, ""
            return False, ""

    def _attempt(
        self, dl: Any, base: Path, key: str, profile: str, kwargs: dict[str, Any]
    ) -> tuple[bool, Path | str] | str:
        """Return a file result or a display-safe failure reason."""
        media = kwargs["media"]
        self.local.path = None
        self.local.verified_atmos = False
        self.local.skipped = False
        self.local.error = "Transfer failed"
        try:
            base.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(base).free < 32 * 1024**2:
                return "Insufficient disk space"
            success, filename = dl.item(**kwargs)
            if self.local.skipped:
                self.current_folder = Path(filename).parent
                return False, filename
            if success and filename:
                path = Path(self.local.path or filename)
                size = path.stat().st_size
                self.current_folder = path.parent
                try:
                    digest = fingerprint(path)
                    actual = "Dolby Atmos · E-AC-3 JOC" if self.local.verified_atmos else atmos.audio_label(path)
                    self.current_audio = actual if key.startswith("Track:") and not kwargs.get("list_position") else ""
                    profile = "Atmos verified v1" if self.local.verified_atmos else profile
                    with closing(sqlite3.connect(self.path)) as db, db:
                        db.execute("DELETE FROM files WHERE path=?", (str(path),))
                        db.execute(
                            "INSERT INTO files(media,title,quality,path,size,saved,digest,actual) VALUES(?,?,?,?,?,?,?,?)",
                            (key, media.name, profile, str(path), size, int(time.time()), digest, actual),
                        )
                except (sqlite3.Error, OSError):
                    dl.fn_logger.exception("Could not record completed download")
                return True, path
        except (ConnectionError, TimeoutError):
            return "Connection interrupted"
        except PermissionError:
            return "Folder access denied"
        except OSError as error:
            if error.errno == 28:
                return "Insufficient disk space"
            return "File or network error"
        except Exception as error:
            dl.fn_logger.exception(f"Download failed: {type(error).__name__}")
            return type(error).__name__
        return self.local.error
