"""Read stable desktop releases from the project's public GitHub repository."""

import platform
import re
from typing import Any

import requests

from tdm_dl import metadata_project
from tdm_dl.constants import REQUESTS_TIMEOUT_SEC

RELEASES_URL = "https://github.com/type00human-pixel/TDM-Dl/releases/latest"


def check_update() -> dict[str, Any]:
    """Return the latest stable version and a matching platform download URL."""
    current: str = metadata_project().version
    with requests.get(
        "https://api.github.com/repos/type00human-pixel/TDM-Dl/releases/latest",
        headers={"Accept": "application/vnd.github+json"},
        timeout=REQUESTS_TIMEOUT_SEC,
    ) as response:
        response.raise_for_status()
        release: Any = response.json()
    latest: str = str(release.get("tag_name", "")).removeprefix("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", latest):
        message: str = "The latest release has an unsupported version number."
        raise ValueError(message)
    available: bool = tuple(map(int, latest.split("."))) > tuple(map(int, current.split(".")))
    machine: str = platform.machine().lower()
    suffix: str = ""
    if platform.system() == "Darwin":
        suffix = "macOS-arm64.zip" if machine in ("arm64", "aarch64") else "macOS-x86_64.zip"
    elif platform.system() == "Windows" and machine in ("amd64", "x86_64"):
        suffix = "Windows-x86_64.zip"
    download: str = RELEASES_URL
    for asset in release.get("assets", []):
        url: str = asset.get("browser_download_url", "")
        if (
            suffix
            and asset.get("name", "").endswith(suffix)
            and url.startswith("https://github.com/type00human-pixel/TDM-Dl/releases/download/")
        ):
            download = url
            break
    return {"current": current, "latest": latest, "available": available, "url": download}
