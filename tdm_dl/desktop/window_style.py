"""Native macOS window styling while retaining standard window controls."""

import ctypes
import sys
from typing import Any


def blend_titlebar(window: Any) -> None:
    """Blend the native title bar into the dark desktop background on macOS."""
    if sys.platform != "darwin":
        return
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
    boolean(native, objc.sel_registerName(b"setTitlebarAppearsTransparent:"), True)
    integer(native, objc.sel_registerName(b"setTitleVisibility:"), 1)
    color = color_call(objc.objc_getClass(b"NSColor"), objc.sel_registerName(b"colorWithWhite:alpha:"), 5 / 255, 1)
    object_call(native, objc.sel_registerName(b"setBackgroundColor:"), color)
