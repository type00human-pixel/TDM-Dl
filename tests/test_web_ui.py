"""Regression coverage for the local desktop bridge."""

import json
from datetime import datetime
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from PySide6 import QtCore, QtWidgets
from tidalapi.media import Track, Video

from tdm_dl.constants import AudioFormat, QueueDownloadStatus
from tdm_dl.desktop.bridge import InterfaceError, MusicBridge, media_payload
from tdm_dl.model.cfg import Settings, Token


@pytest.fixture(scope="module")
def qt_app() -> QtWidgets.QApplication:
    """Keep a Qt application alive for the bridge tests."""
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def bridge(qt_app: QtWidgets.QApplication) -> MusicBridge:
    """Create a controller with in-memory settings and no network access."""
    controller: Any = QtCore.QObject()
    controller.settings = SimpleNamespace(data=Settings(), save=MagicMock())
    controller.active_downloads = {}
    controller.dl = SimpleNamespace(path_base="", skip_existing=False)
    controller.apply_settings = MagicMock()
    controller.tidal = SimpleNamespace(session=MagicMock(), settings_apply=MagicMock())
    controller.on_preferences = MagicMock()
    controller.on_pb_queue_download_toggle = MagicMock()
    controller.on_queue_download_clear_finished = MagicMock()
    controller.media_to_queue_download_model = MagicMock(return_value=object())
    controller.queue_download_media = MagicMock()
    return MusicBridge(controller)


def test_bridge_rejects_settings_that_change_unexposed_fields(bridge: MusicBridge) -> None:
    """Web requests cannot modify unrelated application configuration."""
    with pytest.raises(InterfaceError, match="Unknown setting"):
        bridge._save_settings({"window_x": 1})
    bridge._controller.settings.save.assert_not_called()


def test_bridge_rejects_invalid_quality_and_bool_as_number(bridge: MusicBridge) -> None:
    """Invalid quality and JSON types leave settings unchanged."""
    with pytest.raises(ValueError):
        bridge._save_settings({"quality_audio": "INVALID"})
    with pytest.raises(InterfaceError, match="Invalid value"):
        bridge._save_settings({"downloads_concurrent_max": True})
    assert bridge._controller.settings.data.audio_format == AudioFormat.ORIGINAL
    bridge._controller.settings.save.assert_not_called()


def test_bridge_saves_alac_without_reducing_source_quality(bridge: MusicBridge) -> None:
    """Source quality, output format, and download destination are applied independently."""
    assert bridge._save_settings(
        {
            "audio_format": "alac",
            "quality_audio": "HI_RES_LOSSLESS",
            "path_binary_ffmpeg": "/usr/local/bin/ffmpeg",
            "download_base_path": "~/Music",
        }
    )
    assert bridge._controller.settings.data.audio_format == AudioFormat.ALAC
    assert str(bridge._controller.settings.data.quality_audio) == "HI_RES_LOSSLESS"
    assert bridge._controller.dl.path_base == "~/Music"
    bridge._controller.settings.save.assert_called_once()


def test_bridge_does_not_change_settings_during_download(bridge: MusicBridge) -> None:
    """In-flight conversions keep a stable configuration."""
    bridge._controller.active_downloads["track"] = object()
    with pytest.raises(InterfaceError, match="active downloads"):
        bridge._save_settings({"audio_format": "alac"})


def test_bridge_reports_error_for_malformed_request(bridge: MusicBridge) -> None:
    """Malformed input produces a response rather than an unhandled Qt callback."""
    responses: list[dict[str, Any]] = []
    bridge.response.connect(lambda request_id, raw: responses.append(json.loads(raw)))
    bridge.request("1", "settings", "[]")
    assert responses[0]["error"]


def test_bridge_search_preserves_media_types_and_metadata(bridge: MusicBridge) -> None:
    """Search uses the real API and serializes metadata for the frontend."""
    media: Any = MagicMock(spec=Track)
    media.id = 123
    media.name = "A song"
    media.title = "A song"
    media.album = SimpleNamespace(
        name="An album",
        artist=SimpleNamespace(name="An artist"),
        image=lambda size: "https://resources.tidal.com/cover.jpg",
    )
    media.artist = SimpleNamespace(id=7, name="An artist")
    media.duration = 123
    media.explicit = False
    media.media_metadata_tags = ["HIRES_LOSSLESS"]
    bridge._controller.tidal.session.search.return_value = {"tracks": [media]}
    responses: list[dict[str, Any]] = []
    bridge.response.connect(lambda request_id, raw: responses.append(json.loads(raw)))
    bridge._network_request("1", "search", {"query": "song"})
    result: dict[str, Any] = responses[0]["result"][0]
    assert result["kind"] == "track"
    assert result["quality"] == "Hi-Res"
    assert result["artist"] == "An artist"
    assert result["artist_id"] == "7"
    assert result["cover"].startswith("https://")


