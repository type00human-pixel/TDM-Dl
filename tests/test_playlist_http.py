"""Verify the shared video playlist HTTP client's lifecycle and verification."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from tdm_dl.download import RequestsClient


def test_playlist_http_verifies_tls_closes_response_and_preserves_redirect_url() -> None:
    """Playlist paths resolve against the final URL, with retrying verified requests."""
    with patch("tdm_dl.download.requests.Session") as factory:
        session: MagicMock = factory.return_value.__enter__.return_value
        response: MagicMock = session.get.return_value.__enter__.return_value
        response.text = "#EXTM3U"
        response.url = "https://cdn.example/final/index.m3u8"
        assert RequestsClient().download("https://cdn.example/start") == (response.text, response.url)
    session.get.assert_called_once_with("https://cdn.example/start", timeout=45, headers={}, verify=True)
    response.raise_for_status.assert_called_once()
    session.get.return_value.__exit__.assert_called_once()
    factory.return_value.__exit__.assert_called_once()
    assert session.mount.call_args.args[0] == "https://"


def test_playlist_http_error_still_closes_network_resources() -> None:
    """A failed response propagates after both context managers clean up."""
    with patch("tdm_dl.download.requests.Session") as factory:
        session: MagicMock = factory.return_value.__enter__.return_value
        response: MagicMock = session.get.return_value.__enter__.return_value
        response.raise_for_status.side_effect = requests.HTTPError("fixture error")
        with pytest.raises(requests.HTTPError):
            RequestsClient().download("https://cdn.example/failure")
    session.get.return_value.__exit__.assert_called_once()
    factory.return_value.__exit__.assert_called_once()
