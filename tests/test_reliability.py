"""Offline reliability tests for the desktop downloader."""

import json
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, Mock, patch

from PySide6 import QtWidgets
from tidalapi.album import Album
from tidalapi.media import Track

from tdm_dl.constants import QueueDownloadStatus
from tdm_dl.desktop.downloads import DownloadJournal
from tdm_dl.desktop.library import estimate_space
from tdm_dl.desktop.recovery import diagnostics
from tdm_dl.download import Download
from tdm_dl.gui import MainWindow
from tdm_dl.model.cfg import Settings


def worker(base: Path) -> Any:
    """Use local mocked transfers with real stop and pause flags."""
    dl = Mock(path_base=str(base), skip_existing=True, event_abort=Event(), event_run=Event())
    dl.event_run.set()
    dl.settings.data = Settings(auto_retries=0)
    return dl


def test_move_and_restart(tmp_path: Path) -> None:
    """Resolve the same recording after a restart, rename and directory change."""
    dl = worker(tmp_path)
    track = SimpleNamespace(id=7, name="Home")
    path = tmp_path / "one.flac"
    path.write_bytes(b"first")
    dl.item.return_value = (True, path)
    journal = DownloadJournal(tmp_path, "a")
    journal.save([{"id": "7", "kind": "track"}], False)
    assert journal.download(dl, media=track)[0]
    moved = tmp_path / "moved" / "two.flac"
    moved.parent.mkdir()
    path.rename(moved)
    (tmp_path / "other.flac").write_bytes(b"wrong")
    reopened = DownloadJournal(tmp_path, "a")
    assert reopened.restore()[0][0]["id"] == "7"
    reopened.begin(True)
    dl.skip_existing = False
    assert reopened.download(dl, media=track) == (False, moved)
    assert reopened.folder(reopened.history("Home", 0)[0]["id"]) == moved.parent
    dl.item.assert_called_once()


def test_offline_resume(tmp_path: Path) -> None:
    """An offline interval does not consume the retry budget."""
    dl = worker(tmp_path)
    path = tmp_path / "ok.flac"
    path.write_bytes(b"audio")
    journal = DownloadJournal(tmp_path, "one")
    dl.item.side_effect = [ConnectionError(), (True, path)]
    with patch("tdm_dl.desktop.recovery.reachable", side_effect=[False, True]):
        assert journal.download(dl, media=SimpleNamespace(id=1, name="A")) == (True, path)
    assert not journal.connection.offline.is_set()
    assert not journal.errors
    stopped = Event()
    stopped.set()
    dl.event_run.clear()
    assert not journal.connection.wait(dl, stopped)
    assert not dl.event_run.is_set()


def test_diagnostics() -> None:
    """No arbitrary string from the queue can appear in exported diagnostics."""
    private_input = "/Users/person/token?private_input=123"
    report = diagnostics(
        {
            "items": [
                {"title": private_input, "status": QueueDownloadStatus.Failed, "error": private_input},
                {"tracks": [{"status": "❌", "error": "Insufficient disk space", "title": private_input}]},
            ]
        }
    )
    assert private_input not in json.dumps(report)
    assert report["errors"] == {"Transfer failed": 1, "Insufficient disk space": 1}
    assert report["counts"] == {"Failed": 2}


def test_estimate(tmp_path: Path) -> None:
    """Sum only audio and measure the closest existing filesystem."""
    rows = [{"kind": "track", "duration": 100}, {"kind": "track", "duration": 200}, {"kind": "video", "duration": 300}]
    with patch("tdm_dl.desktop.library.shutil.disk_usage", return_value=SimpleNamespace(free=10)):
        assert estimate_space(tmp_path / "new", rows, "HIGH", False) == {"free": 10, "estimated": 12000000}


def test_safe_exit_cancel() -> None:
    """Cancelling before exit must leave active work and settings untouched."""
    window = Mock(shutdown=False, active_downloads={"a": Event()})
    window.settings.data = Settings(interface_language="th")
    event = Mock()
    with patch.object(QtWidgets.QMessageBox, "question", return_value=QtWidgets.QMessageBox.StandardButton.No) as ask:
        MainWindow.closeEvent(window, event)
    assert "กำลังดาวน์โหลด" in ask.call_args.args[2]
    event.ignore.assert_called_once()
    window.settings.save.assert_not_called()
    assert not window.shutdown


