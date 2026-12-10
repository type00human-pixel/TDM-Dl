"""Regression checks for TDM identity, settings migration, and detached updates."""

from pathlib import Path
from unittest.mock import patch

import pytest

from tdm_dl import CONFIG_NAME, name_package, update_available
from tdm_dl.helper.path import path_config_base


@pytest.mark.parametrize("legacy_name", ["tidal_dl_ng", "tidal_dl_ng-dev", "tidal-dl-ng", "tidal-dl-ng-dev"])
def test_legacy_settings_and_tokens_migrate_without_removing_originals(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, legacy_name: str
) -> None:
    """Each prior edition can migrate into the shared TDM configuration directory."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    source: Path = tmp_path / legacy_name
    source.mkdir()
    for filename in ("settings.json", "token.json"):
        (source / filename).write_text('{"fixture": true}', encoding="utf-8")
    (source / "app.log").write_text("Do not copy logs", encoding="utf-8")
    destination: Path = Path(path_config_base())
    assert destination == tmp_path / CONFIG_NAME
    for filename in ("settings.json", "token.json"):
        assert (destination / filename).read_bytes() == (source / filename).read_bytes()
        assert (destination / filename).stat().st_mode & 0o777 == 0o600
    assert not (destination / "app.log").exists()


def test_existing_tdm_configuration_is_never_replaced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A second launch preserves changes made after migration."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    source: Path = tmp_path / "tidal_dl_ng"
    source.mkdir()
    (source / "settings.json").write_text("old", encoding="utf-8")
    destination: Path = Path(path_config_base())
    (destination / "settings.json").write_text("new", encoding="utf-8")
    assert Path(path_config_base()) == destination
    assert (destination / "settings.json").read_text(encoding="utf-8") == "new"


def test_new_install_has_stable_configuration_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Source and bundled execution share one TDM directory without creating files eagerly."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert name_package() == "tdm_dl"
    assert Path(path_config_base()) == tmp_path / "tdm-dl"
    assert not (tmp_path / "tdm-dl").exists()


def test_update_checks_are_local_and_detached_from_previous_hosts() -> None:
    """Checking the local version never requests an upstream release endpoint."""
    with patch("requests.get") as request:
        available, release = update_available()
    request.assert_not_called()
    assert not available
    assert release.version.startswith("v")
    assert release.url == ""


def test_signing_out_does_not_reimport_a_legacy_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Migration runs once so logout cannot silently restore the previous account."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    source: Path = tmp_path / "tidal_dl_ng"
    source.mkdir()
    (source / "token.json").write_text('{"fixture": true}', encoding="utf-8")
    destination: Path = Path(path_config_base())
    (destination / "token.json").unlink()
    path_config_base()
    assert not (destination / "token.json").exists()
    assert (source / "token.json").exists()


def test_failed_migration_can_retry_without_leaving_a_partial_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed copy is removed before a later launch retries migration."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    source: Path = tmp_path / "tidal_dl_ng"
    source.mkdir()
    (source / "token.json").write_text('{"fixture": true}', encoding="utf-8")
    with patch("tdm_dl.helper.path.shutil.copyfileobj", side_effect=OSError("fixture failure")):
        destination: Path = Path(path_config_base())
    assert not (destination / "token.json").exists()
    assert not (destination / ".legacy-migrated").exists()
    path_config_base()
    assert (destination / "token.json").read_bytes() == (source / "token.json").read_bytes()


def test_resources_resolve_outside_the_project_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Installed console commands retain their icons when started from another directory."""
    from tdm_dl.helper.path import resource_path

    monkeypatch.chdir(tmp_path)
    icon: Path = Path(resource_path("tdm_dl/ui/icon256.png"))
    assert icon.is_file()
    assert icon.parent.name == "ui"


def test_bundled_resources_use_the_bundle_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """PyInstaller resource paths use the bundle rather than the source checkout."""
    import sys

    from tdm_dl.helper.path import resource_path

    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert Path(resource_path("tdm_dl/ui/icon256.png")) == tmp_path / "tdm_dl/ui/icon256.png"
