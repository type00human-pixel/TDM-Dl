from dataclasses import dataclass
from typing import Any, Protocol

from tidalapi.album import Album
from tidalapi.artist import Artist
from tidalapi.media import Quality, Track, Video
from tidalapi.mix import Mix
from tidalapi.playlist import Folder, Playlist

from tdm_dl.constants import QualityVideo


class ProgressSignal(Protocol):
    def emit(self, *args: Any) -> None: ...


@dataclass
class ProgressBars:
    item: ProgressSignal
    item_name: ProgressSignal
    list_item: ProgressSignal
    list_name: ProgressSignal


@dataclass
class ResultItem:
    position: int
    artist: str
    title: str
    album: str
    duration_sec: int
    obj: Track | Video | Album | Artist | Playlist | Mix | Folder
    quality: str
    explicit: bool
    date_user_added: str
    date_release: str


@dataclass
class StatusbarMessage:
    message: str
    timeout: int = 0


@dataclass
class QueueDownloadItem:
    status: str
    name: str
    type_media: str
    quality_audio: Quality | str
    quality_video: QualityVideo
    obj: Track | Video | Album | Artist | Playlist | Mix