def test_only_missing_positions(tmp_path: Path) -> None:
    """A missing-only job retains the album template and original numbering."""
    dl: Any = object.__new__(Download)
    dl.settings = SimpleNamespace(data=Settings())
    dl.event_abort = Event()
    dl.progress_overall = MagicMock()
    dl.fn_logger = Mock()
    album = MagicMock(spec=Album)
    album.tdm_missing_ids = ["22"]
    tracks = [MagicMock(spec=Track) for _ in range(3)]
    for track, number in zip(tracks, [11, 22, 33], strict=True):
        track.id = number
    dl._setup_collection_download_context = Mock(return_value=("Albums/{list_pos}", "Album", "Album", tracks, True))
    dl.queue_item = Mock(return_value=(True, tmp_path / "test.flac"))
    report = Mock()
    dl.items("template", media=album, report_item=report, report_collection=Mock())
    dl.queue_item.assert_called_once()
    assert dl.queue_item.call_args.kwargs["list_position"] == 2
    assert dl.queue_item.call_args.kwargs["list_total"] == 3
    assert dl.queue_item.call_args.kwargs["file_template"] == "Albums/{list_pos}"
    report.assert_any_call(0, QueueDownloadStatus.Skipped)
    report.assert_any_call(1, QueueDownloadStatus.Finished)


def test_restore_collection_after_network_loss(tmp_path: Path) -> None:
    """Recovery retains the missing-only selection across a session lookup failure."""
    from requests.exceptions import Timeout

    window = Mock()
    window.dl = worker(tmp_path)
    window.dl.journal = DownloadJournal(tmp_path, "one")
    album = SimpleNamespace()
    window.tidal.session.album.side_effect = [Timeout(), album]
    window.on_queue_download.return_value = QueueDownloadStatus.Finished
    saved = {"kind": "album", "id": "1", "missing": ["42"]}
    with patch("tdm_dl.desktop.recovery.reachable", side_effect=[False, True]):
        result = MainWindow._run_queue_job(window, saved, Mock(), "HIGH", "720", Event())
    assert result == QueueDownloadStatus.Finished
    assert album.tdm_missing_ids == ["42"]
    window.on_queue_download.assert_called_once()


def test_legacy_rename(tmp_path: Path, monkeypatch) -> None:
    """An album re-download can recover a pre-hash receipt after a rename."""
    import sqlite3
    from contextlib import closing

    dl = worker(tmp_path)
    journal = DownloadJournal(tmp_path, "old")
    track = SimpleNamespace(id=7, name="Home", isrc="ABC")
    path = tmp_path / "one.flac"
    path.write_bytes(b"first")
    dl.item.return_value = (True, path)
    assert journal.download(dl, media=track)[0]
    with closing(sqlite3.connect(journal.path)) as db, db:
        db.execute("UPDATE files SET digest=''")
    moved = path.rename(tmp_path / "renamed.flac")
    monkeypatch.setattr("tdm_dl.desktop.library.recording_code", lambda path: "ABC")
    assert journal.download(dl, media=track, list_position=1) == (False, moved)
    dl.item.assert_called_once()


def test_scanned_album_rename(tmp_path: Path, monkeypatch) -> None:
    """Reuse an inspected recording without a receipt only for compatible output."""
    journal = DownloadJournal(tmp_path, "scan")
    dl = worker(tmp_path)
    path = tmp_path / "renamed.flac"
    path.write_bytes(b"audio")
    journal.scanned = {"ABC": [path]}
    track = SimpleNamespace(id=7, name="Home", album=SimpleNamespace(name="Demo"), duration=150, isrc="ABC")
    audio = Mock(info=SimpleNamespace(codec="flac", bits_per_sample=16, length=150))
    audio.get.return_value = ["Demo"]
    monkeypatch.setattr("mutagen.File", lambda *args, **kwargs: audio)
    monkeypatch.setattr("tdm_dl.desktop.library.recording_code", lambda path: "ABC")
    assert journal.download(dl, media=track, quality_audio="LOSSLESS", list_position=1) == (False, path)
    dl.item.assert_not_called()
    assert journal._scanned_audio(tmp_path, track, "HI_RES_LOSSLESS", "original", "ABC") is None
    assert journal._scanned_audio(tmp_path, track, "LOSSLESS", "alac", "ABC") is None
