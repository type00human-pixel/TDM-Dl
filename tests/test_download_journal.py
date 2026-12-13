"""Check queue recovery and file receipts with synthetic media."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from tdm_dl.desktop.downloads import DownloadJournal
from tdm_dl.model.cfg import Settings


def test_checkpoint_is_account_scoped(tmp_path: Path) -> None:
    """A restart preserves order and pause state only for the signed-in account."""
    rows = [{"id": "7", "kind": "album"}, {"id": "4", "kind": "track"}]
    DownloadJournal(tmp_path, "first").save(rows, True)
    assert DownloadJournal(tmp_path, "first").restore() == [rows, True]
    assert DownloadJournal(tmp_path, "second").restore() == ([], False)


def test_download_retries_and_duplicates(tmp_path: Path) -> None:
    """A receipt only suppresses a matching quality when its file is intact."""
    journal = DownloadJournal(tmp_path, "test")
    song = SimpleNamespace(id=42, name="Demo")
    target = tmp_path / "demo.flac"
    target.write_bytes(b"audio")
    dl = Mock(path_base=str(tmp_path), skip_existing=True)
    dl.settings.data = Settings(symlink_to_track=False)
    dl.event_abort.is_set.return_value = False
    dl.event_abort.wait.return_value = False
    dl.item.side_effect = [(False, target), (True, target), (True, target), (True, target)]
    assert journal.download(dl, media=song, quality_audio="HIGH") == (True, target)
    assert dl.item.call_count == 2
    receipt = journal.history("demo", 0)[0]
    assert journal.folder(receipt["id"]) == tmp_path
    assert journal.download(dl, media=song, quality_audio="HIGH") == (False, target)
    assert journal.download(dl, media=song, quality_audio="LOSSLESS") == (True, target)
    target.write_bytes(b"changed")
    assert journal.download(dl, media=song, quality_audio="LOSSLESS") == (True, target)
    assert dl.item.call_count == 4


def test_low_space_stops_before_transfer(tmp_path: Path, monkeypatch) -> None:
    """A storage failure should avoid repeated network attempts."""
    journal = DownloadJournal(tmp_path, "test")
    dl = Mock(path_base=str(tmp_path), skip_existing=False)
    dl.settings.data = Settings()
    dl.event_abort.is_set.return_value = False
    monkeypatch.setattr("tdm_dl.desktop.downloads.shutil.disk_usage", lambda path: SimpleNamespace(free=1))
    assert journal.download(dl, media=SimpleNamespace(id=42), list_position=3) == (False, "")
    assert journal.errors[3] == "Insufficient disk space"
    dl.item.assert_not_called()
