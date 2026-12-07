"""WHY DOES THE INTERFERENCE COUNT COME BACK ZERO?

The negative control has TWO SOLIDS WITH A KNOWN 4000 mm3 OVERLAP, and
SolidWorks' own manager reports zero.  So the manager being asked is
not the one that detects anything.  This prints, for every open
document: its title, its type, whether the manager can be reached, and
what the count is.  It also tries the older ToolsCheckInterference2
route, which is the one the repo's SwTool6.cs used.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import win32com.client

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v30_sw_hardware_feasibility import (  # noqa: E402
    attach_com, find_doc, get_documents, get_title, handle_dialogs,
    kill_solidworks, measure, start_solidworks, wait_for_import,
)


def main() -> int:
    step = Path(sys.argv[1]).resolve()
    kill_solidworks()
    start_solidworks(step)
    sw = attach_com()
    if sw is None:
        print("cannot attach")
        return 1
    stem = step.stem
    print(wait_for_import(sw, stem))

    print("\n=== EVERY OPEN DOCUMENT ===")
    for d in get_documents(sw):
        title = get_title(d)
        print("\n--- %r" % title)
        try:
            print("    the type = %s" % d.GetType)
        except Exception as exc:
            print("    the type raised %s" % exc)
        try:
            print("    the volume = %.3f mm3" % (measure(d).get("volume_mm3") or 0.0))
        except Exception as exc:
            print("    the measure raised %s" % exc)
        try:
            mgr = d.InterferenceDetectionManager
            print("    the manager -> %r" % (mgr,))
            if mgr is not None:
                for name, value in (
                        ("TreatCoincidenceAsInterference", False),
                        ("TreatSubAssembliesAsComponents", True),
                        ("IncludeMultibodyPartInterferences", True),
                        ("IgnoreHiddenBodies", False),
                        ("ShowIgnoredInterferences", False)):
                    try:
                        setattr(mgr, name, value)
                    except Exception as exc:
                        print("        the setting %s raised %s" % (name, exc))
                try:
                    count = mgr.GetInterferenceCount
                    if callable(count):
                        count = count()
                    print("    the COUNT = %r" % (count,))
                except Exception as exc:
                    print("    GetInterferenceCount raised %s" % exc)
                try:
                    ints = mgr.GetInterferences
                    if callable(ints):
                        ints = ints()
                    print("    the INTERFERENCES = %d" % (len(ints) if ints else 0))
                    for i, it in enumerate(ints or []):
                        try:
                            print("       [%d] the volume = %r  the parts = %r"
                                  % (i, it.Volume, it.GetComponentCount))
                        except Exception as exc:
                            print("       [%d] raised %s" % (i, exc))
                except Exception as exc:
                    print("    GetInterferences raised %s" % exc)
        except Exception as exc:
            print("    the manager raised %s" % exc)
        # the older route
        # *** AND **GETCOMPONENTS **TAKES **AN **ARGUMENT **ON **THIS **BUILD**, *** **AND
        # *** *** *** *** *** **WITHOUT **IT **COM **RAISES **`DISP_E_PARAMNOTOPTIONAL`** *** *** *** *** ***.
        try:
            comps = d.GetComponents(False)
            if callable(comps):
                comps = comps()
            print("    the component count = %d" % (len(comps) if comps else 0))
        except Exception as exc:
            comps = None
            print("    GetComponents raised %s" % exc)
        if comps:
            try:
                r = d.ToolsCheckInterference2(
                    len(comps), list(comps), False)
                print("    ToolsCheckInterference2 -> %r" % (r,))
            except Exception as exc:
                print("    ToolsCheckInterference2 raised %s" % exc)

        # *** AND **THE **MANAGER **NEEDS **ITS **OWN **RUN**, *** **AND **THE **DOCUMENT **MUST
        # *** *** *** *** *** **BE **THE **ONE **THAT **HAS **THE **COMPONENTS** *** *** *** *** ***.
        try:
            mgr = d.InterferenceDetectionManager
            if mgr is not None:
                try:
                    mgr.Update()
                except Exception as exc:
                    print("    the manager's Update raised %s" % exc)
                try:
                    print("    the manager's component count = %r"
                          % (mgr.GetComponentCount,))
                except Exception as exc:
                    print("    the manager's GetComponentCount raised %s" % exc)
        except Exception as exc:
            print("    the manager raised %s" % exc)

    kill_solidworks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
