"""Failure-path coverage for the project-wide type and runtime audit."""

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from tidalapi.artist import Role
from tidalapi.media import Track
from tidalapi.playlist import Playlist

from tdm_dl.config import Tidal
from tdm_dl.download import Download
from tdm_dl.helper.path import format_path_media, format_str_media
from tdm_dl.model.cfg import Settings, Token
from tdm_dl.model.downloader import DownloadSegmentResult


@pytest.mark.parametrize("missing_index", [0, 1])
def test_merge_rejects_missing_segment(tmp_path: Path, missing_index: int) -> None:
    """Missing first AND last segments must not report a successful download."""
    downloader = object.__new__(Download)
    downloader.fn_logger = MagicMock()
    segments = []
    for index in range(2):
        path = tmp_path / f"segment-{index}"
        if index != missing_index:
            path.write_bytes(b"audio")
        segments.append(DownloadSegmentResult(True, "", path, index))
    assert not downloader._segments_merge(tmp_path / "result.flac", segments)


def test_merge_keeps_segment_order_and_data(tmp_path: Path) -> None:
    """The successful path still joins the original bytes and removes temporary segments."""
    downloader = object.__new__(Download)
    downloader.fn_logger = MagicMock()
    segments = []
    for index, content in enumerate((b"first", b"last")):
        path = tmp_path / f"segment-{index}"
        path.write_bytes(content)
        segments.append(DownloadSegmentResult(True, "", path, index))
    output = tmp_path / "result.flac"
    assert downloader._segments_merge(output, segments)
    assert output.read_bytes() == b"firstlast"
    assert all(not segment.path_segment.exists() for segment in segments)


def test_playlist_duration_uses_playlist_metadata() -> None:
    """Playlist duration placeholders must work for a playlist, not only an album."""
    playlist = MagicMock(spec=Playlist)
    playlist.duration = 1919
    assert format_str_media("playlist_duration_minutes", playlist, 0, 0, 0) == "31:59"


def test_missing_album_does_not_break_other_track_placeholders() -> None:
    """Sparse API tracks can still provide their own title and number."""
    track = MagicMock(spec=Track)
    track.album = None
    track.track_num = 2
    track.full_name = "Test track"
    assert format_str_media("track_title", track, 0, 0, 0) == "Test track"
    assert format_str_media("album_track_num", track, 0, 0, 0) == "2"


@pytest.mark.parametrize(
    ("album_explicit", "expected"), [(True, "Artist/Album (Explicit)/Track"), (False, "Artist/Album/Track")]
)
def test_album_explicit_template_works_for_single_track(album_explicit: bool, expected: str) -> None:
    """Album-level explicit suffix resolves from a track's parent album."""
    track = MagicMock(spec=Track)
    track.album.name = "Album"
    track.album.explicit = album_explicit
    artist = MagicMock()
    artist.name = "Artist"
    artist.roles = [Role.main]
    track.album.artists = [artist]
    track.full_name = "Track"
    assert format_path_media("{album_artist}/{album_title}{album_explicit}/{track_title}", track) == expected


def test_settings_json_preserves_saved_fields() -> None:
    """Switching JSON mixins must preserve existing settings and enum values."""
    settings = Settings.from_json('{"quality_audio":"HI_RES_LOSSLESS","audio_format":"alac","lyrics_embed":true}')
    restored = Settings.from_json(settings.to_json())
    assert restored.quality_audio == "HI_RES_LOSSLESS"
    assert restored.audio_format == "alac"
    assert restored.lyrics_embed is True


def test_saved_token_expiry_restores_datetime() -> None:
    """Stored Unix timestamps are translated to tidalapi's datetime input without touching a real token."""
    expiry = 1800000000.0
    state = SimpleNamespace(
        token_from_storage=True,
        data=Token.from_dict(
            {"token_type": "Bearer", "access_token": "test", "refresh_token": "test-refresh", "expiry_time": expiry}
        ),
        session=MagicMock(),
    )
    state.session.load_oauth_session.return_value = True
    assert Tidal.login_token(state)
    call = state.session.load_oauth_session.call_args
    assert isinstance(call.args[3], datetime)
    assert call.args[3].timestamp() == expiry


def test_merge_preserves_optional_final_segment_workaround(tmp_path: Path) -> None:
    """TIDAL can advertise an unused final URL; successful preceding audio still merges."""
    downloader = object.__new__(Download)
    downloader.fn_logger = MagicMock()
    first = tmp_path / "first"
    first.write_bytes(b"complete audio")
    segments = [
        DownloadSegmentResult(True, "first", first, 0),
        DownloadSegmentResult(False, "optional", tmp_path / "optional", 1),
    ]
    output = tmp_path / "result.flac"
    assert downloader._segments_merge(output, segments)
    assert output.read_bytes() == b"complete audio"


def test_merge_rejects_no_downloaded_audio(tmp_path: Path) -> None:
    """An empty result must never create an empty successful audio file."""
    downloader = object.__new__(Download)
    downloader.fn_logger = MagicMock()
    output = tmp_path / "result.flac"
    assert not downloader._segments_merge(output, [])
    assert not output.exists()
