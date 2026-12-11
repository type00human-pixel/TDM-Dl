"""Stable release selection and platform matching checks."""

from unittest.mock import MagicMock, patch

import pytest

from tdm_dl.desktop.updates import check_update


@pytest.mark.parametrize(
    ("system", "machine", "suffix"),
    [("Windows", "AMD64", "Windows-x86_64.zip"), ("Darwin", "arm64", "macOS-arm64.zip")],
)
def test_update_matches_platform(system: str, machine: str, suffix: str) -> None:
    """Offer a newer stable release for the running platform."""
    url = f"https://github.com/type00human-pixel/TDM-Dl/releases/download/v0.35.0/app-{suffix}"
    response = MagicMock()
    response.__enter__.return_value = response
    response.json.return_value = {
        "tag_name": "v0.35.0",
        "assets": [{"name": f"app-{suffix}", "browser_download_url": url}],
    }
    with (
        patch("tdm_dl.desktop.updates.requests.get", return_value=response),
        patch("tdm_dl.desktop.updates.metadata_project", return_value=MagicMock(version="0.34.3")),
        patch("tdm_dl.desktop.updates.platform.system", return_value=system),
        patch("tdm_dl.desktop.updates.platform.machine", return_value=machine),
    ):
        result = check_update()
    assert result["available"] is True
    assert result["url"] == url