def test_media_payload_does_not_embed_non_https_artwork() -> None:
    """Only HTTPS artwork is included in serialized media."""
    media: Any = MagicMock(spec=Track)
    media.id = 1
    media.name = "Track"
    media.duration = 30
    media.album = SimpleNamespace(name="Album", artist=None, image=lambda size: "file:///private/file")
    media.artist = None
    media.media_metadata_tags = []
    media.explicit = False
    media.audio_modes = ["DOLBY_ATMOS"]
    assert media_payload(media)["atmos"]
    assert media_payload(media)["cover"] == ""


def test_artist_artwork_uses_supported_resolution() -> None:
    """Artist pictures require 750px rather than the 640px album resolution."""
    from tidalapi.artist import Artist

    artist: Any = MagicMock(spec=Artist)
    artist.id = 42
    artist.name = "An artist"
    artist.album = None
    artist.artist = None
    artist.duration = 0
    artist.explicit = False
    artist.media_metadata_tags = []
    artist.image.return_value = "https://resources.tidal.com/artist.jpg"
    assert media_payload(artist)["cover"].endswith("artist.jpg")
    artist.image.assert_called_once_with(750)


def test_home_loads_recommendations_instead_of_saved_collection(bridge: MusicBridge) -> None:
    """An empty library does not prevent actual Home recommendations appearing."""
    from tidalapi.album import Album

    album: Any = MagicMock(spec=Album)
    album.id = 5
    album.name = "Recommended album"
    album.album = None
    album.artist = SimpleNamespace(name="Artist")
    album.duration = 120
    album.media_metadata_tags = ["LOSSLESS"]
    album.explicit = False
    album.image.return_value = "https://resources.tidal.com/album.jpg"
    bridge._controller.tidal.session.home.return_value = SimpleNamespace(
        categories=[SimpleNamespace(title="Suggested albums", items=[album])]
    )
    result: dict[str, Any] = bridge._home()
    assert result["sections"][0]["title"] == "Suggested albums"
    assert result["sections"][0]["items"][0]["title"] == "Recommended album"
    bridge._controller.tidal.session.user.favorites.albums.assert_not_called()


def test_home_tries_legacy_feed_when_new_feed_is_unsupported(bridge: MusicBridge) -> None:
    """A new unsupported server category falls back once without fabricating music."""
    bridge._controller.tidal.session.home.side_effect = [NotImplementedError(), SimpleNamespace(categories=[])]
    result: dict[str, Any] = bridge._home()
    assert result["sections"] == []
    assert result["notice"]
    assert bridge._controller.tidal.session.home.call_count == 2


def test_bridge_requires_login_for_music_requests(bridge: MusicBridge) -> None:
    """Logged-out UI requests cannot initiate account or download operations."""
    responses: list[dict[str, Any]] = []
    bridge.response.connect(lambda request_id, raw: responses.append(json.loads(raw)))
    bridge.request("1", "search", '{"query":"test"}')
    assert "Sign in" in responses[0]["error"]
    bridge._controller.tidal.session.search.assert_not_called()


def test_all_original_preferences_can_be_saved(bridge: MusicBridge) -> None:
    """The options omitted from the first web version are persisted together."""
    values: dict[str, Any] = {
        "video_download": False,
        "video_convert_mp4": False,
        "use_primary_album_artist": True,
        "symlink_to_track": True,
        "playlist_create": True,
        "mark_explicit": True,
        "album_track_num_pad_min": 3,
        "format_video": "Videos/{track_title}",
    }
    assert bridge._save_settings(values)
    for name, value in values.items():
        assert getattr(bridge._controller.settings.data, name) == value


def test_account_snapshot_never_exposes_tokens(bridge: MusicBridge) -> None:
    """Account controls only send display state to JavaScript."""
    bridge.account.logged_in = True
    bridge._controller.tidal.session.user = SimpleNamespace(first_name="Listener")
    snapshot: dict[str, Any] = bridge.account.snapshot()
    assert snapshot == {
        "logged_in": True,
        "busy": False,
        "name": "Listener",
        "error": "",
        "login_url": "",
        "expires_at": 0.0,
    }


