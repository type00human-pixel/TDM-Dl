"""Keep the desktop interface at its designed browser zoom level."""

from PySide6 import QtCore, QtGui


class ZoomLock(QtCore.QObject):
    """Block browser zoom gestures while allowing normal scrolling and shortcuts."""

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        """Consume pinch, smart zoom, and modified browser zoom input."""
        modifiers = QtCore.Qt.KeyboardModifier.ControlModifier | QtCore.Qt.KeyboardModifier.MetaModifier
        if isinstance(event, QtGui.QNativeGestureEvent):
            return event.gestureType() in (
                QtCore.Qt.NativeGestureType.ZoomNativeGesture,
                QtCore.Qt.NativeGestureType.SmartZoomNativeGesture,
            )
        if isinstance(event, QtGui.QWheelEvent):
            return bool(event.modifiers() & modifiers)
        return (
            isinstance(event, QtGui.QKeyEvent)
            and bool(event.modifiers() & modifiers)
            and event.key()
            in (QtCore.Qt.Key.Key_Plus, QtCore.Qt.Key.Key_Equal, QtCore.Qt.Key.Key_Minus, QtCore.Qt.Key.Key_0)
        )
