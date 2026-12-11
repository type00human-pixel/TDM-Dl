"""Native drag-strip interaction coverage."""

from unittest.mock import patch

from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from tdm_dl.desktop.window_style import WindowDragStrip


def test_drag_strip_moves_window_and_follows_resize() -> None:
    """The reserved strip starts native dragging and leaves controls clear."""
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = QtWidgets.QWidget()
    window.resize(1000, 700)
    strip = WindowDragStrip(window)
    window.show()
    app.processEvents()
    assert strip.geometry() == QtCore.QRect(90, 0, 910, 24)
    with patch.object(QtGui.QWindow, "startSystemMove", return_value=True) as move:
        QtTest.QTest.mouseClick(strip, QtCore.Qt.MouseButton.LeftButton)
        move.assert_called_once()
    window.resize(1200, 700)
    app.processEvents()
    assert strip.width() == 1110
    window.close()