def test_logout_is_refused_while_downloads_are_active(bridge: MusicBridge) -> None:
    """Account switching cannot interrupt an active download."""
    bridge._controller.active_downloads["track"] = object()
    bridge._controller.tidal.logout = MagicMock()
    with pytest.raises(InterfaceError, match="queued downloads"):
        bridge._account_request("logout")
    bridge._controller.tidal.logout.assert_not_called()


def test_cancelled_login_keeps_application_open(bridge: MusicBridge) -> None:
    """Cancelling sign-in leaves an actionable signed-out state."""
    bridge.account.busy = True
    link: Any = SimpleNamespace(verification_uri_complete="login.tidal.com/test", expires_in=60)
    bridge.account._show_link(link)
    assert bridge.account.snapshot()["login_url"] == "https://login.tidal.com/test"
    bridge.account.cancel()
    assert not bridge.account.snapshot()["login_url"]
    assert not bridge.account.logged_in
    assert not bridge.account.busy
    assert "cancelled" in bridge.account.error


def test_restore_failure_keeps_saved_credentials(bridge: MusicBridge) -> None:
    """A temporary connection failure must not delete the user's saved login."""
    tidal: Any = bridge._controller.tidal
    tidal.token_from_storage = True
    tidal.data = Token()
    tidal.session.load_oauth_session.side_effect = ConnectionError("offline")
    tidal.logout = MagicMock()
    bridge.account._restore()
    assert not bridge.account.logged_in
    assert not bridge.account.busy
    tidal.logout.assert_not_called()
    assert tidal.token_from_storage


def test_logout_replaces_session_without_closing_application(bridge: MusicBridge) -> None:
    """Signing out clears in-memory state and reconnects the downloader to a fresh session."""
    tidal: Any = bridge._controller.tidal
    tidal.logout = MagicMock()
    bridge._controller.tr_queue_download = MagicMock()
    bridge._controller.tr_queue_download.topLevelItemCount.return_value = 0
    bridge._controller.on_queue_download_clear_all = MagicMock()
    bridge.account.logged_in = True
    assert bridge.account.logout()
    tidal.logout.assert_called_once()
    assert bridge._controller.dl.session is tidal.session
    assert tidal.session.user is None
    assert not bridge.account.snapshot()["logged_in"]


def test_pending_requests_prevent_account_switch(bridge: MusicBridge) -> None:
    """A request still using the current session must complete before logout."""
    bridge._pending_network = 1
    with pytest.raises(InterfaceError, match="current TIDAL request"):
        bridge._account_request("logout")


def test_web_preferences_cover_every_original_dialog_option() -> None:
    """Adding a native preference must not silently leave the web interface behind."""
    import ast
    from pathlib import Path

    root: Path = Path(__file__).resolve().parents[1]
    tree: ast.Module = ast.parse((root / "tdm_dl/dialog.py").read_text())
    options: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.List):
            continue
        if not any(
            isinstance(target, ast.Attribute) and target.attr.startswith("parameters_") for target in node.targets
        ):
            continue
        for item in node.value.elts:
            value: ast.expr = item.elts[0] if isinstance(item, ast.Tuple) else item
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                options.add(value.value)
    frontend: str = (root / "tdm_dl/ui/web/app.js").read_text()
    settings_block: str = frontend.split("const settingGroups =", 1)[1].split("function settingsPage", 1)[0]
    assert len(options) >= 25
    assert not {name for name in options if f'"{name}"' not in settings_block}


def test_successful_restore_persists_refreshed_session(bridge: MusicBridge) -> None:
    """Refreshed access details remain available after the next application restart."""
    tidal: Any = bridge._controller.tidal
    tidal.token_from_storage = True
    tidal.data = Token("Bearer", "saved-access", "saved-refresh", 1000.0)
    tidal.session.load_oauth_session.return_value = True
    tidal.token_persist = MagicMock()
    bridge.account.busy = True
    bridge.account._restore()
    assert tidal.session.load_oauth_session.call_args.args[3] == datetime.fromtimestamp(1000)
    tidal.token_persist.assert_called_once()
    assert bridge.account.logged_in
    assert not bridge.account.busy


def test_missing_saved_login_stays_signed_out(bridge: MusicBridge) -> None:
    """A first launch renders the login action without trying empty credentials."""
    tidal: Any = bridge._controller.tidal
    tidal.token_from_storage = False
    bridge.account.busy = True
    bridge.account._restore()
    tidal.session.load_oauth_session.assert_not_called()
    assert not bridge.account.logged_in
    assert not bridge.account.busy


