"""Offline codec smoke test for the exact executable packaged in the release."""

import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path


def check(executable: str) -> None:
    """Verify FLAC -> ALAC preserves the decoded PCM, without system FFmpeg."""

    def run(*args: str) -> bytes:
        # Only build tools or the explicitly supplied test binary run here, without a shell.
        return subprocess.check_output([executable, "-v", "error", "-nostdin", "-y", *args], stderr=subprocess.STDOUT)  # noqa: S603

    with tempfile.TemporaryDirectory(prefix="tdm-codec-") as directory:
        root = Path(directory)
        wav, flac, alac = [root / name for name in ("source.wav", "source.flac", "output.m4a")]
        pcm = b"".join(struct.pack("<hh", (i % 1000) - 500, 500 - (i % 1000)) for i in range(9600))
        with wave.open(str(wav), "wb") as stream:
            stream.setnchannels(2)
            stream.setsampwidth(2)
            stream.setframerate(96000)
            stream.writeframes(pcm)
        run("-i", str(wav), "-c:a", "flac", str(flac))
        run("-i", str(flac), "-c:a", "alac", str(alac))
        decoded_wav = root / "decoded.wav"
        run("-i", str(alac), "-c:a", "pcm_s16le", str(decoded_wav))
        with wave.open(str(decoded_wav), "rb") as stream:
            if stream.getframerate() != 96000 or stream.getnchannels() != 2:
                message = "Bundled FFmpeg changed the audio resolution"
                raise RuntimeError(message)
            decoded = stream.readframes(stream.getnframes())
        if decoded != pcm:
            message = "Bundled FFmpeg changed the decoded PCM"
            raise RuntimeError(message)
        run("-i", str(wav), "-c:a", "aac", str(root / "aac.m4a"))
    print("Bundled FFmpeg: FLAC / ALAC bit-exact PCM / AAC PASS")


if __name__ == "__main__":
    check(sys.argv[1])
