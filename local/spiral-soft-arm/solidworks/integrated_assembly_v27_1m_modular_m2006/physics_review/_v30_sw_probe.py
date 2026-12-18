"""THE **VALIDATION **PROBE**: *** **DOES **THE **SW **INTEROP **PATH
*** **ACTUALLY **WORK** *** *** *** *** ***.

*** AND (2026-12-18) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **REAL **POSED **FILES **ARE **328 MB **EACH**, *** **AND
*** *** **SW's **IMPORTER **ATE **2.7 GB **ON **ONE **OF **THEM** *** *** *** *** ***.
*** AND *** **SO **THE **API's **MUST **BE **PROVEN **ON **A **SMALL
*** **FILE **FIRST** *** **-- **OTHERWISE **A **CRASH **AND **A **BUG
*** **LOOK **THE **SAME** *** *** *** *** ***.
*** AND *** **AND **THE **PROBE **CARRIES **A **DELIBERATE **OVERLAP**,
*** **SO **IT **ALSO **PROVES **THAT **SW's **ENGINE **FIRES** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_sw_probe.py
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
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402

OUT = HERE / "motion_poses"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    # *** AND *** **TWO **BOXES **THAT **OVERLAP** *** *** *** *** ***.
    a = cq.Workplane("XY").box(20, 20, 20)
    b = cq.Workplane("XY").box(20, 20, 20).translate((10, 0, 0))
    path = OUT / "probe_overlap.step"
    cq.exporters.export(cq.Workplane("XY").newObject([a.val(), b.val()]),
                        str(path))
    print("  wrote %s (%d bytes)" % (path.name, path.stat().st_size))
    # *** AND *** **TWO **BOXES **THAT **DO **NOT** *** *** *** *** ***.
    c = cq.Workplane("XY").box(20, 20, 20)
    d = cq.Workplane("XY").box(20, 20, 20).translate((50, 0, 0))
    path2 = OUT / "probe_clear.step"
    cq.exporters.export(cq.Workplane("XY").newObject([c.val(), d.val()]),
                        str(path2))
    print("  wrote %s (%d bytes)" % (path2.name, path2.stat().st_size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
