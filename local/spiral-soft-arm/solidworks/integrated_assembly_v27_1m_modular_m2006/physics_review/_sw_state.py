"""WHAT IS SOLIDWORKS ACTUALLY DOING?

The launches produced no new document. The likeliest reasons:
  * a MODAL DIALOG is blocking the importer (the import options
    dialog, a licence prompt, a "first run" panel);
  * the STEP importer is genuinely failing.

This enumerates the windows belonging to the SLDWORKS process and
reports their titles and classes, and reads SolidWorks' own state
(the active document, the document count, the command-in-progress
flag).
"""
from __future__ import annotations
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import win32com.client
import win32gui
import win32process


def the_windows():
    out = []
    handles = []

    def callback(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        cls = win32gui.GetClassName(hwnd)
        if not title and cls in ("SWFrame",):
            return
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            pid = 0
        out.append((pid, cls, title))

    win32gui.EnumWindows(callback, None)
    return out


def main() -> int:
    print("=" * 78)
    print("THE VISIBLE WINDOWS")
    print("=" * 78)
    for pid, cls, title in the_windows():
        if cls in ("SWFrame", "SWDialog", "#32770", "AfxWnd", "MsoCommandBar") \
                or "SOLIDWORKS" in title.upper() or "SolidWorks" in title:
            print("   pid %-6d %-22s %s" % (pid, cls, title))
    print()

    print("=" * 78)
    print("SOLIDWORKS' OWN STATE")
    print("=" * 78)
    try:
        sw = win32com.client.GetActiveObject("SldWorks.Application")
        print("   attached")
    except Exception as exc:
        print("   cannot attach: %s" % exc)
        return 1

    for name, call in (
            ("the revision number", lambda: sw.RevisionNumber),
            ("the visible flag", lambda: sw.Visible),
            ("the document count", lambda: sw.GetNumDocuments()),
            ("the active document", lambda: sw.ActiveDoc),
            ("the command in progress", lambda: sw.CommandInProgress),
            ("the active configuration", lambda: sw.ActiveConfiguration),
    ):
        try:
            value = call()
            try:
                value = value() if callable(value) else value
            except Exception:
                pass
            print("   %-26s %s" % (name, value))
        except Exception as exc:
            print("   %-26s raised: %s" % (name, exc))

    # the document list, both ways
    print()
    try:
        doc = sw.GetFirstDocument()
        n = 0
        while doc is not None:
            n += 1
            try:
                print("   the document %d: %s (%s)"
                      % (n, doc.GetTitle(), doc.GetType()))
            except Exception as exc:
                print("   the document %d: (the title raised: %s)" % (n, exc))
            try:
                doc = sw.GetNextDocument(doc)
            except Exception:
                break
        print("   %d documents" % n)
    except Exception as exc:
        print("   the document walk raised: %s" % exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