def test_home_rate_limit_does_not_trigger_more_api_calls(bridge: MusicBridge) -> None:
    """The Home fallback respects the provider's rate limit."""
    from tidalapi.exceptions import TooManyRequests

    bridge._controller.tidal.session.home.side_effect = TooManyRequests()
    with pytest.raises(TooManyRequests):
        bridge._home()
    assert bridge._controller.tidal.session.home.call_count == 1


def test_video_artwork_and_download_resolution(bridge: MusicBridge) -> None:
    """Video objects retain their type and use supported landscape artwork sizes."""
    video: Any = MagicMock(spec=Video)
    video.id = 42
    video.title = "Music video"
    video.name = None
    video.artist = SimpleNamespace(name="Artist")
    video.album = None
    video.media_metadata_tags = []
    video.explicit = False
    video.duration = 180
    video.image.return_value = "https://resources.tidal.com/video.jpg"
    payload: dict[str, Any] = media_payload(video)
    assert payload["kind"] == "video"
    video.image.assert_called_once_with(750, 500)
    bridge._controller.tidal.session.search.return_value = {"videos": [video]}
    responses: list[dict[str, Any]] = []
    bridge.response.connect(lambda request_id, raw: responses.append(json.loads(raw)))
    bridge._network_request("video-search", "search", {"query": "Music video"})
    assert responses[0]["result"][0]["kind"] == "video"
    assert Video in bridge._controller.tidal.session.search.call_args.kwargs["models"]
    bridge._controller.tidal.session.video.return_value = video
    assert bridge._resolve({"kind": "video", "id": "42"}) is video
    bridge._enqueue("video-request", [video])
    bridge._controller.media_to_queue_download_model.assert_called_once_with(video)


def test_settings_descriptions_cover_all_preferences(bridge: MusicBridge) -> None:
    """Every editable setting has the same inline help as native Preferences."""
    import re
    from pathlib import Path

    source: str = (Path(__file__).parents[1] / "tdm_dl/ui/web/app.js").read_text()
    groups: str = source.split("const settingGroups =", 1)[1].split("function settingsPage", 1)[0]
    descriptions: dict[str, str] = bridge._local_request("settings_help", {})
    for name in re.findall(r'\[\s*"([a-z_]+)",', groups):
        if hasattr(Settings(), name):
            assert descriptions.get(name), name
    assert descriptions["metadata_cover_embed"] == "Embed album cover into file."


def test_inline_login_rejects_untrusted_link(bridge: MusicBridge) -> None:
    """Only a TIDAL HTTPS verification page can be opened by account controls."""
    bridge.account._show_link(SimpleNamespace(verification_uri_complete="https://example.com/login", expires_in=60))
    assert not bridge.account.snapshot()["login_url"]
    assert "invalid" in bridge.account.error


def test_expired_inline_login_does_not_contact_provider(bridge: MusicBridge) -> None:
    """An expired verification link must be replaced before checking authorization."""
    bridge.account._show_link(
        SimpleNamespace(verification_uri_complete="https://link.tidal.com/example", expires_in=-1)
    )
    bridge.account.verify()
    bridge._controller.tidal.session.process_link_login.assert_not_called()
    assert "expired" in bridge.account.error


def test_guest_home_uses_isolated_public_request(bridge: MusicBridge) -> None:
    """Public recommendations never reuse the signed-in account or its headers."""
    from unittest.mock import patch

    public_session: Any = MagicMock()
    public_session.config.api_v1_location = "https://api.tidal.com/v1/"
    public_session.config.client_id = "public-app-id"
    public_session.page.parse.return_value = SimpleNamespace(categories=[])
    response: Any = MagicMock()
    response.json.return_value = {"rows": []}
    client: Any = MagicMock()
    client.get.return_value.__enter__.return_value = response
    with (
        patch("tdm_dl.desktop.bridge.Session", return_value=public_session),
        patch("tdm_dl.desktop.bridge.requests.Session") as factory,
    ):
        factory.return_value.__enter__.return_value = client
        result: dict[str, Any] = bridge._guest_home()
    assert result["public"]
    assert not result["sections"]
    parameters: dict[str, Any] = client.get.call_args.kwargs
    assert parameters["headers"] == {"X-Tidal-Token": "public-app-id"}
    assert parameters["timeout"] > 0
    response.raise_for_status.assert_called_once()
    public_session.request_session.close.assert_called_once()
    bridge._controller.tidal.session.home.assert_not_called()


