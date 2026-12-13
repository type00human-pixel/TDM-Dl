"""Build and package the GUI on its native OS and CPU; never publishes files."""

import argparse
import hashlib
import platform
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str) -> None:
    # Only build tools or the explicitly supplied test binary run here, without a shell.
    subprocess.run(args, cwd=ROOT, check=True)  # noqa: S603


def _archive_app(app: Path, archive: Path, system: str) -> None:
    """Preserve macOS bundle metadata when archiving."""
    if system == "Darwin":
        run("/usr/bin/ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(app), str(archive))
    else:
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for path in sorted(app.rglob("*")):
                if path.is_file():
                    z.write(path, path.relative_to(app.parent))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-arch", choices=["x86_64", "arm64"])
    parser.add_argument("--package-only", type=Path, help="Package an existing native GUI build directory")
    args = parser.parse_args()
    system = platform.system()
    arch = {"AMD64": "x86_64", "aarch64": "arm64"}.get(platform.machine(), platform.machine())
    if system not in {"Darwin", "Windows"}:
        parser.error("Build this GUI on macOS or Windows.")
    if args.expected_arch and arch != args.expected_arch:
        parser.error(f"Python architecture is {arch}; expected {args.expected_arch}.")
    label = f"macOS-{arch}" if system == "Darwin" else f"Windows-{arch}"
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    output = ROOT / "dist" / "gui-build" / label
    if args.package_only:
        output = args.package_only.resolve()
    else:
        run(
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--distpath",
            str(output),
            "--workpath",
            str(ROOT / "build" / "gui" / label),
            str(ROOT / "packaging/TDM-Dl.spec"),
        )
    app = output / ("TDM-Dl.app" if system == "Darwin" else "TDM-Dl")
    entry = app / ("Contents/MacOS/TDM-Dl" if system == "Darwin" else "TDM-Dl.exe")
    if not entry.is_file():
        parser.error(f"GUI executable missing: {entry}")
    bundled = app / ("Contents/Frameworks/vendor/ffmpeg" if system == "Darwin" else "_internal/vendor/ffmpeg.exe")
    if not bundled.is_file():
        parser.error(f"Bundled FFmpeg missing: {bundled}")
    run(sys.executable, str(ROOT / "packaging/check_gui.py"), str(entry))
    run(sys.executable, str(ROOT / "packaging/check_ffmpeg.py"), str(bundled))
    run(sys.executable, "-m", "poetry", "build", "--format", "sdist")
    source = ROOT / "dist" / f"tdm_dl-{version}.tar.gz"
    releases = ROOT / "dist" / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    archive = releases / f"TDM-Downloader-GUI-{version}-{label}.zip"
    _archive_app(app, archive, system)
    note = f"""TDM Downloader GUI {version} / {label}

Official release of the TDM Downloader desktop GUI.
Extract the entire ZIP. Move TDM-Dl.app to Applications on macOS,
or keep the complete TDM-Dl folder together and run TDM-Dl.exe on Windows.
Python and FFmpeg are included. No separate FFmpeg installation is required.
Use your own TIDAL account. Media access depends on your subscription.
This build is not notarized by Apple or signed with a Windows publisher certificate.
Report compatibility issues with your OS version and CPU architecture.

Support (optional): https://ko-fi.com/tdm_downloader
AGPL-3.0-only. License, original credits, corresponding source and build scripts included.
"""
    with zipfile.ZipFile(archive, "a", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("README-FIRST.txt", note)
        for file in [ROOT / "LICENSE", ROOT / "CREDITS.md", source]:
            z.write(file, file.name)
        for name in [
            "ffmpeg-7.1.3.tar.xz",
            "LICENSE-FFmpeg.txt",
            "configure-options.txt",
            "config.log",
            "version.txt",
            "license.txt",
        ]:
            file = ROOT / "build/vendor/ffmpeg" / name
            z.write(file, "FFmpeg/" + name)
        z.write(ROOT / "packaging/build_ffmpeg.sh", "FFmpeg/build_ffmpeg.sh")
    with zipfile.ZipFile(archive) as z:
        bad = z.testzip()
        if bad:
            message = f"Corrupt ZIP member: {bad}"
            raise RuntimeError(message)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    archive.with_suffix(".sha256").write_text(f"{digest}  {archive.name}\n")
    print(f"GUI archive ready: {archive}")


if __name__ == "__main__":
    main()
