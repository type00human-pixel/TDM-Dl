# Native GUI builds

TDM Downloader 0.34.1 is distributed as a desktop GUI release.
Each OS/CPU needs its own executable build.

## Local builds

Use Python 3.13 for the native CPU, then run:

```sh
python -m pip install ".[gui]" "pyinstaller>=6,<7" "poetry>=2,<3"
python packaging/build_gui.py
```

Outputs are named `TDM-Downloader-GUI-VERSION-PLATFORM-ARCH.zip` in `dist/releases`.
The complete app folder, corresponding source, credits, license, instructions and
SHA-256 sidecar are included. FFmpeg 7.1.3 is built from pinned upstream source and bundled. Run `bash packaging/build_ffmpeg.sh` before building locally (MSYS2/MinGW64 on Windows). The ZIP includes its matching source, LGPL license and build options.

## Private GitHub builds

Upload the source to a private GitHub repository, including
`.github/workflows/build-gui.yml`. Go to Actions > Build desktop GUI (manual) > Run workflow.
The three jobs use native Intel macOS, Apple Silicon macOS and Windows x64 runners.
Download each successful job artifact and upload its inner distribution ZIP to Ko-fi.
No release or Ko-fi upload is automatic. Verify launch, login, and download behavior for each target before sharing its artifact.
Private repository Actions usage is subject to the account's included minutes and pricing.
No GitHub repository or remote workflow has been created or run by this setup.

Source repository privacy does not remove AGPL distribution obligations. Provide
the matching source archive to app recipients, as included in each distribution.

macOS packages are ad-hoc signed, not notarized. Windows packages do not have an
Authenticode publisher signature. Native build success does not replace runtime testing.

macOS GUI releases target macOS 13.0 and newer. PySide6 is pinned to 6.10.0 in both the GUI extra and build workflow. Every release must launch its actual main window and verify the WebEngine screen with an isolated config before it is packaged.