def test_guest_home_is_allowed_without_login(bridge: MusicBridge) -> None:
    """Guests can fetch editorial Home while account-only operations remain gated."""
    bridge._controller.thread_it = MagicMock()
    assert not bridge.account.logged_in
    bridge.request("public-home", "guest_home", "{}")
    bridge._controller.thread_it.assert_called_once_with(
        bridge._network_request,
        "public-home",
        "guest_home",
        {},
    )


@pytest.mark.parametrize(
    ("biography", "expected_bio"),
    [
        ({"text": "<p>Biography &amp; music</p>"}, "Biography & music"),
        ("<p>Biography</p>", "Biography"),
        (None, ""),
        ({"text": None}, ""),
        ({}, ""),
        ({"text": ["Unexpected biography"]}, ""),
        (["Unexpected biography"], ""),
    ],
)
def test_artist_page_preserves_tidal_section_order_and_explicit(
    bridge: MusicBridge, biography: Any, expected_bio: str
) -> None:
    """Artist releases remain grouped and explicit editions stay distinguishable."""
    from tidalapi.album import Album
    from tidalapi.artist import Artist

    artist: Any = MagicMock(spec=Artist)
    artist.id = 77
    artist.name = "Artist"
    artist.duration = 0
    artist.artist = None
    artist.album = None
    artist.media_metadata_tags = []
    artist.explicit = False
    artist.image.return_value = "https://resources.tidal.com/artist.jpg"
    album: Any = MagicMock(spec=Album)
    album.id = 1
    album.name = "Album"
    album.artist = SimpleNamespace(id=77, name="Artist")
    album.album = None
    album.duration = 0
    album.media_metadata_tags = []
    album.explicit = True
    album.image.return_value = "https://resources.tidal.com/album.jpg"
    bridge._controller.tidal.session.page.get.return_value = SimpleNamespace(
        categories=[
            SimpleNamespace(title="", items=[SimpleNamespace(bio=biography)]),
            SimpleNamespace(title="Featured Albums", items=[album]),
            SimpleNamespace(title="EP & Singles", items=[album]),
            SimpleNamespace(title="Top Tracks", items=[]),
            SimpleNamespace(title="Credits", items=[]),
        ]
    )
    result: dict[str, Any] = bridge._artist_detail(artist)
    assert [section["title"] for section in result["sections"]] == ["Albums", "EP & Singles"]
    assert result["items"][0]["explicit"]
    assert result["bio"].strip() == expected_bio
    bridge._controller.tidal.session.page.get.assert_called_once_with("pages/artist", params={"artistId": 77})


def test_explore_rejects_external_and_traversal_paths(bridge: MusicBridge) -> None:
    """Explore navigation stays on fixed public editorial API paths."""
    for path in ("https://example.com", "pages/../../sessions", "pages/home?token=value"):
        with pytest.raises(InterfaceError, match="Invalid Explore"):
            bridge._public_page(path)


def test_promotion_uses_original_image_and_safe_editorial_link() -> None:
    """Featured artwork uses the CDN's available original rather than rejected thumbnails."""
    from tidalapi.page import PageItem

    from tdm_dl.desktop.bridge import promotion_payload

    item: Any = MagicMock(spec=PageItem)
    item.type = "EXTURL"
    item.artifact_id = "https://tidal.com/magazine/article/example"
    item.short_header = "Featured article"
    item.short_sub_header = "Description"
    item.header = "TIDAL MAGAZINE"
    item.image_id = "abc-def"
    item.session = SimpleNamespace(
        config=SimpleNamespace(image_url_origin="https://resources.tidal.com/images/%s/origin.jpg")
    )
    result: dict[str, Any] | None = promotion_payload(item)
    assert result is not None
    assert result["cover"].endswith("abc/def/origin.jpg")
    assert result["kind"] == "external"
    item.artifact_id = "https://example.com/untrusted"
    assert promotion_payload(item) is None


