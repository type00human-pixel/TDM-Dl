"""Offline startup check used by release builds with isolated configuration."""

import json
import os
from pathlib import Path

from PySide6 import QtCore, QtWidgets
from PySide6.QtWebEngineWidgets import QWebEngineView

from tdm_dl.helper.path import resource_path


def check_window(app: QtWidgets.QApplication, window: QtWidgets.QMainWindow) -> None:
    """Check the real main window and WebEngine UI, not only imported modules."""
    report = Path(os.environ["TDM_SMOKE_REPORT"])
    view = window.centralWidget()
    if not isinstance(view, QWebEngineView):
        app.exit(1)
        return

    url = QtCore.QUrl.fromLocalFile(resource_path("tdm_dl/ui/web/index.html"))
    url.setFragment("settings")
    view.setUrl(url)

    def finish(code: int) -> None:
        window.close()
        pool = getattr(window, "threadpool", None)
        if isinstance(pool, QtCore.QThreadPool):
            pool.waitForDone(5000)
        app.exit(code)

    def done(ready: object) -> None:
        if ready:
            report.write_text(json.dumps({"ui_ready": True, "qt": QtCore.qVersion()}))
            finish(0)
        else:
            QtCore.QTimer.singleShot(500, probe)

    def probe() -> None:
        view.page().runJavaScript(
            "Boolean(document.querySelector('aside .brand') && document.querySelector('header input'))", done
        )

    QtCore.QTimer.singleShot(1000, probe)
    QtCore.QTimer.singleShot(30000, lambda: finish(1))
