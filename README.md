<div align="center">

# TDM Downloader

**Your music. Your quality. Your collection.**

A desktop app for browsing TIDAL and saving music with a redesigned interface.
Available for **Windows · macOS Intel · Apple Silicon** with **English / ไทย** UI.

[![Release](https://img.shields.io/badge/release-0.34.3-35d9c8)](https://github.com/type00human-pixel/TDM-Dl/releases/tag/v0.34.3)
[![License](https://img.shields.io/badge/license-AGPL--3.0-blue)](LICENSE)
[![Support on Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20development-ff5e5b)](https://ko-fi.com/tdm_downloader)

[Download](#download) · [Watch the demo](#see-it-in-action) · [Features](#features) · [Filename tags](docs/filename-tags.md) · [Support](#support)

![TDM Downloader on Windows](docs/assets/windows-home.png)

</div>

## Download

**Latest: 0.34.3** — complete playlists, total duration, sortable release times, and a fix for missing artist biographies.

| Your computer | Download |
| --- | --- |
| Windows x64 | [Windows ZIP](https://github.com/type00human-pixel/TDM-Dl/releases/download/v0.34.3/TDM-Downloader-GUI-0.34.3-Windows-x86_64.zip) |
| Mac with an Intel processor | [macOS Intel ZIP](https://github.com/type00human-pixel/TDM-Dl/releases/download/v0.34.3/TDM-Downloader-GUI-0.34.3-macOS-x86_64.zip) |
| Mac with an Apple M-series chip | [Apple Silicon ZIP](https://github.com/type00human-pixel/TDM-Dl/releases/download/v0.34.3/TDM-Downloader-GUI-0.34.3-macOS-arm64.zip) |

**Python and FFmpeg are included** in the desktop downloads. No separate installation is needed.

- **macOS:** extract the ZIP and move `TDM-Dl.app` to Applications. Requires macOS 13 or newer. The app is ad-hoc signed, not Apple-notarized.
- **Windows:** extract the entire ZIP, keep the `TDM-Dl` folder together, and open `TDM-Dl.exe`. The app has no publisher certificate.
- Sign in using your own TIDAL account. Available media and quality depend on your account, subscription, and the source.

[All releases and checksums](https://github.com/type00human-pixel/TDM-Dl/releases) · [Downloads & optional support on Ko-fi](https://ko-fi.com/tdm_downloader)

## See it in action

[![Watch the 2-minute feature tour](docs/assets/video-cover.png)](https://github.com/type00human-pixel/TDM-Dl/releases/download/v0.34.3/TDM-Downloader-Feature-Tour-FullHD.mp4)

**[Watch / download the Full HD feature tour](https://github.com/type00human-pixel/TDM-Dl/releases/download/v0.34.3/TDM-Downloader-Feature-Tour-FullHD.mp4)** — connect your account, choose quality and format, configure artwork and lyrics, search for a track, and manage the queue.

Recorded from the real app. Private account details are hidden; browser authorization is omitted and an existing authorized session is resumed. The full-track ALAC download is real.

## Features

| Explore | Save | Make it yours |
| --- | --- | --- |
| Home, Explore, albums and playlists | Original audio or Apple Lossless (`.m4a`) | English and Thai UI |
| Search tracks, albums, artists, playlists and videos | Source quality shown separately from output format | Download folders and filename templates |
| Paste a TIDAL link or share/embed HTML | Video downloads and MP4 conversion | Cover artwork and lyrics options |
| Artist sections and a combined release table | Queue progress, pause/resume and cancellation | Embedded FFmpeg in desktop builds |
| Complete playlist track lists and total time | Sort release tables by date, title, quality and time | Explanations beneath settings |

ALAC preserves decoded audio; converting a lossy source to ALAC does not restore lost detail.

## Screenshots from real operating systems

These are native app captures using signed-out, isolated profiles. They are not mockups. The Windows capture uses a GitHub Windows Server 2022 runner; window decorations may differ on Windows 11. The Apple Silicon runner has a smaller display than the Intel Mac.

| Windows | macOS Intel | macOS Apple Silicon |
| --- | --- | --- |
| [![Windows](docs/assets/windows-home.png)](docs/assets/windows-home.png) | [![Mac Intel](docs/assets/macos-home.png)](docs/assets/macos-home.png) | [![Apple Silicon](docs/assets/apple-silicon-home.png)](docs/assets/apple-silicon-home.png) |

<details>
<summary>Preferences on Windows</summary>

![Preferences](docs/assets/windows-settings.png)

</details>

## Filename templates

Placeholders are **case-sensitive** and use names such as `{artist_name}`, `{album_title}` and `{album_track_num}`. CamelCase placeholders from other downloaders, such as `{ArtistName}` or `{TrackTitle}`, are not aliases in this app.

```text
Tracks/{artist_name} - {track_title}{track_explicit}
Albums/{album_artist}/{album_title}/{album_track_num}. {track_title}
Playlists/{playlist_name}/{list_pos}. {artist_name} - {track_title}
Videos/{artist_name} - {track_title}{track_explicit}
```

**[Supported tags, contexts and examples →](docs/filename-tags.md)**

## Run from source

Python **3.12 or 3.13** is required. Source installs need FFmpeg for audio/video conversion.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[gui]'
python -m tdm_dl.gui
```

On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell. After installation you can also use `tdm-dl-gui`. The classic interface is available with `python -m tdm_dl.gui --classic-ui`.

```sh
tdm-dl --help
tdm-dl dl https://tidal.com/browse/album/123456
tdm-dl cfg
```

Settings and saved account tokens are stored in `~/.config/tdm-dl` by default, or `$XDG_CONFIG_HOME/tdm-dl` when configured. Tokens are private; do not upload them or include them in bug reports.

For development, install `requirements-dev.txt`, then run `make test` and `make check`. See [native build instructions](docs/gui-builds.md).

## Support

TDM Downloader is free and open source. Contributions are optional and help with maintenance and development.

**[☕ Support TDM Downloader on Ko-fi](https://ko-fi.com/tdm_downloader)**

Found a problem? [Open an issue](https://github.com/type00human-pixel/TDM-Dl/issues) with your OS, CPU architecture, app version, steps to reproduce, and a log with account information removed.

## Credits & license

Maintained by **humantype00**, built upon **tidal-dl-ng** by **Robert Honz (exislow)** and its contributors. See [CREDITS.md](CREDITS.md).

Licensed under **AGPL-3.0-only**. Desktop ZIPs include the corresponding source and license notices. FFmpeg source, build options and its license are included as well. TDM Downloader is an independent project and is not affiliated with TIDAL.