def test_artist_section_skips_headers_and_fetches_next_page(bridge: MusicBridge) -> None:
    """Credits headers do not break View all and provider totals control Load more."""
    media: Any = MagicMock(spec=Track)
    media.id = 1
    media.name = "Track"
    media.artist = None
    media.album = None
    media.duration = 30
    media.explicit = False
    media.media_metadata_tags = ["HIRES_LOSSLESS"]
    session: Any = bridge._controller.tidal.session
    response: Any = session.request.request.return_value.__enter__.return_value
    response.json.side_effect = [
        {
            "rows": [
                {"modules": [{"type": "CONTRIBUTOR_HEADER"}]},
                {
                    "modules": [
                        {
                            "type": "ITEM_LIST_WITH_ROLES",
                            "pagedList": {"dataApiPath": "pages/data/test?artistId=77"},
                        }
                    ]
                },
            ]
        },
        {"items": [], "totalNumberOfItems": 120},
    ]
    session.page.page_category.parse.return_value = SimpleNamespace(items=[media])
    category: Any = SimpleNamespace(
        title="Credits", items=[], _more=SimpleNamespace(api_path="pages/contributor?artistId=77")
    )
    artist: Any = MagicMock(spec=Track)
    artist.id = 77
    artist.name = "Artist"
    artist.artist = None
    artist.album = None
    artist.duration = 0
    artist.explicit = False
    artist.media_metadata_tags = []
    result: dict[str, Any] = bridge._artist_section(artist, SimpleNamespace(categories=[category]), "Credits", 50)
    assert result["items"][0]["quality"] == "Hi-Res"
    assert result["sections"][0]["has_more"]
    assert result["sections"][0]["next_offset"] == 51
    assert session.request.request.call_args.kwargs["params"]["offset"] == 50


def test_interface_language_persists_and_rejects_unknown_values(bridge: MusicBridge) -> None:
    """Language choices persist without changing output audio settings."""
    original: AudioFormat = bridge._controller.settings.data.audio_format
    assert bridge._save_settings({"interface_language": "th"})
    assert bridge._controller.settings.data.interface_language == "th"
    assert bridge._controller.settings.data.audio_format == original
    with pytest.raises(InterfaceError, match="Unsupported interface language"):
        bridge._save_settings({"interface_language": "invalid"})


def test_artist_catalog_combines_releases_and_preserves_editions(bridge: MusicBridge) -> None:
    """Table mode includes paginated albums/singles and deduplicates only exact IDs."""
    from unittest.mock import patch

    owner: Any = SimpleNamespace(id="77")
    artist: Any = SimpleNamespace(
        id="77",
        get_albums=MagicMock(
            return_value=[
                SimpleNamespace(id="1", artist=owner),
                SimpleNamespace(id="2", artist=owner),
                SimpleNamespace(id="guest", artist=SimpleNamespace(id="88")),
            ]
        ),
        get_ep_singles=MagicMock(
            return_value=[SimpleNamespace(id="2", artist=owner), SimpleNamespace(id="3", artist=owner)]
        ),
        get_other=MagicMock(return_value=[]),
    )

    def serialize(item: Any) -> dict[str, Any]:
        """Return deterministic media fields for the pagination boundary test."""
        return {"id": getattr(item, "id", "artist"), "release_date": "2026-01-01"}

    with patch("tdm_dl.desktop.bridge.media_payload", side_effect=serialize):
        result: dict[str, Any] = bridge._artist_catalog(artist)
    artist.get_other.assert_not_called()
    assert result["catalog"]
    assert [item["id"] for item in result["items"]] == ["1", "2", "3"]
    artist.get_albums.assert_called_once_with(limit=100, offset=0)
    artist.get_ep_singles.assert_called_once_with(limit=100, offset=0)


def test_share_html_bridge_does_not_execute_or_fetch_input(bridge: MusicBridge) -> None:
    """Share recognition is local and bounded before provider calls."""
    assert bridge._shared_reference({"text": '<iframe src="https://embed.tidal.com/albums/123"></iframe>'}) == {
        "kind": "album",
        "id": "123",
    }
    with pytest.raises(InterfaceError):
        bridge._shared_reference({"text": "x" * 20001})


@pytest.mark.parametrize("kind", ["album", "playlist"])
@pytest.mark.parametrize("count", [0, 100, 206])
def test_detail_loads_all_track_pages_and_duration(bridge: MusicBridge, kind: str, count: int) -> None:
    """Lists beyond 100 keep order and repetitions and report their complete duration."""
    from tidalapi.album import Album
    from tidalapi.playlist import Playlist

    media: Any = MagicMock(spec=Album if kind == "album" else Playlist)
    media.id = "collection"
    media.name = "Collection"
    media.duration = 0
    media.album = None
    media.artist = None
    media.media_metadata_tags = []
    media.num_tracks = count
    media.image.return_value = "https://resources.tidal.com/cover.jpg"
    track: Any = MagicMock(spec=Track)
    track.id = 1
    track.name = "Repeated track"
    track.duration = 240
    track.artist = None
    track.album = None
    track.media_metadata_tags = []
    entries: list[Any] = [track] * count
    media.tracks.side_effect = lambda limit, offset: entries[offset : offset + limit]
    getattr(bridge._controller.tidal.session, kind).return_value = media
    result: dict[str, Any] = bridge._detail({"kind": kind, "id": "collection"})
    assert len(result["items"]) == count
    assert result["media"]["track_count"] == count
    assert result["media"]["duration"] == count * 240
    assert not result["limited"]
    assert media.tracks.call_count == count // 100 + 1


