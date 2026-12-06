"""FIND THE RIGHT SOLIDWORKS INSTANCE IN THE RUNNING OBJECT TABLE.

`win32com.client.GetActiveObject("SldWorks.Application")` looks the
class up in the Running Object Table and returns the FIRST match. When
SolidWorks has been started several times (which this workflow does),
that is not necessarily the instance holding the document -- and when
the ROT entry has not been refreshed yet, it returns nothing at all
("SOLIDWORKS never registered").

So this module enumerates the ROT directly, and for each candidate
instance reads the frame title of its window, so the instance that
actually holds a given document can be selected.

It is also the fallback for the measurement: if the ROT yields a
usable instance, `GetBodies2` gives SolidWorks' own volume.
"""
from __future__ import annotations
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import pythoncom
import win32com.client
import win32gui


def the_rot_classes():
    """Every class name registered in the Running Object Table."""
    out = []
    try:
        pythoncom.CoInitialize()
    except Exception:
        pass
    enum = pythoncom.GetRunningObjectTable()
    for moniker in enum:
        try:
            # GetDisplayName needs (bindctx, moniker) in this pywin32
            display = moniker.GetDisplayName(pythoncom.Empty, 0)
        except Exception:
            try:
                display = moniker.GetDisplayName()
            except Exception:
                continue
        try:
            obj = win32com.client.GetObject(moniker)
        except Exception:
            continue
        cls = type(obj).__name__
        try:
            cls = obj.__class__.__name__
        except Exception:
            pass
        out.append((display, cls, obj))
    return out


def the_solidworks_instances():
    """Every live SolidWorks application object, with the title of its
    main frame window."""
    out = []
    for display, cls, obj in the_rot_classes():
        if "sldworks" not in cls.lower() and "sldworks" not in display.lower():
            continue
        title = ""
        try:
            for hwnd, visible, wcls, wtitle in _windows():
                if visible and wcls.startswith("Afx:") and "SOLIDWORKS" in wtitle:
                    title = wtitle
                    break
        except Exception:
            pass
        out.append((display, cls, obj, title))
    return out


def _windows():
    out = []

    def callback(hwnd, _):
        out.append((hwnd, win32gui.IsWindowVisible(hwnd),
                    win32gui.GetClassName(hwnd),
                    win32gui.GetWindowText(hwnd)))
    win32gui.EnumWindows(callback, None)
    return out


def the_instance_holding(stem):
    """The SolidWorks instance whose frame title mentions `stem`."""
    best = None
    for display, cls, obj, title in the_solidworks_instances():
        if stem and stem in title:
            best = obj
            break
        if best is None:
            best = obj
    return best


def main() -> int:
    print("=" * 78)
    print("THE RUNNING OBJECT TABLE")
    print("=" * 78)
    try:
        rows = the_rot_classes()
        print("   %d entries" % len(rows))
        for display, cls, obj in rows:
            if "solidworks" in display.lower() or "sldworks" in cls.lower():
                print("   %-40s %s" % (display[:40], cls))
    except Exception as exc:
        print("   the ROT enumeration raised: %s" % exc)

    print()
    print("=" * 78)
    print("THE SOLIDWORKS INSTANCES")
    print("=" * 78)
    try:
        instances = the_solidworks_instances()
        print("   %d SolidWorks instances" % len(instances))
        for display, cls, obj, title in instances:
            print("   %s" % (title or "(no frame title)"))
            try:
                docs = []
                doc = obj.GetFirstDocument
                if callable(doc):
                    doc = doc()
                while doc is not None:
                    docs.append(doc)
                    doc = obj.GetNextDocument(doc)
                print("      %d documents: %s"
                      % (len(docs), [d.GetTitle() for d in docs]))
            except Exception as exc:
                print("      the document walk raised: %s" % exc)
    except Exception as exc:
        print("   the instance listing raised: %s" % exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
