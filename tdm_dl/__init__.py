"""Application identity and local version information for TDM Downloader."""

import sys
import tomllib
from importlib import metadata
from pathlib import Path
from typing import Any

from tdm_dl.model.meta import ProjectInformation, ReleaseLatest

APP_NAME: str = "TDM Downloader"
PACKAGE_NAME: str = "tdm_dl"
DISTRIBUTION_NAME: str = "tdm-dl"
CONFIG_NAME: str = "tdm-dl"


def metadata_project() -> ProjectInformation:
    """Read local project metadata without contacting a release service.

    Returns:
        ProjectInformation: Installed or bundled application version with no remote repository.
    """
    for directory in Path(__file__).resolve().parents[:3]:
        project_file: Path = directory / "pyproject.toml"
        if not project_file.is_file():
            continue
        try:
            with project_file.open("rb") as project_stream:
                project: dict[str, Any] = tomllib.load(project_stream).get("project", {})
            if project.get("name") == DISTRIBUTION_NAME:
                return ProjectInformation(version=str(project["version"]), repository_url="")
        except (OSError, KeyError, tomllib.TOMLDecodeError):
            continue
    try:
        version: str = metadata.version(DISTRIBUTION_NAME)
    except metadata.PackageNotFoundError:
        version = "0.34.4"
    return ProjectInformation(version=version, repository_url="")


def version_app() -> str:
    """Return the local application version as a str."""
    return metadata_project().version


def repository_url() -> str:
    """Return an empty str while no TDM repository is configured."""
    return ""


def repository_path() -> str:
    """Return an empty str while no TDM repository is configured."""
    return ""


def latest_version_information() -> ReleaseLatest:
    """Return local ReleaseLatest information while remote updates are disconnected."""
    return ReleaseLatest(
        version=f"v{version_app()}",
        url="",
        release_info="Automatic update checks are not configured for TDM Downloader.",
    )


def name_package() -> str:
    """Return the importable package name as a str."""
    return PACKAGE_NAME


def is_dev_env() -> bool:
    """Return bool indicating whether execution uses unbundled source code."""
    return not hasattr(sys, "_MEIPASS") and "__compiled__" not in globals()


def name_app() -> str:
    """Return the stable configuration directory name as a str."""
    return CONFIG_NAME


__name_display__: str = name_app()
__version__: str = version_app()


def update_available() -> tuple[bool, ReleaseLatest]:
    """Return a disabled update result without making a network request.

    Returns:
        tuple[bool, ReleaseLatest]: False and local version information.
    """
    return False, latest_version_information()