def test_artist_picture_recovers_only_matching_id() -> None:
    """Missing detail artwork uses the same artist, never a similarly named result."""
    from tdm_dl.desktop.bridge import artist_picture

    session = MagicMock()
    wrong = SimpleNamespace(id=1, picture="wrong", image=MagicMock(return_value="https://wrong.example/a.jpg"))
    correct = SimpleNamespace(
        id=2, picture="correct", image=MagicMock(return_value="https://resources.tidal.com/a.jpg")
    )
    session.search.return_value = {"artists": [wrong, correct]}
    artist_picture.cache_clear()
    assert artist_picture(session, "2", "Artist") == "https://resources.tidal.com/a.jpg"
    assert artist_picture(session, "2", "Artist") == "https://resources.tidal.com/a.jpg"
    session.search.assert_called_once()
    wrong.image.assert_not_called()
    assert artist_picture(session, "3", "Absent") == ""
    artist_picture.cache_clear()


def test_desktop_queue_can_retry_failed_and_move_waiting_items(bridge: MusicBridge) -> None:
    """The desktop commands change only failed or waiting rows, as appropriate."""
    controller: Any = bridge._controller
    tree = QtWidgets.QTreeWidget()
    controller.tr_queue_download = tree
    controller.on_queue_download_retry_items = MagicMock()
    first, failed, second = (
        QtWidgets.QTreeWidgetItem([status])
        for status in (QueueDownloadStatus.Waiting, QueueDownloadStatus.Failed, QueueDownloadStatus.Waiting)
    )
    tree.addTopLevelItems([first, failed, second])
    assert not bridge._local_request("retry_download", {"id": str(id(first))})
    assert bridge._local_request("retry_download", {"id": str(id(failed))})
    controller.on_queue_download_retry_items.assert_called_once_with([failed])
    assert not bridge._local_request("move_download_earlier", {"id": str(id(failed))})
    assert bridge._local_request("move_download_earlier", {"id": str(id(second))})
    assert tree.topLevelItem(0) is second
    assert tree.topLevelItem(1) is first
    assert tree.topLevelItem(2) is failed


def test_desktop_queue_retries_one_failed_track(bridge: MusicBridge) -> None:
    """Retrying a child leaves other failed tracks available for a later attempt."""
    controller: Any = bridge._controller
    tree = QtWidgets.QTreeWidget()
    controller.tr_queue_download = tree
    controller.on_queue_download_retry_items = MagicMock()
    queue_item = QtWidgets.QTreeWidgetItem([QueueDownloadStatus.Failed])
    tree.addTopLevelItem(queue_item)
    role = QtCore.Qt.ItemDataRole.UserRole
    tracks = [
        {"title": "Home", "status": QueueDownloadStatus.Finished},
        {"title": "Track 2", "status": QueueDownloadStatus.Failed},
        {"title": "Track 3", "status": QueueDownloadStatus.Failed},
    ]
    queue_item.setData(2, role, tracks)
    payload = {"id": str(id(queue_item))}
    assert not bridge._local_request("retry_download_track", {**payload, "position": 0})
    assert bridge._local_request("retry_download_track", {**payload, "position": 1})
    assert queue_item.data(3, role) == frozenset({1})
    assert [track["status"] for track in queue_item.data(2, role)] == [
        QueueDownloadStatus.Finished,
        QueueDownloadStatus.Waiting,
        QueueDownloadStatus.Failed,
    ]
    controller.on_queue_download_retry_items.assert_called_once_with([queue_item])
    assert bridge._save_settings({"interface_language": "ja"})


def test_restore_desktop_queue_after_login(bridge: MusicBridge, tmp_path, monkeypatch) -> None:
    """Restore paused entries and their selected qualities without storing the session."""
    from threading import Event

    from tdm_dl.desktop.downloads import DownloadJournal

    monkeypatch.setattr("tdm_dl.desktop.bridge.path_config_base", lambda: str(tmp_path))
    controller: Any = bridge._controller
    controller.tidal.session.user.id = 100
    controller.tr_queue_download = QtWidgets.QTreeWidget()
    controller.dl.event_run = Event()
    controller.pb_queue_download_pause = MagicMock()
    row = {"kind": "album", "id": "42", "title": "Demo", "type": "Album", "audio": "LOSSLESS", "video": "720"}
    journal = DownloadJournal(tmp_path, "100")
    journal.save([row], True)
    bridge._start_journal(True, "")
    controller.pb_queue_download_pause.assert_called_once()
    item = controller.tr_queue_download.topLevelItem(0)
    assert item.text(2) == "Demo"
    assert item.data(1, QtCore.Qt.ItemDataRole.UserRole) == row
    bridge._checkpoint()
    assert journal.restore()[0] == [row]
    item.setText(0, QueueDownloadStatus.Finished)
    bridge._checkpoint()
    assert journal.restore()[0] == []


