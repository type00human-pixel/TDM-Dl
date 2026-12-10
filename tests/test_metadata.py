"""Exercise actual metadata writes with generated audio, without a TIDAL account."""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from mutagen import flac, mp4

from tdm_dl.metadata import Metadata


@pytest.mark.parametrize("extension,codec", [("flac", "flac"), ("m4a", "alac")])
@pytest.mark.parametrize("with_cover", [False, True])
def test_metadata_round_trip(tmp_path: Path, extension: str, codec: str, with_cover: bool) -> None:
    """Titles, quality, and optional embedded covers survive writing and reopening."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        pytest.skip("FFmpeg is required for generated audio")
    path = tmp_path / f"sample.{extension}"
    subprocess.run(  # noqa: S603 -- fixed arguments and a local generated fixture
        [
            ffmpeg,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=96000:cl=stereo",
            "-t",
            "0.05",
            "-c:a",
            codec,
            str(path),
        ],
        check=True,
        capture_output=True,
    )
    cover = (Path(__file__).parents[1] / "tdm_dl/ui/default_album_image.png").read_bytes() if with_cover else None
    metadata = Metadata(
        path,
        {"FLAC": "UPC", "MP4": "UPC", "MP3": "UPC"},
        title="เพลงทดสอบ",
        album="Test album",
        artists="Test artist",
        tracknumber=1,
        totaltrack=2,
        cover_data=cover,
    )
    assert metadata.save()
    audio = flac.FLAC(path) if extension == "flac" else mp4.MP4(path)
    title_key = "title" if extension == "flac" else "\xa9nam"
    assert audio[title_key] == ["เพลงทดสอบ"]
    assert audio.info.sample_rate == 96000
    if isinstance(audio, flac.FLAC):
        assert bool(audio.pictures) == with_cover
    else:
        assert bool(audio.get("covr")) == with_cover


def test_metadata_rejects_unrecognized_audio() -> None:
    """A parser returning None produces an actionable error instead of a later crash."""
    with patch("tdm_dl.metadata.mutagen.File", return_value=None), pytest.raises(TypeError, match="Unsupported audio"):
        Metadata("unknown.bin", {})
