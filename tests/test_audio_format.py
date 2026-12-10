"""Tests for Apple Lossless output and settings compatibility."""

import json
import pathlib
import shutil
import subprocess
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from mutagen.mp4 import MP4

from tdm_dl.constants import AudioFormat
from tdm_dl.download import Download
from tdm_dl.model.cfg import Settings


def test_old_settings_default_to_original_audio() -> None:
    """Settings without an output format keep the existing download behavior."""
    assert Settings.from_json("{}").audio_format == AudioFormat.ORIGINAL
    settings: Settings = Settings(audio_format=AudioFormat.ALAC)
    assert Settings.from_json(settings.to_json()).audio_format == AudioFormat.ALAC


def test_alac_keeps_requested_atmos_in_original_format() -> None:
    """Atmos tracks must not be transcoded to ALAC."""
    downloader: Download = Download.__new__(Download)
    downloader.settings = SimpleNamespace(data=Settings(audio_format=AudioFormat.ALAC, download_dolby_atmos=True))
    assert not downloader._use_alac(SimpleNamespace(audio_modes=["DOLBY_ATMOS"]))
    assert downloader._use_alac(SimpleNamespace(audio_modes=["STEREO"]))


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg is required")
def test_alac_preserves_high_resolution_audio_and_supports_tags(tmp_path: pathlib.Path) -> None:
    """A 24-bit/96 kHz source retains its resolution and accepts Music metadata."""
    source: pathlib.Path = tmp_path / "source.flac"
    ffmpeg_path: str = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run(  # noqa: S603 - fixed FFmpeg arguments and pytest temporary paths
        [
            ffmpeg_path,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=96000",
            "-t",
            "0.1",
            "-ac",
            "2",
            "-sample_fmt",
            "s32",
            "-c:a",
            "flac",
            str(source),
        ],
        check=True,
    )
    downloader: Download = Download.__new__(Download)
    downloader.settings = SimpleNamespace(data=Settings(path_binary_ffmpeg=ffmpeg_path))
    downloader.fn_logger = MagicMock()
    output: pathlib.Path = downloader._convert_alac(source)
    result: subprocess.CompletedProcess[str] = (
        subprocess.run(  # noqa: S603 - fixed FFmpeg arguments and pytest temporary paths
            [shutil.which("ffprobe") or "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(output)],
            check=True,
            capture_output=True,
            text=True,
        )
    )
    stream: dict[str, object] = json.loads(result.stdout)["streams"][0]
    assert stream["codec_name"] == "alac"
    assert stream["sample_rate"] == "96000"
    assert stream["bits_per_raw_sample"] == "24"
    assert stream["channels"] == 2
    audio: MP4 = MP4(output)
    audio["\xa9nam"] = ["Test title"]
    audio.save()
    assert MP4(output)["\xa9nam"] == ["Test title"]


def test_alac_uses_m4a_for_file_names_and_skip_checks(tmp_path: pathlib.Path) -> None:
    """The final output extension is used before checking for existing tracks."""
    from unittest.mock import patch

    from tidalapi import Track
    from tidalapi.media import Quality

    downloader: Download = Download.__new__(Download)
    downloader.settings = SimpleNamespace(data=Settings(audio_format=AudioFormat.ALAC))
    downloader.path_base = str(tmp_path)
    downloader.skip_existing = True
    media: MagicMock = MagicMock(spec=Track)
    media.media_metadata_tags = ["HIRES_LOSSLESS"]
    media.audio_modes = ["STEREO"]
    with (
        patch("tdm_dl.download.format_path_media", return_value="Artist/Title"),
        patch("tdm_dl.download.check_file_exists", return_value=True) as exists,
    ):
        path, extension, skip_file, _ = downloader._prepare_file_paths_and_skip_logic(
            media, "{track_title}", Quality.hi_res_lossless, 0, 0
        )
    assert path == tmp_path / "Artist/Title.m4a"
    assert extension == ".m4a"
    assert skip_file
    exists.assert_called_once_with(path, extension_ignore=False)
