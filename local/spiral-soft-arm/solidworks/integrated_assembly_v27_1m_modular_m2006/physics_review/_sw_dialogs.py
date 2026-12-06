"""READ THE TEXT OF THE DIALOGS SOLIDWORKS IS SHOWING.

Six modal dialogs are open ("SOLIDWORKS Design"), which is why the
launches produced no document: the importer is blocked on a dialog
that nobody answered. Reading their text tells us exactly what
SolidWorks is complaining about.
"""
from __future__ import annotations
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import win32gui
import win32process


def texts_of(hwnd, depth=0):
    out = []

    def callback(child, _):
        cls = win32gui.GetClassName(child)
        title = win32gui.GetWindowText(child)
        if title:
            out.append((depth, cls, title))
        out.extend(texts_of(child, depth + 1))

    try:
        win32gui.EnumChildWindows(hwnd, callback, None)
    except Exception:
        pass
    return out


def main() -> int:
    dialogs = []

    def callback(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        cls = win32gui.GetClassName(hwnd)
        title = win32gui.GetWindowText(hwnd)
        if cls == "#32770" and "SOLIDWORKS" in title:
            dialogs.append((hwnd, title))
        return

    win32gui.EnumWindows(callback, None)

    print("=" * 78)
    print("THE %d MODAL DIALOGS" % len(dialogs))
    print("=" * 78)
    for hwnd, title in dialogs:
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            pid = 0
        print()
        print("   the handle %s, the title %r, pid %s" % (hwnd, title, pid))
        for depth, cls, text in texts_of(hwnd):
            if cls in ("Static", "Button", "Edit"):
                print("      %s%-10s %s" % ("  " * depth, cls, text))
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
