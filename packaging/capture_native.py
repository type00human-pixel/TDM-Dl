"""Capture the real desktop UI on its native operating system using isolated settings."""

import json
import os
import platform
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUTPUT = Path(os.environ.get("TDM_CAPTURE_DIR", str(ROOT / "artifacts/native-screenshots")))
OUTPUT.mkdir(parents=True, exist_ok=True)
PROFILE = tempfile.TemporaryDirectory(prefix="tdm-screenshot-")
os.environ["XDG_CONFIG_HOME"] = PROFILE.name


def _load_ui():
    """Load Qt after isolating the profile and enable shared contexts before GUI imports."""
    from PySide6 import QtCore, QtWidgets
    from PySide6.QtWebEngineWidgets import QWebEngineView

    QtCore.QCoreApplication.setAttribute(QtCore.Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    import qdarktheme

    from tdm_dl.desktop.bridge import install_web_ui
    from tdm_dl.gui import MainWindow

    return QtCore, QtWidgets, QWebEngineView, qdarktheme, MainWindow, install_web_ui


QtCore, QtWidgets, QWebEngineView, qdarktheme, MainWindow, install_web_ui = _load_ui()
app = QtWidgets.QApplication([])
app.setApplicationName("TDM Downloader")
qdarktheme.setup_theme(additional_qss="QToolTip { border: 0px; }")
window = MainWindow(defer_login=True)
install_web_ui(window)
window.resize(1440, 900)
window.show()
central_widget = window.centralWidget()
web_ready = isinstance(central_widget, QWebEngineView)
if not web_ready:
    message = "The desktop WebEngine view was not initialized"
    raise RuntimeError(message)
view = central_widget
shots = []
routes = ["settings", "home"]
index = 0


def finish(code=0):
    window.close()
    window.threadpool.waitForDone(5000)
    (OUTPUT / "capture.json").write_text(
        json.dumps(
            {
                "os": platform.platform(),
                "architecture": platform.machine(),
                "qt": QtCore.qVersion(),
                "credentials": "Isolated signed-out profile",
                "shots": shots,
            },
            indent=2,
        )
    )
    app.exit(code)


def capture():
    global index
    name = routes[index]
    pixmap = window.grab()
    if pixmap.isNull() or not pixmap.save(str(OUTPUT / (name + ".png"))):
        finish(1)
        return
    frame = window.frameGeometry()
    screen = window.screen()
    desktop = screen.grabWindow(0, frame.x(), frame.y(), frame.width(), frame.height())
    has_frame = not desktop.isNull() and desktop.save(str(OUTPUT / (name + "-desktop.png")))
    shots.append({"page": name, "client_size": [pixmap.width(), pixmap.height()], "desktop_capture": bool(has_frame)})
    index += 1
    if index == len(routes):
        finish()
    else:
        navigate()


def navigate():
    view.page().runJavaScript("location.hash=" + json.dumps(routes[index]))
    QtCore.QTimer.singleShot(10000, capture)


def ready(value):
    if value:
        navigate()
    else:
        QtCore.QTimer.singleShot(500, probe)


def probe():
    view.page().runJavaScript(
        "Boolean(document.querySelector('aside .brand') && document.querySelector('header input'))", ready
    )


QtCore.QTimer.singleShot(1000, probe)
QtCore.QTimer.singleShot(90000, lambda: finish(1))
sys.exit(app.exec())
