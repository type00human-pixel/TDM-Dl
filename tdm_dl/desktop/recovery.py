"""Offline download gate and privacy-preserving diagnostic counts."""

import socket
import threading
from collections import Counter
from typing import Any

from tdm_dl.constants import QueueDownloadStatus


def reachable() -> bool:
    """Probe only the provider endpoint, without credentials or media identifiers."""
    try:
        with socket.create_connection(("api.tidal.com", 443), timeout=3):
            return True
    except OSError:
        return False


class ConnectionGate:
    """Coordinate reconnect probes separately from the user's manual pause."""

    def __init__(self) -> None:
        self.offline = threading.Event()
        self.probe = threading.Lock()

    def wait(self, dl: Any, stop: threading.Event | None, failed: bool = False) -> bool:
        """Hold workers after network loss until restored, stopped or aborted."""
        if failed and not self.offline.is_set():
            if reachable():
                return False
            self.offline.set()
        while not dl.event_abort.is_set() and not (stop and stop.is_set()):
            if not self.offline.is_set():
                if dl.event_run.is_set():
                    return True
            elif self.probe.acquire(blocking=False):
                try:
                    if reachable():
                        self.offline.clear()
                    else:
                        for _ in range(12):
                            if dl.event_abort.wait(0.25) or (stop and stop.is_set()):
                                return False
                finally:
                    self.probe.release()
                continue
            dl.event_abort.wait(0.25)
        return False


def diagnostics(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Only serialize fixed categories and counts. Never export raw logs or input strings."""
    counts: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    allowed = {
        "Insufficient disk space",
        "Folder access denied",
        "Stream unavailable",
        "File or network error",
        "Rate limited",
        "Atmos stream unavailable",
        "Cannot verify Dolby Atmos",
        "Conversion failed",
        "Connection interrupted",
    }
    for job in snapshot["items"]:
        for row in job.get("tracks") or [job]:
            status = next((value.name for value in QueueDownloadStatus if value == row.get("status")), "Other")
            counts[status] += 1
            if row.get("error"):
                reason = row["error"]
                errors[reason if reason in allowed else "Transfer failed"] += 1
    return {"schema": 1, "counts": dict(counts), "errors": dict(errors), "offline": bool(snapshot.get("offline"))}
