"""Native macOS window styling while retaining standard window controls."""

import ctypes
import sys
from typing import Any

from PySide6 import QtCore, QtGui, QtWidgets


class WindowDragStrip(QtWidgets.QWidget):
    """Reserve a slim non-interactive area for native window movement."""

    def __init__(self, window: QtWidgets.QWidget) -> None:
        """Create an invisible drag strip without covering native controls."""
        super().__init__(window)
        self.setObjectName("window-drag-strip")
        window.installEventFilter(self)
        self._position()
        self.show()
        self.raise_()

    def _position(self) -> None:
        """Follow the top edge while leaving traffic-light buttons accessible."""
        window = self.parentWidget()
        if window:
            self.setGeometry(90, 0, max(0, window.width() - 90), 24)

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        """Update the drag area when the main window is resized."""
        if event.type() == QtCore.QEvent.Type.Resize:
            self._position()
        return False

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        """Delegate movement to macOS instead of manually changing position."""
        window = self.window().windowHandle()
        if event.button() == QtCore.Qt.MouseButton.LeftButton and window:
            window.startSystemMove()
            event.accept()
        else:
            super().mousePressEvent(event)


def blend_titlebar(window: Any) -> None:
    """Blend the native title bar into the dark desktop background on macOS."""
    if sys.platform != "darwin" or QtGui.QGuiApplication.platformName() != "cocoa":
        return
    if not window.findChild(WindowDragStrip):
        WindowDragStrip(window)
    objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
    objc.sel_registerName.argtypes = [ctypes.c_char_p]
    objc.sel_registerName.restype = ctypes.c_void_p
    objc.objc_getClass.argtypes = [ctypes.c_char_p]
    objc.objc_getClass.restype = ctypes.c_void_p
    pointer = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
    boolean = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool)(("objc_msgSend", objc))
    integer = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)(("objc_msgSend", objc))
    color_call = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_double, ctypes.c_double)(
        ("objc_msgSend", objc)
    )
    object_call = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
    native = pointer(int(window.winId()), objc.sel_registerName(b"window"))
    if not native:
        return
    mask = ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
    integer(
        native, objc.sel_registerName(b"setStyleMask:"), mask(native, objc.sel_registerName(b"styleMask")) | (1 << 15)
    )
    boolean(native, objc.sel_registerName(b"setMovableByWindowBackground:"), True)
    boolean(native, objc.sel_registerName(b"setTitlebarAppearsTransparent:"), True)
    integer(native, objc.sel_registerName(b"setTitleVisibility:"), 1)
    color = color_call(objc.objc_getClass(b"NSColor"), objc.sel_registerName(b"colorWithWhite:alpha:"), 5 / 255, 1)
    object_call(native, objc.sel_registerName(b"setBackgroundColor:"), color)
