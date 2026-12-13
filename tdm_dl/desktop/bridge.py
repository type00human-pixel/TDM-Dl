"""Local desktop music interface and its Qt WebChannel bridge."""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections.abc import Callable
from contextlib import nullcontext
from datetime import date
from functools import lru_cache
from html import unescape
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import requests
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from requests.adapters import HTTPAdapter, Retry
from tidalapi.album import Album
from tidalapi.artist import DEFAULT_ARTIST_IMG, Artist
from tidalapi.exceptions import ObjectNotFound, TooManyRequests
from tidalapi.media import Quality, Track, Video
from tidalapi.mix import Mix, MixV2
from tidalapi.page import PageItem, PageLink
from tidalapi.playlist import Playlist
from tidalapi.session import Session

from tdm_dl.constants import REQUESTS_TIMEOUT_SEC, AudioFormat, CoverDimensions, QualityVideo, QueueDownloadStatus
from tdm_dl.desktop.account import DesktopAccount
from tdm_dl.desktop.downloads import DownloadJournal
from tdm_dl.desktop.inspection import inspect_tracks
from tdm_dl.desktop.library import estimate_space
from tdm_dl.desktop.links import tidal_reference
from tdm_dl.desktop.recovery import diagnostics
from tdm_dl.desktop.updates import check_update
from tdm_dl.desktop.window_style import blend_titlebar
from tdm_dl.desktop.zoom import ZoomLock
from tdm_dl.helper import atmos
from tdm_dl.helper.ffmpeg import resolve_ffmpeg
from tdm_dl.helper.path import path_config_base
from tdm_dl.logger import logger_gui
from tdm_dl.model.cfg import HelpSettings
from tdm_dl.model.cfg import Settings as ModelSettings

if TYPE_CHECKING:
    from tdm_dl.gui import MainWindow


MEDIA_TYPES: dict[str, type[Any]] = {
    "video": Video,
    "track": Track,
    "album": Album,
    "artist": Artist,
    "playlist": Playlist,
    "mix": Mix,
}


@lru_cache(maxsize=256)
def artist_picture(session: Any, artist_id: str, name: str) -> str:
    """Recover artwork by exact artist ID when detail responses omit the picture."""
    try:
        results: dict[str, Any] = session.search(name, models=[Artist], limit=20)
        for candidate in results.get("artists", []):
            picture: Any = getattr(candidate, "picture", None)
            if str(candidate.id) == artist_id and picture and picture != DEFAULT_ARTIST_IMG:
                return candidate.image(750)
    except (requests.RequestException, ValueError, TypeError, AttributeError, KeyError):
        logger_gui.debug(f"Artist artwork lookup unavailable for {artist_id}.")
    return ""


def media_payload(media: Any) -> dict[str, Any]:
    """Serialize public music information without exposing credentials.

    Args:
        media (Any): A TIDAL media object.

    Returns:
        dict[str, Any]: JSON-compatible information for display.
    """
    kind: str = (
        "mix"
        if isinstance(media, MixV2)
        else next((name for name, cls in MEDIA_TYPES.items() if isinstance(media, cls)), "track")
    )
    album: Any = getattr(media, "album", None)
    artist: Any = getattr(media, "artist", None) or getattr(album, "artist", None)
    artist_id: Any = getattr(artist, "id", None)
    cover_source: Any = album if kind == "track" and album else media
    cover: str = ""
    try:
        cover = (
            cover_source.image(750, 500) if kind == "video" else cover_source.image(750 if kind == "artist" else 640)
        ) or ""
    except (AttributeError, ValueError, TypeError, IndexError):
        logger_gui.debug(f"Artwork unavailable for {kind} {getattr(media, 'id', '')}.")
    if kind == "artist" and getattr(media, "picture", None) in (None, "", DEFAULT_ARTIST_IMG):
        cover = artist_picture(media.session, str(media.id), str(getattr(media, "name", ""))) or cover
    quality: list[str] = getattr(media, "media_metadata_tags", None) or []
    audio_quality: Any = getattr(media, "audio_quality", "")
    quality_label: str = (
        "Hi-Res"
        if "HIRES_LOSSLESS" in quality
        else (
            "Lossless"
            if "LOSSLESS" in quality
            else {"HI_RES_LOSSLESS": "Hi-Res", "LOSSLESS": "Lossless", "HIGH": "High", "LOW": "Low"}.get(
                audio_quality if isinstance(audio_quality, str) else "", ""
            )
        )
    )
    release_date: Any = getattr(media, "release_date", None)
    return {
        "id": str(media.id),
        "kind": kind,
        "title": getattr(media, "name", None) or getattr(media, "title", "Untitled"),
        "artist": getattr(artist, "name", "") or ("TIDAL" if kind == "playlist" else ""),
        "artist_id": str(artist_id) if isinstance(artist_id, int | str) else "",
        "cover": cover if cover.startswith("https://") else "",
        "duration": int(getattr(media, "duration", 0) or 0),
        "quality": quality_label,
        "atmos": atmos.available(media),
        "explicit": bool(getattr(media, "explicit", False)),
        "album": getattr(album, "name", ""),
        "release_date": release_date.isoformat()[:10] if isinstance(release_date, date) else "",
        "release_type": getattr(media, "type", "") if isinstance(getattr(media, "type", None), str) else "",
        "track_count": getattr(media, "num_tracks", 0) if type(getattr(media, "num_tracks", None)) is int else 0,
    }


def promotion_payload(item: PageItem) -> dict[str, Any] | None:
    """Serialize a promotion with its original artwork and a safe destination.

    Args:
        item (PageItem): TIDAL editorial promotion.

    Returns:
        dict[str, Any] | None: Display fields, or None for an unsupported destination.
    """
    kind: str = item.type.lower()
    if kind == "exturl":
        url: QtCore.QUrl = QtCore.QUrl(str(item.artifact_id))
        if url.scheme() != "https" or not (url.host() == "tidal.com" or url.host().endswith(".tidal.com")):
            return None
        kind = "external"
    elif kind == "category_pages":
        if not re.fullmatch(r"pages/[a-zA-Z0-9_-]{1,100}", str(item.artifact_id)):
            return None
        kind = "page"
    elif kind not in MEDIA_TYPES:
        return None
    return {
        "id": str(item.artifact_id),
        "kind": kind,
        "title": item.short_header or item.header,
        "artist": item.short_sub_header or "",
        "eyebrow": item.header,
        "cover": item.session.config.image_url_origin % item.image_id.replace("-", "/") if item.image_id else "",
    }


