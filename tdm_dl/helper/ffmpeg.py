"""Find an explicit, bundled, or system FFmpeg without installing at runtime."""

import os
import shutil
import sys
from pathlib import Path


def resolve_ffmpeg(configured: str = "") -> str:
    """Keep valid user overrides; recover from paths saved before moving the app."""
    if configured.strip():
        found = shutil.which(os.path.expanduser(configured.strip()))
        if found:
            return found
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    bundled = root / "vendor" / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
    if bundled.is_file() and os.access(bundled, os.X_OK):
        return str(bundled)
    return shutil.which("ffmpeg") or ""
