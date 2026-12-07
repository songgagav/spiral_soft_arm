"""THE INTERFERENCE ROUTE THAT WORKS BY LATE BINDING.

`ToolsCheckInterference2` takes five arguments, two of which are OUT
parameters (`out PComp`, `out PFace`), and pywin32 late binding cannot
marshal those -- it raises `DISP_E_PARAMNOTOPTIONAL`.  The older
`ToolsCheckInterference` takes three, all by value, so it CAN be called.

This tries, on every open assembly document:
  * `ToolsCheckInterference(n, comps, coincident)` -- the count
  * the manager's `GetInterferenceCount`
and reports which one saw the control's known 4000 mm^3 overlap.
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v30_sw_hardware_feasibility import (  # noqa: E402
    attach_com, get_documents, get_title, handle_dialogs, kill_solidworks,
    measure, start_solidworks, wait_for_import,
)


def try_all(doc, label):
    print("\n=== %s" % label)
    comps = None
    for arg in (False, True):
        try:
            comps = doc.GetComponents(arg)
            if callable(comps):
                comps = comps()
            if comps:
                break
        except Exception as exc:
            print("    GetComponents(%s) raised %s" % (arg, exc))
    if not comps:
        print("    NO COMPONENTS")
        return None
    print("    the component count = %d" % len(comps))
    for c in comps:
        try:
            print("      the component: %s" % c.Name2)
        except Exception:
            pass

    # ---- ROUTE 1: the three-argument call ----
    result = None
    try:
        result = doc.ToolsCheckInterference(len(comps), list(comps), False)
        print("    ToolsCheckInterference -> %r" % (result,))
    except Exception as exc:
        print("    ToolsCheckInterference raised %s" % exc)
    try:
        result = doc.ToolsCheckInterference(len(comps), list(comps), True)
        print("    ToolsCheckInterference(coincident) -> %r" % (result,))
    except Exception as exc:
        print("    ToolsCheckInterference(coincident) raised %s" % exc)

    # ---- ROUTE 2: the manager ----
    try:
        mgr = doc.InterferenceDetectionManager
        if mgr is None:
            print("    the manager -> None")
        else:
            for name, value in (
                    ("TreatCoincidenceAsInterference", True),
                    ("TreatSubAssembliesAsComponents", True),
                    ("IncludeMultibodyPartInterferences", True),
                    ("IgnoreHiddenBodies", False),
                    ("ShowIgnoredInterferences", False)):
                try:
                    setattr(mgr, name, value)
                except Exception as exc:
                    print("        the setting %s raised %s" % (name, exc))
            for getter in ("GetInterferenceCount",):
                try:
                    count = getattr(mgr, getter)
                    if callable(count):
                        count = count()
                    print("    the manager's COUNT = %r" % (count,))
                except Exception as exc:
                    print("    the manager's %s raised %s" % (getter, exc))
            try:
                ints = mgr.GetInterferences
                if callable(ints):
                    ints = ints()
                print("    the manager's INTERFERENCES = %d" % (len(ints) if ints else 0))
                for i, it in enumerate(ints or []):
                    try:
                        print("       [%d] the volume = %r" % (i, it.Volume))
                    except Exception as exc:
                        print("       [%d] raised %s" % (i, exc))
            except Exception as exc:
                print("    the manager's GetInterferences raised %s" % exc)
    except Exception as exc:
        print("    the manager raised %s" % exc)
    return result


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
    for d in get_documents(sw):
        try_all(d, get_title(d))
    kill_solidworks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