class InterfaceError(ValueError):
    """A validation error that can be displayed directly in the interface."""


def require_valid(condition: bool, message: str) -> None:
    """Raise a user-facing validation error when a condition fails.

    Args:
        condition (bool): Whether the input is valid.
        message (str): Explanation shown in the interface.

    Raises:
        InterfaceError: If validation fails.
    """
    if not condition:
        raise InterfaceError(message)


class LocalPage(QWebEnginePage):
    """Keep the privileged bridge on the bundled local page."""

    def acceptNavigationRequest(self, url: QtCore.QUrl | str, navigation_type: Any, is_main_frame: bool) -> bool:
        """Allow bundled pages; open HTTPS links in the normal browser.

        Args:
            url (QUrl): Requested URL.
            navigation_type (Any): Qt navigation type.
            is_main_frame (bool): Whether the main page is navigating.

        Returns:
            bool: Whether navigation may proceed inside the app.
        """
        url = QtCore.QUrl(url)
        if url.scheme() in ("file", "qrc", "about"):
            return True
        if is_main_frame and url.scheme() == "https":
            QtGui.QDesktopServices.openUrl(url)
        return False


PORTABLE = {
    "interface_language",
    "notify_finished",
    "minimize_to_tray",
    "auto_retries",
    "quality_audio",
    "audio_format",
    "quality_video",
    "metadata_cover_dimension",
    "lyrics_embed",
    "lyrics_file",
    "metadata_cover_embed",
    "skip_existing",
    "download_dolby_atmos",
    "downloads_concurrent_max",
    "format_track",
    "format_album",
    "format_playlist",
    "format_mix",
    "cover_album_file",
    "extract_flac",
    "download_delay",
    "video_download",
    "video_convert_mp4",
    "use_primary_album_artist",
    "symlink_to_track",
    "playlist_create",
    "mark_explicit",
    "album_track_num_pad_min",
    "format_video",
}

PRESET = PORTABLE - {"notify_finished", "minimize_to_tray", "interface_language"}


