import pathlib

import mutagen
from mutagen import flac, id3, mp3, mp4
from mutagen.id3 import APIC, SYLT, TALB, TBPM, TCOM, TCOP, TDRC, TIT2, TKEY, TOPE, TPE1, TRCK, TSRC, TXXX, USLT, WOAS


class Metadata:
    path_file: str | pathlib.Path
    title: str
    album: str
    albumartist: str
    artists: str
    copy_right: str
    tracknumber: int
    discnumber: int
    totaldisc: int
    totaltrack: int
    date: str
    composer: str
    isrc: str
    lyrics: str
    lyrics_unsynced: str
    path_cover: str
    cover_data: bytes | None
    album_replay_gain: float
    album_peak_amplitude: float
    track_replay_gain: float
    track_peak_amplitude: float
    url_share: str
    replay_gain_write: bool
    upc: str
    target_upc: dict[str, str]
    explicit: bool
    bpm: int
    initial_key: str
    m: mp4.MP4 | mp3.MP3 | flac.FLAC

    def __init__(
        self,
        path_file: str | pathlib.Path,
        target_upc: dict[str, str],
        album: str = "",
        title: str = "",
        artists: str = "",
        copy_right: str = "",
        tracknumber: int = 0,
        discnumber: int = 0,
        totaltrack: int = 0,
        totaldisc: int = 0,
        composer: str = "",
        isrc: str = "",
        albumartist: str = "",
        date: str = "",
        lyrics: str = "",
        lyrics_unsynced: str = "",
        cover_data: bytes | None = None,
        album_replay_gain: float = 1.0,
        album_peak_amplitude: float = 1.0,
        track_replay_gain: float = 1.0,
        track_peak_amplitude: float = 1.0,
        url_share: str = "",
        replay_gain_write: bool = True,
        upc: str = "",
        explicit: bool = False,
        bpm: int = 0,
        initial_key: str = "",
    ):
        self.path_file = path_file
        self.title = title
        self.album = album
        self.albumartist = albumartist
        self.artists = artists
        self.copy_right = copy_right
        self.tracknumber = tracknumber
        self.discnumber = discnumber
        self.totaldisc = totaldisc
        self.totaltrack = totaltrack
        self.date = date
        self.composer = composer
        self.isrc = isrc
        self.lyrics = lyrics
        self.lyrics_unsynced = lyrics_unsynced
        self.cover_data = cover_data
        self.album_replay_gain = album_replay_gain
        self.album_peak_amplitude = album_peak_amplitude
        self.track_replay_gain = track_replay_gain
        self.track_peak_amplitude = track_peak_amplitude
        self.url_share = url_share
        self.replay_gain_write = replay_gain_write
        self.upc = upc
        self.target_upc = target_upc
        self.explicit = explicit
        self.bpm = bpm
        self.initial_key = initial_key
        media = mutagen.File(self.path_file)
        if not isinstance(media, (flac.FLAC, mp3.MP3, mp4.MP4)):
            message = f"Unsupported audio metadata format: {self.path_file}"
            raise TypeError(message)
        self.m = media

    def _cover(self) -> bool:
        result: bool = False

        if self.cover_data:
            if isinstance(self.m, flac.FLAC):
                flac_cover = flac.Picture()
                flac_cover.type = id3.PictureType.COVER_FRONT
                flac_cover.data = self.cover_data
                flac_cover.mime = "image/jpeg"

                self.m.clear_pictures()
                self.m.add_picture(flac_cover)
            elif isinstance(self.m, mp3.MP3):
                if self.m.tags is None:
                    self.m.add_tags()
                if self.m.tags is None:
                    message = "Audio tags could not be initialized"
                    raise ValueError(message)
                self.m.tags.add(APIC(encoding=3, data=self.cover_data))
            elif isinstance(self.m, mp4.MP4):
                if self.m.tags is None:
                    self.m.add_tags()
                if self.m.tags is None:
                    message = "Audio tags could not be initialized"
                    raise ValueError(message)
                cover_mp4 = mp4.MP4Cover(self.cover_data)
                self.m.tags["covr"] = [cover_mp4]

            result = True

        return result

    def save(self):
        if self.m.tags is None:
            self.m.add_tags()

        if isinstance(self.m, flac.FLAC):
            self.set_flac()
        elif isinstance(self.m, mp3.MP3):
            self.set_mp3()
        elif isinstance(self.m, mp4.MP4):
            self.set_mp4()

        self._cover()
        self.cleanup_tags()
        self.m.save()

        return True

    def set_flac(self) -> None:
        if not isinstance(self.m, flac.FLAC):
            message = "Expected flac.FLAC metadata"
            raise TypeError(message)
        if self.m.tags is None:
            self.m.add_tags()
        tags = self.m.tags
        if not isinstance(tags, flac.VCFLACDict):
            message = "Audio tags could not be initialized"
            raise TypeError(message)
        tags["TITLE"] = self.title
        tags["ALBUM"] = self.album
        tags["ALBUMARTIST"] = self.albumartist
        tags["ARTIST"] = self.artists
        tags["COPYRIGHT"] = self.copy_right
        tags["TRACKNUMBER"] = str(self.tracknumber)
        tags["TRACKTOTAL"] = str(self.totaltrack)
        tags["DISCNUMBER"] = str(self.discnumber)
        tags["DISCTOTAL"] = str(self.totaldisc)
        tags["DATE"] = self.date
        tags["COMPOSER"] = self.composer
        tags["ISRC"] = self.isrc
        tags["LYRICS"] = self.lyrics
        tags["UNSYNCEDLYRICS"] = self.lyrics_unsynced
        tags["URL"] = self.url_share
        tags[self.target_upc["FLAC"]] = self.upc
        tags["BPM"] = str(self.bpm if self.bpm > 0 else "")
        tags["INITIALKEY"] = self.initial_key

        if self.replay_gain_write:
            tags["REPLAYGAIN_ALBUM_GAIN"] = str(self.album_replay_gain)
            tags["REPLAYGAIN_ALBUM_PEAK"] = str(self.album_peak_amplitude)
            tags["REPLAYGAIN_TRACK_GAIN"] = str(self.track_replay_gain)
            tags["REPLAYGAIN_TRACK_PEAK"] = str(self.track_peak_amplitude)

    def set_mp3(self) -> None:
        if not isinstance(self.m, mp3.MP3):
            message = "Expected mp3.MP3 metadata"
            raise TypeError(message)
        if self.m.tags is None:
            self.m.add_tags()
        tags = self.m.tags
        if tags is None:
            message = "Audio tags could not be initialized"
            raise ValueError(message)
        # ID3 Frame (tags) overview: https://exiftool.org/TagNames/ID3.html / https://id3.org/id3v2.3.0
        # Mapping overview: https://docs.mp3tag.de/mapping/
        tags.add(TIT2(encoding=3, text=self.title))
        tags.add(TALB(encoding=3, text=self.album))
        tags.add(TOPE(encoding=3, text=self.albumartist))
        tags.add(TPE1(encoding=3, text=self.artists))
        tags.add(TCOP(encoding=3, text=self.copy_right))
        tags.add(TRCK(encoding=3, text=str(self.tracknumber)))
        tags.add(TDRC(encoding=3, text=self.date))
        tags.add(TCOM(encoding=3, text=self.composer))
        tags.add(TSRC(encoding=3, text=self.isrc))
        tags.add(SYLT(encoding=3, desc="text", text=self.lyrics))
        tags.add(USLT(encoding=3, desc="text", text=self.lyrics_unsynced))
        tags.add(WOAS(encoding=3, text=self.isrc))
        tags.add(TXXX(encoding=3, desc=self.target_upc["MP3"], text=self.upc))
        tags.add(TBPM(encoding=3, text=str(self.bpm if self.bpm > 0 else "")))
        tags.add(TKEY(encoding=3, text=self.initial_key))

        if self.replay_gain_write:
            tags.add(TXXX(encoding=3, desc="REPLAYGAIN_ALBUM_GAIN", text=str(self.album_replay_gain)))
            tags.add(TXXX(encoding=3, desc="REPLAYGAIN_ALBUM_PEAK", text=str(self.album_peak_amplitude)))
            tags.add(TXXX(encoding=3, desc="REPLAYGAIN_TRACK_GAIN", text=str(self.track_replay_gain)))
            tags.add(TXXX(encoding=3, desc="REPLAYGAIN_TRACK_PEAK", text=str(self.track_peak_amplitude)))

    def set_mp4(self) -> None:
        if not isinstance(self.m, mp4.MP4):
            message = "Expected mp4.MP4 metadata"
            raise TypeError(message)
        if self.m.tags is None:
            self.m.add_tags()
        tags = self.m.tags
        if tags is None:
            message = "Audio tags could not be initialized"
            raise ValueError(message)
        tags["\xa9nam"] = self.title
        tags["\xa9alb"] = self.album
        tags["aART"] = self.albumartist
        tags["\xa9ART"] = self.artists
        tags["cprt"] = self.copy_right
        tags["trkn"] = [[self.tracknumber, self.totaltrack]]
        tags["disk"] = [[self.discnumber, self.totaldisc]]
        # tags['\xa9gen'] = self.genre
        tags["\xa9day"] = self.date
        tags["\xa9wrt"] = self.composer
        tags["\xa9lyr"] = self.lyrics
        tags["----:com.apple.iTunes:UNSYNCEDLYRICS"] = self.lyrics_unsynced.encode("utf-8")
        tags["isrc"] = self.isrc
        tags["\xa9url"] = self.url_share
        tags[f"----:com.apple.iTunes:{self.target_upc['MP4']}"] = self.upc.encode("utf-8")
        tags["rtng"] = [1 if self.explicit else 0]
        if self.bpm > 0:
            tags["tmpo"] = [self.bpm]
        tags["----:com.apple.iTunes:initialkey"] = self.initial_key.encode("utf-8")

        if self.replay_gain_write:
            tags["----:com.apple.iTunes:REPLAYGAIN_ALBUM_GAIN"] = str(self.album_replay_gain).encode("utf-8")
            tags["----:com.apple.iTunes:REPLAYGAIN_ALBUM_PEAK"] = str(self.album_peak_amplitude).encode("utf-8")
            tags["----:com.apple.iTunes:REPLAYGAIN_TRACK_GAIN"] = str(self.track_replay_gain).encode("utf-8")
            tags["----:com.apple.iTunes:REPLAYGAIN_TRACK_PEAK"] = str(self.track_peak_amplitude).encode("utf-8")

    def cleanup_tags(self) -> None:
        tags = self.m.tags
        if not isinstance(tags, (flac.VCFLACDict, id3.ID3, mp4.MP4Tags)):
            return
        # Collect keys to delete first to avoid RuntimeError during iteration
        keys_to_delete = [key for key, value in tags.items() if value == "" or value == [""]]
        for key in keys_to_delete:
            del tags[key]
