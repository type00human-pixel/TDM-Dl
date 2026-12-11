"""Verify zoom shortcuts are blocked without blocking other input."""

import pytest
from PySide6 import QtCore, QtGui

from tdm_dl.desktop.zoom import ZoomLock


@pytest.mark.parametrize(
    ("key", "modifier", "blocked"),
    [
        (QtCore.Qt.Key.Key_Plus, QtCore.Qt.KeyboardModifier.ControlModifier, True),
        (QtCore.Qt.Key.Key_Minus, QtCore.Qt.KeyboardModifier.MetaModifier, True),
        (QtCore.Qt.Key.Key_0, QtCore.Qt.KeyboardModifier.MetaModifier, True),
        (QtCore.Qt.Key.Key_K, QtCore.Qt.KeyboardModifier.MetaModifier, False),
        (QtCore.Qt.Key.Key_Minus, QtCore.Qt.KeyboardModifier.NoModifier, False),
    ],
)
def test_zoom_shortcuts(key: QtCore.Qt.Key, modifier: QtCore.Qt.KeyboardModifier, blocked: bool) -> None:
    """Only modified zoom shortcuts are consumed."""
    lock = ZoomLock()
    event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, key, modifier)
    assert lock.eventFilter(lock, event) is blocked


def test_normal_scroll_still_works() -> None:
    """Only Ctrl-wheel/pinch is consumed, ordinary wheel scroll passes through."""
    lock = ZoomLock()
    for modifier in [QtCore.Qt.KeyboardModifier.NoModifier, QtCore.Qt.KeyboardModifier.ControlModifier]:
        event = QtGui.QWheelEvent(
            QtCore.QPointF(),
            QtCore.QPointF(),
            QtCore.QPoint(),
            QtCore.QPoint(0, 120),
            QtCore.Qt.MouseButton.NoButton,
            modifier,
            QtCore.Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        assert lock.eventFilter(lock, event) is (modifier == QtCore.Qt.KeyboardModifier.ControlModifier)
