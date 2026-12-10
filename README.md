# TDM Downloader

A desktop music browser and downloader for TIDAL, with English and Thai interface languages.

## Run from source

Python 3.12 or 3.13 is required. FFmpeg is required for Apple Lossless conversion and video conversion.

```sh
cd /path/to/TDM-Dl
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[gui]'
python -m tdm_dl.gui
```

After installation, the desktop command is also available:

```sh
tdm-dl-gui
```

You can also double-click `run-tdm.command` on macOS. After moving the checkout, recreate `.venv` using the commands above because virtual environments contain absolute paths.

The classic interface remains available with `python -m tdm_dl.gui --classic-ui`.

## Command line

```sh
tdm-dl --help
tdm-dl dl https://tidal.com/browse/album/123456
tdm-dl cfg
```

You can also run `python -m tdm_dl.cli`. Downloading requires your TIDAL account and access to the requested media.

## Desktop features

- Home, search, Explore, saved collections, and a download queue.
- Artist sections and a combined release table, with sortable columns and quality filters.
- Direct navigation from TIDAL links and pasted share/embed HTML.
- Source quality shown separately from the saved audio format; optional Apple Lossless output.
- English/Thai settings and help; music titles and editorial content keep their original language.

## Configuration

Settings and account tokens live in `~/.config/tdm-dl`, or `$XDG_CONFIG_HOME/tdm-dl` when configured. On first use, existing legacy settings and tokens are copied to this directory without replacing existing TDM files. Originals remain available as backups. Tokens are private and must never be committed.

## Development

```sh
python -m pip install -r requirements-dev.txt
make test
make check
```

Source layout:

- `tdm_dl/desktop/`: local Qt bridge, account coordination, and share-link parsing.
- `tdm_dl/ui/web/`: bundled HTML, CSS, JavaScript, and branding.
- `tdm_dl/gui.py`: native controller and classic interface.
- `tdm_dl/download.py`, `model/`, `helper/`: download processing, models, and shared utilities.
- `packaging/`: portable application build specification.
- `tests/`: offline regression tests and frontend checks.

Build a standalone desktop app with `make app`. No publishing, upstream update server, GitHub Actions, GitLab pipeline, or Git remote is configured. New hosting can be configured later.

See [CREDITS.md](CREDITS.md) and [LICENSE](LICENSE) for original authorship and licensing. TDM Downloader retains the AGPL-3.0-only license.
