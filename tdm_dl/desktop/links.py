"""Parse TIDAL share URLs and embed HTML without executing or fetching pasted content."""

from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urlsplit


class _ShareParser(HTMLParser):
    """Collect link destinations from pasted share or embed markup."""

    def __init__(self) -> None:
        """Initialize an empty list of candidate URLs."""
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Collect href and src attributes without interpreting markup.

        Args:
            tag (str): HTML tag name.
            attrs (list[tuple[str, str | None]]): Parsed attributes.
        """
        self.urls.extend(value for key, value in attrs if key in ("href", "src") and value)


def tidal_reference(text: str) -> dict[str, str] | None:
    """Extract a supported media destination from a URL or share/embed HTML.

    Args:
        text (str): Pasted text, bounded to 20,000 characters by the caller.

    Returns:
        dict[str, str] | None: Media kind and ID, or None for ordinary search text.
    """
    parser: _ShareParser = _ShareParser()
    parser.feed(text)
    candidates: list[str] = [*parser.urls, text.strip()]
    candidates.extend(re.findall(r"https?://[^\s<>\"']+", unescape(text)))
    kinds: dict[str, str] = {
        "track": "track",
        "tracks": "track",
        "album": "album",
        "albums": "album",
        "artist": "artist",
        "artists": "artist",
        "video": "video",
        "videos": "video",
        "playlist": "playlist",
        "playlists": "playlist",
        "mix": "mix",
        "mixes": "mix",
    }
    for candidate in candidates:
        candidate = unescape(candidate).strip()
        if candidate.startswith(("tidal.com/", "listen.tidal.com/", "embed.tidal.com/", "www.tidal.com/")):
            candidate = "https://" + candidate
        try:
            url = urlsplit(candidate)
        except ValueError:
            continue
        if url.scheme not in ("https", "http") or url.hostname not in (
            "tidal.com",
            "www.tidal.com",
            "listen.tidal.com",
            "embed.tidal.com",
        ):
            continue
        parts: list[str] = unquote(url.path or "/").strip("/").split("/")
        query: dict[str, list[str]] = parse_qs(url.query)
        if query.get("type") and query.get("id"):
            parts = [query["type"][0], query["id"][0]]
        if url.fragment.startswith("/"):
            parts = unquote(url.fragment).strip("/").split("/")
        for index, part in enumerate(parts[:-1]):
            kind: str | None = kinds.get(part.lower())
            identifier: str = parts[index + 1]
            if kind and re.fullmatch(r"[A-Za-z0-9_-]{1,100}", identifier):
                if kind in ("track", "album", "artist", "video") and not identifier.isdecimal():
                    continue
                return {"kind": kind, "id": identifier}
    return None