def test_portable_settings(bridge: MusicBridge, tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """Export only portable values and reject executable paths, tokens and invalid preferences."""
    target = tmp_path / "settings.json"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileName", lambda *_: (str(target), ""))
    controller: Any = bridge._controller
    controller.settings.data.download_base_path = "/private/personal"
    controller.tidal.data = Token("Bearer", "private-access", "private-refresh", 1000.0)
    controller.settings.data.notify_finished = True
    assert bridge._local_request("export_preferences", {})
    assert "private" not in target.read_text()
    data = json.loads(target.read_text())
    controller.settings.data.notify_finished = False
    assert bridge._local_request("import_preferences", {})
    assert controller.settings.data.notify_finished
    for key, value in (
        ("token", "secret"),
        ("path_binary_ffmpeg", str(target.parent / "file")),
        ("auto_retries", 6),
        ("format_track", "../out"),
        ("notify_finished", 0),
    ):
        target.write_text(json.dumps({**data, "preferences": {key: value}}))
        with pytest.raises(ValueError):
            bridge._local_request("import_preferences", {})
    controller.settings.save.assert_called_once()


def test_presets(bridge: MusicBridge, tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """Named presets survive reopening and leave interface settings alone."""
    monkeypatch.setattr("tdm_dl.desktop.bridge.path_config_base", lambda: str(tmp_path))
    rows = bridge._local_request("presets", {"name": "เพลง"})
    assert rows == bridge._local_request("presets", {})
    assert rows[0]["values"]["skip_existing"]
    assert not {"interface_language", "notify_finished", "download_base_path"} & rows[0]["values"].keys()
    assert bridge._local_request("presets", {"name": "เพลง", "delete": True}) == []


def test_recent_searches(tmp_path: Any) -> None:
    """Searches are bounded, account-specific and removable."""
    from tdm_dl.desktop.downloads import DownloadJournal

    journal = DownloadJournal(tmp_path, "one")
    for number in range(18):
        journal.searches("add", str(number))
    rows = journal.searches("add", "10")
    assert len(rows) == 15 and rows[:2] == ["10", "17"]
    assert journal.searches("add", "https://example.org") == rows
    assert DownloadJournal(tmp_path, "two").searches("list") == []
    assert DownloadJournal(tmp_path, "one").searches("delete", "10") == rows[1:]
    assert journal.searches("clear") == []


def test_tray_controls(bridge: MusicBridge) -> None:
    """Verify localized success notifications and guard against hiding without a tray."""
    from tdm_dl.desktop.bridge import DesktopTray

    tray = MagicMock()
    tray.window.settings.data = Settings(interface_language="th", notify_finished=True, minimize_to_tray=True)
    item = QtWidgets.QTreeWidgetItem(["", "", "Home"])
    DesktopTray.notify(tray, item)
    tray.showMessage.assert_called_once_with("ดาวน์โหลดเสร็จแล้ว", "Home")
    tray.isSystemTrayAvailable.return_value = False
    DesktopTray.hide_minimized(tray)
    tray.window.hide.assert_not_called()
    tray.isSystemTrayAvailable.return_value = True
    tray.icon.return_value.isNull.return_value = False
    DesktopTray.hide_minimized(tray)
    tray.window.hide.assert_called_once()
    DesktopTray.restore(tray)
    tray.window.showNormal.assert_called_once()


def test_queue_resolves_after_atmos(bridge: MusicBridge) -> None:
    """Resolve the selected ID in the original catalog, with a localized failure key."""
    from tidalapi.exceptions import ObjectNotFound

    tidal = bridge._controller.tidal
    tidal.session.track.side_effect = ObjectNotFound("Track with id 404291609 not found")
    replies = []
    bridge.response.connect(lambda _, message: replies.append(json.loads(message)))
    bridge._network_request("1", "queue", {"items": [{"kind": "track", "id": "404291609"}]})
    tidal.session.track.assert_called_once_with("404291609")
    assert replies[0]["error"].startswith("TIDAL could not find this version.")
