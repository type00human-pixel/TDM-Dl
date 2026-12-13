"""Offline checks for file inspection and template handling."""

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from tidalapi.album import Album
from tidalapi.media import Track
from tidalapi.playlist import Playlist

from tdm_dl.desktop.downloads import DownloadJournal
from tdm_dl.desktop.inspection import inspect_tracks, locate_audio
from tdm_dl.download import Download
from tdm_dl.model.cfg import Settings


def test_preview(tmp_path: Path) -> None:
    """Preview a nested album path without starting downloads or making folders."""
    journal = DownloadJournal(tmp_path, "one")
    dl: Any = object.__new__(Download)
    dl.path_base = str(tmp_path)
    dl.settings = SimpleNamespace(data=Settings(format_album="{album_title}/{album_track_num}. {track_title}"))
    album = MagicMock(spec=Album)
    album.name = "Example"
    album.num_tracks = 12
    track = MagicMock(spec=Track)
    track.id = 7
    track.track_num = 3
    track.album = album
    track.name = "Home"
    track.full_name = "Home"
    track.version = None
    track.isrc = "TEST"
    track.media_metadata_tags = []
    rows: list[dict[str, Any]] = [{"kind": "track"}]
    inspect_tracks(dl, journal, album, [track], rows)
    info = rows[0]["inspection"]
    assert info["status"] == "Missing"
    assert info["filename"] == "Example/03. Home.m4a"
    assert info["isrc"] == "TEST"
    assert not (tmp_path / "Example").exists()
    playlist = MagicMock(spec=Playlist)
    playlist.name = "Mix"
    dl.settings.data.format_playlist = "{playlist_name}/{list_pos}. {track_title}"
    rows.append({"kind": "track"})
    inspect_tracks(dl, journal, playlist, [track, track], rows)
    assert rows[1]["inspection"]["filename"] == "Mix/2. Home.m4a"


def test_unreadable(tmp_path: Path) -> None:
    """Keep unreadable files distinct from missing ones."""
    path = tmp_path / "bad.flac"
    path.write_bytes(b"bad")
    assert locate_audio(tmp_path, path, [], "HIGH")["status"] == "Unreadable audio"
    assert locate_audio(tmp_path / "other", path, [], "HIGH")["status"] == "Missing"


@pytest.mark.parametrize(
    ("codec", "ext", "status"),
    [("flac", "flac", "Below Hi-Res"), ("alac", "m4a", "Below Hi-Res"), ("aac", "m4a", "Lossy audio")],
)
def test_saved_audio(tmp_path: Path, codec: str, ext: str, status: str) -> None:
    """Read technical properties and tags from real short local fixtures."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        pytest.skip("Requires FFmpeg")
    path = tmp_path / f"sample.{ext}"
    subprocess.run(  # noqa: S603 - fixed fixture arguments and a pytest temporary path
        [
            ffmpeg,
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=0.2",
            "-metadata",
            "title=Home",
            "-c:a",
            codec,
            str(path),
        ],
        check=True,
    )
    result = locate_audio(tmp_path, tmp_path / "new.flac", [path], "HI_RES_LOSSLESS")
    assert result["status"] == status, result
    assert "44.1 kHz" in result["audio"]
    assert result["tags"] == "Home"
    from tdm_dl.desktop.inspection import audio_report

    assert audio_report(path, "HIGH", decoder=ffmpeg)["status"] == "File found"
    assert audio_report(path, "HIGH", duration=180)["status"] == "Duration mismatch"
    assert locate_audio(tmp_path, path, [], "HIGH", receipts={path: (1, "")})["status"] == "File changed"
    if codec == "flac":
        path.write_bytes(path.read_bytes()[:-512])
        assert audio_report(path, "HIGH", decoder=ffmpeg)["status"] == "Unreadable audio"