class MusicBridge(QtCore.QObject):
    """Connect the local frontend to the existing application controller."""

    navigation = QtCore.Signal(str)
    response = QtCore.Signal(str, str)
    queue_ready = QtCore.Signal(str, object)
    network_done = QtCore.Signal()

    def __init__(self, controller: MainWindow) -> None:
        """Initialize the bridge.

        Args:
            controller (MainWindow): Existing authenticated application.
        """
        super().__init__(controller)
        self._controller: MainWindow = controller
        self.queue_ready.connect(self._enqueue)
        self.account: DesktopAccount = DesktopAccount(controller)
        self._pending_network: int = 0
        self.network_done.connect(self._network_finished)
        self.journal: DownloadJournal | None = None
        self.account.finished.connect(self._start_journal)
        self.checkpoint_timer = QtCore.QTimer(self)
        self.checkpoint_timer.setSingleShot(True)
        self.checkpoint_timer.timeout.connect(self._checkpoint)
        if isinstance(getattr(controller, "tr_queue_download", None), QtWidgets.QTreeWidget):
            tree = controller.tr_queue_download
            tree.model().rowsInserted.connect(self._schedule_checkpoint)
            tree.model().rowsRemoved.connect(self._schedule_checkpoint)
            tree.itemChanged.connect(self._schedule_checkpoint)
            controller.checkpoint_queue = self._checkpoint

    def _schedule_checkpoint(self, *_args: Any) -> None:
        if self.journal and not self.checkpoint_timer.isActive():
            self.checkpoint_timer.start(100)

    def _start_journal(self, success: bool, _error: str) -> None:
        """Restore media references only after authentication for the same user."""
        controller = self._controller
        user_id = getattr(controller.tidal.session.user, "id", None)
        if not success or not user_id or self.journal:
            return
        self.journal = DownloadJournal(Path(path_config_base()), str(user_id))
        controller.dl.journal = self.journal
        rows, paused = self.journal.restore()
        if paused and rows:
            controller.pb_queue_download_pause()
        for row in rows:
            item = QtWidgets.QTreeWidgetItem(
                [QueueDownloadStatus.Waiting, "", row["title"], row["type"], row["audio"], row["video"]]
            )
            item.setData(1, QtCore.Qt.ItemDataRole.UserRole, row)
            controller.tr_queue_download.addTopLevelItem(item)

    def _checkpoint(self) -> None:
        """Save pending rows in the order shown, including interrupted collections."""
        if not self.journal:
            return
        controller = self._controller
        tree = controller.tr_queue_download
        rows = []
        for index in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(index)
            if not item or item.text(0) not in (QueueDownloadStatus.Waiting, QueueDownloadStatus.Downloading):
                continue
            media = item.data(1, QtCore.Qt.ItemDataRole.UserRole)
            if isinstance(media, dict):
                rows.append(media)
            else:
                kind = next((key for key, cls in MEDIA_TYPES.items() if isinstance(media, cls)), None)
                if kind:
                    rows.append(
                        {
                            "kind": kind,
                            "missing": getattr(media, "tdm_missing_ids", None)
                            if isinstance(getattr(media, "tdm_missing_ids", None), list)
                            else None,
                            "id": str(media.id),
                            "title": item.text(2),
                            "type": item.text(3),
                            "audio": item.text(4),
                            "video": item.text(5),
                        }
                    )
        self.journal.save(rows, not controller.dl.event_run.is_set())

    def _reply(self, request_id: str, result: Any = None, error: str = "") -> None:
        """Emit a JSON response.

        Args:
            request_id (str): Frontend request identifier.
            result (Any): Serializable result.
            error (str): User-facing failure message.
        """
        self.response.emit(request_id, json.dumps({"result": result, "error": error}))

    @QtCore.Slot(str, str, str)
    def request(self, request_id: str, action: str, raw_payload: str) -> None:
        """Dispatch an allowlisted command from the local UI.

        Args:
            request_id (str): Frontend request identifier.
            action (str): Supported command name.
            raw_payload (str): JSON object with command arguments.
        """
        try:
            payload: dict[str, Any] = json.loads(raw_payload)
            require_valid(isinstance(payload, dict), "Expected an object")
            if action == "check_update":
                self._controller.thread_it(self._update_request, request_id)
            elif action in ("search", "library", "home", "guest_home", "explore", "detail", "enqueue"):
                require_valid(
                    action in ("guest_home", "explore") or self.account.logged_in,
                    "Sign in to TIDAL to browse and download music.",
                )
                self._pending_network += 1
                self._controller.thread_it(self._network_request, request_id, action, payload)
            else:
                self._reply(request_id, self._local_request(action, payload))
        except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as error:
            logger_gui.exception(f"Desktop interface request failed: {action}")
            self._reply(request_id, error=str(error))

    def _update_request(self, request_id: str) -> None:
        """Check public releases on a worker thread and report the result."""
        try:
            self._reply(request_id, check_update())
        except (requests.RequestException, ValueError, TypeError, KeyError) as error:
            logger_gui.warning(f"Update check failed: {error}")
            self._reply(request_id, error="Unable to check for updates. Please try again later.")

    def _resolve_queue(self, payload: dict[str, Any]) -> list[Any]:
        """Keep missing-only requests attached to their original collection."""
        selections: list[dict[str, Any]] = payload.get("items", [])
        require_valid(isinstance(selections, list) and 1 <= len(selections) <= 100, "Select between 1 and 100 items.")
        loaded: list[Any] = [self._resolve(item) for item in selections]
        if "missing" in payload:
            ids = payload["missing"]
            require_valid(
                len(loaded) == 1
                and isinstance(loaded[0], (Album, Playlist, Mix))
                and isinstance(ids, list)
                and 0 < len(ids) <= 10000
                and all(isinstance(key, str) and key.isdigit() for key in ids),
                "Invalid music item.",
            )
            vars(loaded[0])["tdm_missing_ids"] = ids
        return loaded

    @staticmethod
    def _search_catalog(session: Any, payload: dict[str, Any]) -> list[dict[str, Any]]:
        """Search the catalog while preserving the provider's result order."""
        query = str(payload.get("query", "")).strip()[:300]
        if not query:
            return []
        found = session.search(query, models=[Track, Video, Album, Artist, Playlist], limit=30)
        return [
            media_payload(item)
            for key in ("tracks", "videos", "albums", "artists", "playlists")
            for item in found.get(key, [])
        ]

    def _network_request(self, request_id: str, action: str, payload: dict[str, Any]) -> None:
        """Run TIDAL operations off the GUI thread.

        Args:
            request_id (str): Frontend request identifier.
            action (str): API operation.
            payload (dict[str, Any]): Validated request object.
        """
        try:
            session: Any = self._controller.tidal.session
            result: Any
            if action == "search":
                result = self._search_catalog(session, payload)
            elif action == "explore":
                result = self._explore(str(payload.get("path", "pages/explore")))
            elif action == "guest_home":
                result = self._guest_home()
            elif action == "home":
                result = self._home()
            elif action == "library":
                favorites: Any = session.user.favorites
                result = {
                    "albums": [media_payload(item) for item in favorites.albums(limit=50)],
                    "playlists": [media_payload(item) for item in session.user.playlists()[:50]],
                }
            elif action == "detail":
                result = self._detail(payload)
            else:
                loaded = self._resolve_queue(payload)
                self.queue_ready.emit(request_id, loaded)
                return
            self._reply(request_id, result)
        except ObjectNotFound:
            self._reply(request_id, error="TIDAL could not find this version. Search again or choose another release.")
        except TooManyRequests:
            logger_gui.exception(f"TIDAL rate limit while loading {action}.")
            self._reply(request_id, error="TIDAL is receiving too many requests. Please wait and try again.")
        except Exception as error:
            # tidalapi raises several provider-specific exceptions at this boundary.
            logger_gui.exception(f"TIDAL desktop request failed: {action}")
            self._reply(request_id, error=f"Could not load this from TIDAL: {error}")
        finally:
            self.network_done.emit()

    @QtCore.Slot()
    def _network_finished(self) -> None:
        """Mark a finished API request on the GUI thread."""
        self._pending_network = max(0, self._pending_network - 1)

    def _account_request(self, action: str) -> dict[str, Any]:
        """Handle explicit account controls.

        Args:
            action (str): Account state, login, or logout operation.

        Returns:
            dict[str, Any]: Display-only account state.

        Raises:
            InterfaceError: If signing out would interrupt current work.
        """
        if action == "login":
            self.account.login()
        elif action == "open_login_link":
            self.account.open_link()
        elif action == "complete_login":
            self.account.verify()
        elif action == "cancel_login":
            self.account.cancel()
        elif action == "logout":
            require_valid(
                self._pending_network == 0, "Wait for the current TIDAL request to finish before signing out."
            )
            require_valid(self.account.logout(), "Finish or remove queued downloads before signing out.")
            self.journal = None
            self._controller.dl.journal = None
        return self.account.snapshot()

    def _home(self) -> dict[str, Any]:
        """Load actual TIDAL home recommendations with a legacy endpoint fallback.

        Returns:
            dict[str, Any]: Recommendation sections and a partial-data notice.
        """
        session: Any = self._controller.tidal.session
        for legacy in (False, True):
            try:
                page: Any = session.home(use_legacy_endpoint=legacy)
                sections: list[dict[str, Any]] = self._home_sections(page)
                if sections:
                    return {"sections": sections, "notice": ""}
            except TooManyRequests:
                raise
            except Exception:
                logger_gui.exception(f"Could not load the TIDAL home feed (legacy={legacy}).")
        return {
            "sections": [],
            "notice": (
                "TIDAL recommendations are unavailable right now. Search and your collection are still available."
            ),
        }

    @staticmethod
    def _home_sections(page: Any) -> list[dict[str, Any]]:
        """Serialize supported rows from a TIDAL home feed.

        Args:
            page (Any): Parsed public or personalized TIDAL page.

        Returns:
            list[dict[str, Any]]: Displayable media rows.
        """
        sections: list[dict[str, Any]] = []
        for category in (page.categories or [])[:20]:
            items: Any = getattr(category, "items", None) or []
            if not isinstance(items, list | tuple):
                continue
            supported: list[Any] = [item for item in items if isinstance(item, (*MEDIA_TYPES.values(), MixV2))]
            if supported:
                sections.append(
                    {
                        "title": getattr(category, "title", None) or "Discover",
                        "items": [media_payload(item) for item in supported[:12]],
                    }
                )
        return sections

    def _public_page(self, path: str) -> Any:
        """Read a public editorial page using an isolated client.

        Args:
            path (str): Validated TIDAL pages path on the fixed API host.

        Returns:
            Any: Parsed public TIDAL page.

        Raises:
            InterfaceError: If the page path is invalid.
            requests.RequestException: If the provider request fails.
        """
        require_valid(bool(re.fullmatch(r"pages/[a-zA-Z0-9_-]{1,100}", path)), "Invalid Explore page.")
        guest: Session = Session()
        try:
            retry: Retry = Retry(total=2, backoff_factor=0.5, status_forcelist=(502, 503, 504))
            with requests.Session() as client:
                client.mount("https://", HTTPAdapter(max_retries=retry))
                with client.get(
                    guest.config.api_v1_location + path,
                    params={"countryCode": "US", "deviceType": "BROWSER"},
                    headers={"X-Tidal-Token": guest.config.client_id},
                    timeout=REQUESTS_TIMEOUT_SEC,
                ) as response:
                    response.raise_for_status()
                    return guest.page.parse(response.json())
        finally:
            guest.request_session.close()

    def _guest_home(self) -> dict[str, Any]:
        """Load public Home without saved account recommendations.

        Returns:
            dict[str, Any]: Public editorial rows and a notice on failure.
        """
        try:
            sections: list[dict[str, Any]] = self._home_sections(self._public_page("pages/home"))
            if sections:
                return {"sections": sections, "notice": "", "public": True}
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            logger_gui.exception("Could not load the public TIDAL home feed.")
        return {
            "sections": [],
            "notice": "TIDAL's public home is temporarily unavailable. Please try again.",
            "public": True,
        }

    def _explore(self, path: str) -> dict[str, Any]:
        """Load live Explore categories and navigable genre, mood, or decade links.

        Args:
            path (str): Public TIDAL page to display.

        Returns:
            dict[str, Any]: Editorial media rows and category links.
        """
        require_valid(bool(re.fullmatch(r"pages/[a-zA-Z0-9_-]{1,100}", path)), "Invalid Explore page.")
        page: Any = (
            self._controller.tidal.session.page.get(path)
            if getattr(getattr(self, "account", None), "logged_in", False)
            else self._public_page(path)
        )
        sections: list[dict[str, Any]] = self._home_sections(page)
        for category in page.categories or []:
            promotions: list[dict[str, Any]] = [
                promotion
                for item in getattr(category, "items", None) or []
                if isinstance(item, PageItem) and (promotion := promotion_payload(item)) is not None
            ]
            if promotions:
                sections.insert(0, {"title": category.title or "Featured", "items": promotions, "featured": True})
            links: list[dict[str, Any]] = [
                {"id": item.api_path, "kind": "page", "title": item.title, "artist": "", "cover": ""}
                for item in getattr(category, "items", None) or []
                if isinstance(item, PageLink) and re.fullmatch(r"pages/[a-zA-Z0-9_-]{1,100}", item.api_path)
            ]
            if links:
                sections.append({"title": category.title or "More to explore", "items": links})
        return {"title": page.title or "Explore", "sections": sections, "notice": ""}

    def _artist_detail(self, artist: Any, section: str = "", offset: int = 0) -> dict[str, Any]:
        """Load artist sections from TIDAL's own artist page in display order.

        Args:
            artist (Any): Resolved artist object.
            section (str): Optional section to expand using the provider View all endpoint.
            offset (int): Pagination offset for expanded items.

        Returns:
            dict[str, Any]: Artist header, biography, and grouped media.
        """
        page: Any = self._controller.tidal.session.page.get("pages/artist", params={"artistId": artist.id})
        if section:
            return self._artist_section(artist, page, section, offset)
        groups: dict[str, list[dict[str, Any]]] = {}
        more: dict[str, bool] = {}
        biography: str = ""
        for category in page.categories or []:
            title: str = getattr(category, "title", "") or ""
            values: Any = getattr(category, "items", None) or []
            if not isinstance(values, list | tuple):
                continue
            if not title:
                for value in values:
                    biography = getattr(value, "bio", "") or biography
                continue
            title = "Albums" if title == "Featured Albums" else title
            more[title] = bool(getattr(category, "_more", None))
            groups[title] = [
                media_payload(value) for value in values[:100] if isinstance(value, (*MEDIA_TYPES.values(), MixV2))
            ]
        order: tuple[str, ...] = (
            "Top Tracks",
            "Albums",
            "EP & Singles",
            "Compilations",
            "Playlists",
            "Videos",
            "Fans Also Like",
            "Credits",
            "Appears On",
            "Influencers",
        )
        sections: list[dict[str, Any]] = [
            {"title": title, "items": groups[title], "has_more": more.get(title, False)}
            for title in order
            if groups.get(title)
        ]
        if isinstance(biography, dict):
            biography = biography.get("text", "")
        if not isinstance(biography, str):
            biography = ""
        return {
            "media": media_payload(artist),
            "sections": sections,
            "items": [item for group in sections for item in group["items"]],
            "bio": unescape(re.sub(r"<[^>]+>", " ", biography)),
            "limited": False,
        }

    def _artist_catalog(self, artist: Any) -> dict[str, Any]:
        """Fetch a combined release table without merging distinct clean/explicit editions.

        Args:
            artist (Any): Resolved artist whose release lists are paginated.

        Returns:
            dict[str, Any]: Unique releases with their dates, counts, and source quality.
        """
        releases: dict[str, dict[str, Any]] = {}
        limited: bool = False
        for method, label in (
            (artist.get_albums, "Album"),
            (artist.get_ep_singles, "EP / Single"),
        ):
            offset: int = 0
            while offset < 10000:
                batch: list[Any] = method(limit=100, offset=offset)
                for album in batch:
                    if str(getattr(getattr(album, "artist", None), "id", "")) != str(artist.id):
                        continue
                    item: dict[str, Any] = media_payload(album)
                    item["release_group"] = label
                    releases.setdefault(item["id"], item)
                if len(batch) < 100:
                    break
                offset += len(batch)
            else:
                limited = True
        items: list[dict[str, Any]] = sorted(releases.values(), key=lambda value: value["release_date"], reverse=True)
        return {"media": media_payload(artist), "items": items, "sections": [], "catalog": True, "limited": limited}

    def _artist_section(self, artist: Any, page: Any, title: str, offset: int) -> dict[str, Any]:
        """Fetch an expanded artist section and its next page from provider-owned paths.

        Args:
            artist (Any): Resolved artist.
            page (Any): Root artist page supplying the View all link.
            title (str): Existing section title to expand.
            offset (int): Number of entries already displayed.

        Returns:
            dict[str, Any]: Expanded artist section and paging state.

        Raises:
            InterfaceError: If the section or provider path is invalid.
        """
        category: Any = next(
            (
                value
                for value in page.categories or []
                if ("Albums" if getattr(value, "title", "") == "Featured Albums" else getattr(value, "title", ""))
                == title
            ),
            None,
        )
        require_valid(category is not None, "This artist section is unavailable.")
        more: Any = getattr(category, "_more", None)
        session: Any = self._controller.tidal.session
        values: list[Any] = list(getattr(category, "items", None) or [])
        total: int = len(values)
        if more:
            require_valid(
                isinstance(more.api_path, str)
                and more.api_path.startswith("pages/")
                and ":" not in more.api_path
                and ".." not in more.api_path,
                "Invalid artist section path.",
            )
            with session.request.request("GET", more.api_path, params={"deviceType": "BROWSER"}) as response:
                raw: dict[str, Any] = response.json()
            modules: list[dict[str, Any]] = [
                module for row in raw.get("rows", []) for module in row.get("modules", []) if "pagedList" in module
            ]
            values = []
            total = 0
            for module in modules:
                paged: dict[str, Any] = module["pagedList"]
                data_path: Any = paged.get("dataApiPath")
                if data_path:
                    require_valid(
                        isinstance(data_path, str)
                        and data_path.startswith("pages/")
                        and ":" not in data_path
                        and ".." not in data_path,
                        "Invalid artist paging path.",
                    )
                    with session.request.request(
                        "GET",
                        data_path,
                        params={"deviceType": "BROWSER", "locale": "en_US", "limit": 50, "offset": offset},
                    ) as response:
                        paged = response.json()
                    module = {**module, "pagedList": paged}
                elif offset:
                    module = {**module, "pagedList": {**paged, "items": paged.get("items", [])[offset : offset + 100]}}
                parsed: Any = session.page.page_category.parse(module)
                values.extend(getattr(parsed, "items", None) or [])
                total += int(paged.get("totalNumberOfItems", len(paged.get("items", []))))
        elif offset:
            values = values[offset : offset + 100]
        items: list[dict[str, Any]] = [
            media_payload(value) for value in values[:100] if isinstance(value, (*MEDIA_TYPES.values(), MixV2))
        ]
        next_offset: int = offset + len(items)
        return {
            "media": media_payload(artist),
            "items": items,
            "limited": False,
            "sections": [
                {
                    "title": title,
                    "items": items,
                    "has_more": bool(items) and next_offset < total,
                    "next_offset": next_offset,
                }
            ],
        }

    def _detail(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Load an album, playlist, artist, or track for display.

        Args:
            payload (dict[str, Any]): Media kind and identifier.

        Returns:
            dict[str, Any]: Header and all available tracks, fetched in provider-sized pages.
        """
        media: Any = self._resolve(payload)
        if isinstance(media, Artist):
            if payload.get("view") == "catalog":
                return self._artist_catalog(media)
            section: str = str(payload.get("section", ""))
            offset: Any = payload.get("offset", 0)
            require_valid(type(offset) is int and 0 <= offset <= 10000, "Invalid page offset.")
            return self._artist_detail(media, section, offset)
        if isinstance(media, Album | Playlist):
            children: list[Any] = []
            track_offset: int = 0
            while True:
                batch: list[Any] = media.tracks(limit=100, offset=track_offset)
                children.extend(batch)
                track_offset += len(batch)
                if len(batch) < 100:
                    break
        elif isinstance(media, Mix):
            children = media.items()
        else:
            children = [media]
        items: list[dict[str, Any]] = [media_payload(item) for item in children]
        if payload.get("inspect") and self.journal:
            inspect_tracks(self._controller.dl, self.journal, media, children, items, payload.get("deep") is True)
        header: dict[str, Any] = media_payload(media)
        if isinstance(media, Album | Playlist | Mix):
            config = self._controller.settings.data
            header["space"] = estimate_space(
                Path(config.download_base_path).expanduser(),
                items,
                str(config.quality_audio),
                config.audio_format == AudioFormat.ALAC,
            )
            header["track_count"] = len(items)
            header["duration"] = sum(item["duration"] for item in items)
        return {"media": header, "items": items, "limited": False}

    def _resolve(self, payload: dict[str, Any]) -> Any:
        """Load a supported media object.

        Args:
            payload (dict[str, Any]): Media kind and identifier.

        Returns:
            Any: Loaded media.

        Raises:
            ValueError: If the requested kind or identifier is invalid.
        """
        kind: str = str(payload.get("kind", ""))
        media_id: str = str(payload.get("id", ""))
        require_valid(kind in MEDIA_TYPES and bool(media_id) and len(media_id) <= 100, "Invalid music item.")
        tidal = self._controller.tidal
        with getattr(tidal, "stream_lock", nullcontext()):
            return getattr(tidal.session, kind)(media_id)

    @QtCore.Slot(str, object)
    def _enqueue(self, request_id: str, items: list[Any]) -> None:
        """Update the existing Qt queue on the GUI thread.

        Args:
            request_id (str): Frontend request identifier.
            items (list[Any]): Loaded media objects.
        """
        count: int = 0
        for item in items:
            model: Any = self._controller.media_to_queue_download_model(item)
            if model:
                self._controller.queue_download_media(model)
                count += 1
        self._reply(request_id, {"added": count})

    def _report(self) -> bool:
        """Save anonymized queue counters atomically."""
        controller = self._controller
        filename = QtWidgets.QFileDialog.getSaveFileName(controller, "TDM", "TDM-diagnostics.json", "JSON (*.json)")[0]
        if not filename:
            return False
        data = json.dumps(diagnostics(self._queue_snapshot()), indent=2).encode()
        output = QtCore.QSaveFile(filename)
        if (
            not output.open(QtCore.QIODevice.OpenModeFlag.WriteOnly)
            or output.write(data) != len(data)
            or not output.commit()
        ):
            raise OSError(output.errorString())
        return True

    def _open_folder(self, payload: dict[str, Any]) -> bool:
        """Accept only an existing receipt or queue item as a folder reference."""
        controller = self._controller
        folder = None
        if self.journal and type(payload.get("receipt")) is int:
            folder = self.journal.folder(payload["receipt"])
        elif self.journal:
            tree = controller.tr_queue_download
            for index in range(tree.topLevelItemCount()):
                item = tree.topLevelItem(index)
                if item and str(id(item)) == payload.get("id"):
                    folder = item.data(5, QtCore.Qt.ItemDataRole.UserRole)
                    break
        require_valid(isinstance(folder, Path) and folder.is_dir(), "Folder unavailable")
        return QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(folder)))

    def _options(self, action: str, payload: dict[str, Any]) -> Any:
        """Dispatch saved searches, presets and settings."""
        controller = self._controller
        if action == "recent_searches":
            return (
                self.journal.searches(payload.get("operation", ""), str(payload.get("term", "")))
                if self.journal
                else []
            )
        if action in ("export_preferences", "import_preferences", "presets"):
            return self._preferences(action, payload)
        if action == "settings_help":
            return vars(HelpSettings())
        if action == "settings":
            return json.loads(cast(Any, controller.settings.data).to_json())
        if action == "save_settings":
            return self._save_settings(payload)
        if action == "choose_folder":
            return QtWidgets.QFileDialog.getExistingDirectory(controller, "Download folder")
        if action == "choose_ffmpeg":
            return QtWidgets.QFileDialog.getOpenFileName(controller, "FFmpeg executable")[0]
        require_valid(False, "Unsupported interface action.")

    def _local_request(self, action: str, payload: dict[str, Any]) -> Any:
        """Handle settings and Qt queue operations on the GUI thread.

        Args:
            action (str): Local operation.
            payload (dict[str, Any]): Operation arguments.

        Returns:
            Any: Serializable response.

        Raises:
            ValueError: For unsupported commands or invalid settings.
        """
        controller: MainWindow = self._controller
        if action in ("account", "login", "logout", "open_login_link", "complete_login", "cancel_login"):
            return self._account_request(action)
        if action == "diagnostics":
            return self._report()
        if action == "history":
            if not self.journal:
                return []
            offset = payload.get("offset", 0)
            require_valid(type(offset) is int and 0 <= offset <= 10000000, "Invalid page offset.")
            return self.journal.history(str(payload.get("query", ""))[:256], offset)
        if action == "open_folder":
            return self._open_folder(payload)
        callbacks: dict[str, Callable[[], Any]] = {
            "resolve_link": lambda: self._shared_reference(payload),
            "advanced_settings": lambda: self.navigation.emit("settings"),
            "toggle_queue": controller.on_pb_queue_download_toggle,
            "clear_finished": controller.on_queue_download_clear_finished,
        }
        if action in callbacks:
            result: Any = callbacks[action]()
            if action == "toggle_queue":
                self._checkpoint()
            return result if action == "resolve_link" else True
        if action == "queue":
            return self._queue_snapshot()
        if action in ("cancel", "retry_download", "retry_download_track", "move_download_earlier"):
            return self._queue_item_action(action, str(payload.get("id", "")), payload.get("position"))
        return self._options(action, payload)

    @staticmethod
    def _shared_reference(payload: dict[str, Any]) -> dict[str, str] | None:
        """Validate pasted share content before extracting a TIDAL destination.

        Args:
            payload (dict[str, Any]): Raw pasted text.

        Returns:
            dict[str, str] | None: Media destination, or ordinary search text.

        Raises:
            InterfaceError: If pasted content exceeds the supported size.
        """
        text: Any = payload.get("text", "")
        require_valid(isinstance(text, str) and len(text) <= 20000, "Paste a single TIDAL share link or embed HTML.")
        return tidal_reference(text)

    def _retry_item(self, item: QtWidgets.QTreeWidgetItem, action: str, position: Any) -> bool:
        """Only resubmit failed track positions."""
        tracks: list[dict[str, str]] = item.data(2, QtCore.Qt.ItemDataRole.UserRole) or []
        failed = frozenset(index for index, track in enumerate(tracks) if track["status"] == QueueDownloadStatus.Failed)
        if action == "retry_download_track":
            if type(position) is not int or position not in failed:
                return False
            failed = frozenset({position})
        item.setData(3, QtCore.Qt.ItemDataRole.UserRole, failed or None)
        for retry_position in failed:
            tracks[retry_position].pop("error", None)
            tracks[retry_position]["status"] = QueueDownloadStatus.Waiting
        item.setData(2, QtCore.Qt.ItemDataRole.UserRole, tracks)
        self._controller.on_queue_download_retry_items([item])
        return True

    def _queue_item_action(self, action: str, item_id: str, position: Any = None) -> bool:
        """Apply a queue command to a matching row on the GUI thread.

        Args:
            action (str): Queue command.
            item_id (str): UI queue identifier.

        Returns:
            bool: Whether the command was applied.
        """
        controller: MainWindow = self._controller
        tree: QtWidgets.QTreeWidget = controller.tr_queue_download
        previous_waiting: int | None = None
        for index in range(tree.topLevelItemCount()):
            item: QtWidgets.QTreeWidgetItem | None = tree.topLevelItem(index)
            if item is None:
                continue
            waiting: bool = item.text(0) == QueueDownloadStatus.Waiting
            if str(id(item)) == item_id:
                if action == "cancel":
                    controller.on_queue_download_remove_items([item])
                    return True
                if action in ("retry_download", "retry_download_track") and item.text(0) == QueueDownloadStatus.Failed:
                    return self._retry_item(item, action, position)
                if action == "move_download_earlier" and waiting and previous_waiting is not None:
                    moved: QtWidgets.QTreeWidgetItem | None = tree.takeTopLevelItem(index)
                    if moved is not None:
                        tree.insertTopLevelItem(previous_waiting, moved)
                        return True
                return False
            if waiting:
                previous_waiting = index
        return False

    def _queue_snapshot(self) -> dict[str, Any]:
        """Read the real Qt download queue without touching worker-thread widgets.

        Returns:
            dict[str, Any]: Queue rows, current progress, and paused state.
        """
        controller: MainWindow = self._controller
        tree: QtWidgets.QTreeWidget = controller.tr_queue_download
        rows: list[dict[str, Any]] = []
        for index in range(tree.topLevelItemCount()):
            item: QtWidgets.QTreeWidgetItem | None = tree.topLevelItem(index)
            if item is None:
                continue
            rows.append(
                {
                    "id": str(id(item)),
                    "status": item.text(0),
                    "folder": bool(item.data(5, QtCore.Qt.ItemDataRole.UserRole)),
                    "error": item.data(0, QtCore.Qt.ItemDataRole.UserRole) or "",
                    "tracks": item.data(2, QtCore.Qt.ItemDataRole.UserRole) or [],
                    "title": item.text(2),
                    "kind": item.text(3),
                    "actual": item.data(0, QtCore.Qt.ItemDataRole.UserRole + 1) or "",
                    "quality": item.text(5) if item.text(3) == "Video" else item.text(4),
                }
            )
        return {
            "items": rows,
            "metrics": self.journal.metrics() if self.journal and controller.active_downloads else {},
            "progress": controller.pb_item.value(),
            "current": controller.pb_item.format(),
            "offline": bool(self.journal and self.journal.connection.offline.is_set()),
            "paused": not controller.dl.event_run.is_set(),
        }

    @staticmethod
    def _presets(payload: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        """Read or update a named snapshot of saved download options."""
        store = QtCore.QSettings(str(Path(path_config_base()) / "presets.ini"), QtCore.QSettings.Format.IniFormat)
        presets = json.loads(str(store.value("downloads", "{}")))
        name = str(payload.get("name", "")).strip()
        if name:
            require_valid(len(name) <= 60, "Invalid preset name")
            if payload.get("delete"):
                presets.pop(name, None)
            else:
                presets[name] = {key: current[key] for key in PRESET}
            store.setValue("downloads", json.dumps(presets))
            store.sync()
            require_valid(store.status() == QtCore.QSettings.Status.NoError, "Cannot save preset")
        return [
            {"name": key, "values": {k: v for k, v in values.items() if k in PRESET}} for key, values in presets.items()
        ]

    def _preferences(self, action: str, payload: dict[str, Any]) -> Any:
        """Use a portable allowlist and keep named presets local to this desktop."""
        controller = self._controller
        current = json.loads(cast(Any, controller.settings.data).to_json())
        if action == "presets":
            return self._presets(payload, current)
        if action == "export_preferences":
            filename = QtWidgets.QFileDialog.getSaveFileName(controller, "TDM", "TDM.json", "JSON (*.json)")[0]
            if not filename:
                return False
            data = json.dumps(
                {"tdm": 1, "preferences": {key: current[key] for key in sorted(PORTABLE)}}, indent=2
            ).encode()
            output = QtCore.QSaveFile(filename)
            if (
                not output.open(QtCore.QIODevice.OpenModeFlag.WriteOnly)
                or output.write(data) != len(data)
                or not output.commit()
            ):
                raise OSError(output.errorString())
            return True
        filename = QtWidgets.QFileDialog.getOpenFileName(controller, "TDM", "", "JSON (*.json)")[0]
        if not filename:
            return False
        require_valid(Path(filename).stat().st_size <= 131072, "Invalid backup")
        data = json.loads(Path(filename).read_text(encoding="utf-8"))
        require_valid(isinstance(data, dict) and data.get("tdm") == 1, "Invalid backup")
        values = data.get("preferences")
        if not isinstance(values, dict) or not values or not set(values) <= PORTABLE:
            message = "Invalid backup"
            raise InterfaceError(message)
        for key, value in values.items():
            if key.startswith("format_"):
                require_valid(isinstance(value, str) and not re.search(r"(^[/~]|:|\\|[.][.])", value), "Invalid backup")
        return self._save_settings(values)

    def _save_settings(self, payload: dict[str, Any]) -> bool:
        """Validate and persist editable settings.

        Args:
            payload (dict[str, Any]): Changed configuration values.

        Returns:
            bool: True after successful persistence.

        Raises:
            InterfaceError: If configuration is invalid or downloads are active.
        """
        controller: MainWindow = self._controller
        require_valid(not controller.active_downloads, "Wait until active downloads finish before saving settings.")
        current: dict[str, Any] = json.loads(cast(Any, controller.settings.data).to_json())
        allowed = PORTABLE | {"download_base_path", "path_binary_ffmpeg"}
        require_valid(not (set(payload) - allowed), "Unknown setting.")
        for key, value in payload.items():
            require_valid(type(value) is type(current[key]), f"Invalid value for {key}.")
        current.update(payload)
        require_valid(
            current["interface_language"] in ("en", "th", "ja", "zh-CN", "es"), "Unsupported interface language."
        )
        Quality(current["quality_audio"])
        AudioFormat(current["audio_format"])
        QualityVideo(current["quality_video"])
        CoverDimensions(current["metadata_cover_dimension"])
        require_valid(0 <= current["auto_retries"] <= 5, "Retries must be between 0 and 5")
        require_valid(1 <= current["downloads_concurrent_max"] <= 20, "Concurrent downloads must be between 1 and 20.")
        require_valid(0 <= current["album_track_num_pad_min"] <= 99, "Track number padding must be between 0 and 99.")
        require_valid(bool(current["download_base_path"].strip()), "Choose a download folder.")
        current["path_binary_ffmpeg"] = resolve_ffmpeg(current["path_binary_ffmpeg"])
        require_valid(
            current["audio_format"] != AudioFormat.ALAC or bool(current["path_binary_ffmpeg"].strip()),
            "Choose the FFmpeg executable for Apple Lossless output.",
        )
        controller.settings.data = cast(Any, ModelSettings).from_json(json.dumps(current))
        controller.settings.save()
        controller.apply_settings(controller.settings)
        controller.dl.path_base = current["download_base_path"]
        controller.dl.skip_existing = current["skip_existing"]
        controller.tidal.settings_apply()
        if isinstance(getattr(controller, "tray", None), DesktopTray):
            cast(DesktopTray, controller.tray).refresh()
        return True


class DesktopTray(QtWidgets.QSystemTrayIcon):
    """Offer opt-in background operation with live queue information."""

    def __init__(self, window: MainWindow) -> None:
        super().__init__(window.windowIcon(), window)
        self.window = window
        self.setToolTip("TDM Downloader")
        self.menu = QtWidgets.QMenu(window)
        self.summary = self.menu.addAction("")
        self.summary.setEnabled(False)
        self.lines = [self.menu.addAction("") for _ in range(5)]
        for line in self.lines:
            line.setEnabled(False)
            line.setVisible(False)
        self.menu.addSeparator()
        self.restore_action = self.menu.addAction("TDM Downloader")
        self.restore_action.triggered.connect(self.restore)
        self.setContextMenu(self.menu)
        self.activated.connect(self.activate_window)
        self.messageClicked.connect(self.restore)
        self.quit_action = self.menu.addAction("Quit")
        self.quit_action.triggered.connect(QtCore.QCoreApplication.quit)
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.update_queue)
        self.menu.aboutToShow.connect(self.update_queue)
        # A global PySide filter can crash while wrapping WebEngine focus objects.
        window.installEventFilter(self)
        window.s_queue_download_item_finished.connect(self.notify)
        self.refresh()

    def refresh(self) -> None:
        """Only show an icon when a tray feature is in use."""
        settings = self.window.settings.data
        self.setVisible(self.isSystemTrayAvailable() and (settings.minimize_to_tray or settings.notify_finished))

        if self.isVisible() and settings.minimize_to_tray:
            self.timer.start(1000)
        else:
            self.timer.stop()
            self.setToolTip("TDM Downloader")

    def update_queue(self) -> None:
        """Show current transfers and the next waiting entries without scanning finished tracks."""
        w = self.window
        ready, paused, offline, waiting, quit_text = {
            "th": ("พร้อม", "หยุดชั่วคราว", "ออฟไลน์", "รอคิว", "ออกจากโปรแกรม"),
            "ja": ("待機中", "一時停止", "オフライン", "順番待ち", "終了"),
            "zh-CN": ("就绪", "暂停", "离线", "排队中", "退出"),
            "es": ("Listo", "En pausa", "Sin conexión", "En cola", "Salir"),
        }.get(w.settings.data.interface_language, ("Ready", "Paused", "Offline", "Queued", "Quit"))
        self.quit_action.setText(quit_text)
        tree = w.tr_queue_download
        active, pending = [], []
        status = QueueDownloadStatus
        for i in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(i)
            if not item:
                continue
            if item.text(0) == status.Waiting:
                pending.append(item.text(2))
            elif item.text(0) == status.Downloading:
                tracks = item.data(2, QtCore.Qt.ItemDataRole.UserRole) or []
                done = sum(t["status"] in (status.Finished, status.Skipped) for t in tracks)
                active.append(f"{done}/{len(tracks)} · {item.text(2)}" if tracks else item.text(2))
                active.extend(t["title"] for t in tracks if t["status"] == status.Downloading)
        journal = getattr(w.dl, "journal", None)
        label = f"{max(0, w.pb_item.value())}%" if active else ready
        if journal and journal.connection.offline.is_set():
            label = offline
        elif not w.dl.event_run.is_set():
            label = paused
        if pending:
            label += f" · {waiting} {len(pending)}"
        self.summary.setText(label)
        rows = active + [f"{waiting} · {name}" for name in pending[:5]]
        self.setToolTip("\n".join(["TDM Downloader · " + label, *rows[:2]]))
        for index, line in enumerate(self.lines):
            line.setVisible(index < len(rows))
            if index < len(rows):
                line.setText(rows[index][:80].replace("&", "&&"))

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        """Keep the queue running on close but allow explicit application quits."""
        if (
            watched is self.window
            and event.type() == QtCore.QEvent.Type.Close
            and not getattr(QtWidgets.QApplication.instance(), "quitting", False)
            and not self.window.shutdown
            and self.window.settings.data.minimize_to_tray
            and self.isVisible()
            and self.isSystemTrayAvailable()
            and not self.icon().isNull()
        ):
            event.ignore()
            self.window.hide()
            return True
        if watched is self.window and event.type() == QtCore.QEvent.Type.WindowStateChange:
            QtCore.QTimer.singleShot(0, self.hide_minimized)
        return False

    def hide_minimized(self) -> None:
        """Always leave a way back into the application."""
        if (
            self.window.isMinimized()
            and self.window.settings.data.minimize_to_tray
            and self.isVisible()
            and self.isSystemTrayAvailable()
            and not self.icon().isNull()
        ):
            self.window.hide()

    def activate_window(self, reason: QtWidgets.QSystemTrayIcon.ActivationReason) -> None:
        """Restore on primary activation or double click."""
        if reason == self.ActivationReason.DoubleClick or (
            sys.platform != "darwin" and reason == self.ActivationReason.Trigger
        ):
            self.restore()

    def restore(self) -> None:
        """Bring the downloader back to the foreground."""
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def notify(self, item: QtWidgets.QTreeWidgetItem) -> None:
        """Report successful queue items through the operating system."""
        settings = self.window.settings.data
        if settings.notify_finished and self.isVisible() and self.supportsMessages():
            title = {
                "th": "ดาวน์โหลดเสร็จแล้ว",
                "ja": "ダウンロード完了",
                "zh-CN": "下载完成",
                "es": "Descarga completada",
            }
            self.showMessage(title.get(settings.interface_language, "Download complete"), item.text(2))


def install_web_ui(controller: MainWindow) -> None:
    """Replace the visible central widget while retaining the existing controller.

    Args:
        controller (MainWindow): Authenticated application window.
    """
    if sys.platform == "darwin":
        # Qt keeps native traffic-light controls and accounts for their safe area.
        controller.setWindowFlag(QtCore.Qt.WindowType.ExpandedClientAreaHint, True)
        controller.setWindowFlag(QtCore.Qt.WindowType.NoTitleBarBackgroundHint, True)
        controller.setAttribute(QtCore.Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, False)
        palette: QtGui.QPalette = controller.palette()
        palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor("#050505"))
        palette.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor("#f4f4f4"))
        controller.setPalette(palette)
        controller.setAutoFillBackground(True)
        controller.setStyleSheet("QMainWindow { background-color: #050505; }")
    old_widget: QtWidgets.QWidget | None = controller.takeCentralWidget()
    if old_widget:
        old_widget.setParent(controller)
        old_widget.hide()
    view: QWebEngineView = QWebEngineView(controller)
    if sys.platform == "darwin":
        view.setAttribute(QtCore.Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, False)
    page: LocalPage = LocalPage(view)
    view.setPage(page)
    view.setZoomFactor(1.0)
    zoom_lock = ZoomLock(view)
    view.installEventFilter(zoom_lock)

    def lock_zoom_input(ok: bool) -> None:
        """Apply the zoom lock to Chromium's input widget after navigation."""
        view.setZoomFactor(1.0)
        proxy = view.focusProxy()
        if proxy:
            proxy.installEventFilter(zoom_lock)

    view.loadFinished.connect(lock_zoom_input)

    page.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
    channel: QWebChannel = QWebChannel(page)
    bridge: MusicBridge = MusicBridge(controller)
    channel.registerObject("music", bridge)
    controller.a_logout.triggered.disconnect(controller.on_logout)
    controller.a_logout.triggered.connect(lambda: bridge.request("menu-logout", "logout", "{}"))
    controller.a_preferences.triggered.disconnect(controller.on_preferences)
    controller.a_preferences.triggered.connect(lambda: bridge.navigation.emit("settings"))
    controller.tray = DesktopTray(controller)
    bridge.account.restore()
    page.setWebChannel(channel)
    controller.setCentralWidget(view)
    controller.setMinimumSize(1000, 700)
    controller.setWindowTitle("TDM Downloader")
    QtCore.QTimer.singleShot(200, lambda: blend_titlebar(controller))
    controller.statusBar().hide()
    view.load(QtCore.QUrl.fromLocalFile(str(Path(__file__).parent.parent / "ui" / "web" / "index.html")))
