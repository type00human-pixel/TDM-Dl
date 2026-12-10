"""TIDAL share-link parsing without executing pasted HTML or accessing the network."""

import pytest

from tdm_dl.desktop.links import tidal_reference


@pytest.mark.parametrize(
    ("text", "kind", "identifier"),
    [
        ("https://tidal.com/browse/track/123?u=share", "track", "123"),
        ("https://listen.tidal.com/album/456", "album", "456"),
        ("tidal.com/browse/artist/77", "artist", "77"),
        ('<iframe src="https://embed.tidal.com/tracks/123"></iframe>', "track", "123"),
        ('<a href="https://tidal.com/playlist/abc-def?x=1&amp;y=2">Shared</a>', "playlist", "abc-def"),
        ("https://listen.tidal.com/#/video/88", "video", "88"),
        ("https://embed.tidal.com/?type=albums&id=456", "album", "456"),
    ],
)
def test_share_urls_and_html_resolve_to_media(text: str, kind: str, identifier: str) -> None:
    """Supported share shapes retain the intended media ID."""
    assert tidal_reference(text) == {"kind": kind, "id": identifier}


@pytest.mark.parametrize(
    "text",
    [
        "Don Toliver",
        "",
        "https://tidal.com.evil.example/track/123",
        "https://example.com/?url=https%3A%2F%2Ftidal.com%2Ftrack%2F123",
        '<a href="javascript:alert(1)">Track</a>',
        "https://tidal.com/track/not-numeric",
        "https://link.tidal.com/device-code",
    ],
)
def test_non_media_and_untrusted_input_remain_plain_search(text: str) -> None:
    """Ordinary text and foreign hosts never become application media commands."""
    assert tidal_reference(text) is None
