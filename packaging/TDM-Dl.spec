# PyInstaller specification; paths are relative to this file, not a developer's machine.
from pathlib import Path
import sys
import tomllib

project_root = Path(SPECPATH).parent
ui_path = project_root / "tdm_dl" / "ui"
version = tomllib.loads((project_root / "pyproject.toml").read_text())["project"]["version"]
ffmpeg_stage = project_root / "build/vendor/ffmpeg"
ffmpeg_binary = ffmpeg_stage / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
if not ffmpeg_binary.is_file():
    raise RuntimeError("Build bundled FFmpeg first: bash packaging/build_ffmpeg.sh")
a = Analysis(
    [str(project_root / "tdm_dl" / "gui.py")],
    pathex=[str(project_root)],
    datas=[
        (str(ui_path), "tdm_dl/ui"),
        (str(project_root / "pyproject.toml"), "."),
        (str(project_root / "LICENSE"), "."),
        (str(project_root / "CREDITS.md"), "."),
    ],
    binaries=[(str(ffmpeg_binary), "vendor")],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name="TDM-Dl",
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
    console=False, icon=str(ui_path / ("icon.icns" if sys.platform == "darwin" else "icon.ico")),
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="TDM-Dl")
if sys.platform == "darwin":
    app = BUNDLE(
        coll, name="TDM-Dl.app", icon=str(ui_path / "icon.icns"),
        bundle_identifier="com.tdm.downloader",
        info_plist={
            "CFBundleDisplayName": "TDM Downloader",
            "LSMinimumSystemVersion": "13.0",
            "CFBundleName": "TDM Downloader",
            "CFBundleShortVersionString": version,
            "CFBundleVersion": version,
        },
    )
