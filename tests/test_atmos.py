"""Regression checks for Atmos requests, fallback streams and verified files."""

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from tidalapi.media import Track

from tdm_dl.desktop.downloads import DownloadJournal
from tdm_dl.download import Download
from tdm_dl.helper import atmos
from tdm_dl.model.cfg import Settings


@pytest.mark.parametrize(
    ("codec", "mode", "accepted"),
    [
        ("AAC", "DOLBY_ATMOS", False),
        ("MP4A", "STEREO", False),
        ("EAC3", "STEREO", False),
        ("ec-3", "DOLBY_ATMOS", True),
        ("EAC3", None, True),
    ],
)
def test_manifest(codec: str, mode: str | None, accepted: bool) -> None:
    """A catalog badge alone cannot authorize saving stereo as Atmos."""
    dl = object.__new__(Download)
    dl.settings = MagicMock(data=Settings(download_dolby_atmos=True))
    dl.tidal = MagicMock()
    dl.session = MagicMock()
    dl.fn_logger = MagicMock()
    dl.journal = MagicMock()
    track = MagicMock(spec=Track, id=9, audio_modes=[], media_metadata_tags=["DOLBY_ATMOS"])
    stream = MagicMock()
    dl._atmos_stream = MagicMock(return_value=stream)
    stream.audio_mode = mode
    stream.get_stream_manifest.return_value.codecs = codec
    info = dl._get_track_stream_info(track)
    assert (info.stream_manifest is not None) == accepted
    if not accepted:
        assert dl.journal.local.error == ("Stereo stream received" if mode == "STEREO" else atmos.UNAVAILABLE)


def test_verify_profile(tmp_path: Path, monkeypatch) -> None:
    """Require actual JOC profile and successful decode, not just channel count."""
    monkeypatch.setattr(atmos, "resolve_ffmpeg", lambda _: "ffmpeg")
    result = SimpleNamespace(
        returncode=0, stderr=b"  Stream #0:0[0x1](und): Audio: eac3 (Dolby Digital Plus + Dolby Atmos), 48000 Hz"
    )
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: result)
    assert atmos.verified(tmp_path / "demo.m4a", "")
    result.returncode = 1
    assert not atmos.verified(tmp_path / "demo.m4a", "")
    result.returncode = 0
    result.stderr = b"  Stream #0:0: Audio: eac3, 48000 Hz, 5.1"
    assert not atmos.verified(tmp_path / "demo.m4a", "")


def test_real_aac(tmp_path: Path) -> None:
    """Reject an actual AAC stereo file and record its format in ordinary history."""
    binary = shutil.which("ffmpeg")
    if not binary:
        pytest.skip("No FFmpeg")
    path = tmp_path / "test.m4a"
    subprocess.run(  # noqa: S603
        [
            binary,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=500:duration=1",
            "-ac",
            "2",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            str(path),
        ],
        check=True,
    )
    assert not atmos.verified(path, binary)
    journal = DownloadJournal(tmp_path, "test")
    dl = MagicMock(path_base=str(tmp_path), skip_existing=True)
    dl.settings.data = Settings()
    dl.event_abort.is_set.return_value = False
    dl.item.return_value = (True, path)
    track = SimpleNamespace(id=1, name="Demo", audio_modes=["DOLBY_ATMOS"])
    assert journal.download(dl, media=track)[0]
    assert "AAC" in journal.history("", 0)[0]["actual"]
    dl.settings.data.download_dolby_atmos = True
    assert journal._profile(dl, track, {})[0] == "Atmos verified v1"


def test_stereo_survives_failed_atmos(tmp_path: Path, monkeypatch) -> None:
    """A failed file verification must not publish audio or overwrite the stereo copy."""
    dl = object.__new__(Download)
    dl.settings = MagicMock(data=Settings(download_dolby_atmos=True, format_track="{track_title}"))
    dl.path_base = str(tmp_path)
    dl.skip_existing = True
    dl.fn_logger = MagicMock()
    dl.journal = MagicMock()
    media = MagicMock(spec=Track, id=3, audio_modes=["DOLBY_ATMOS"], media_metadata_tags=[])
    media.name = media.full_name = "Demo"
    media.version = None
    stereo = tmp_path / "Demo.m4a"
    stereo.write_bytes(b"existing")
    dest, _, skip, _ = dl._prepare_file_paths_and_skip_logic(media, "{track_title}", None, 0, 0)
    assert dest == tmp_path / "Demo [Dolby Atmos].m4a"
    assert not skip
    monkeypatch.setattr(dl, "_download", lambda **kwargs: (True, kwargs["path_file"]))
    monkeypatch.setattr(dl, "_handle_metadata_and_extras", MagicMock())
    monkeypatch.setattr(atmos, "verified", lambda *args: False)
    assert not dl._perform_actual_download(media, dest, None, False, False, None)
    assert dl.journal.local.error == atmos.UNVERIFIED
    assert not dest.exists()
    assert stereo.read_bytes() == b"existing"


def test_atmos_request_preserves_session() -> None:
    """An Atmos lookup must not change the session even on a 404."""
    from tidalapi.exceptions import ObjectNotFound

    dl = object.__new__(Download)
    dl.settings = MagicMock(data=Settings(download_dolby_atmos=True))
    dl.tidal = MagicMock()
    dl.session = MagicMock()
    dl.fn_logger = MagicMock()
    dl.journal = MagicMock()
    track = MagicMock(spec=Track, id=9, audio_modes=["DOLBY_ATMOS"])
    dl.session.request.request.side_effect = ObjectNotFound("missing")
    assert dl._get_track_stream_info(track).stream_manifest is None
    args = dl.session.request.request.call_args.args
    assert args[2]["audioMode"] == "DOLBY_ATMOS"
    assert args[2]["audioquality"] == str(dl.settings.data.quality_audio)
    dl.session.load_oauth_session.assert_not_called()
    assert not dl.tidal.mock_calls
    assert dl.journal.local.error == "Atmos track not found"
