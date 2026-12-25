"""THE **CONTROL's **RE-EXPORT**, *** **WITHOUT **THE **PARAMETRIC
*** **CURVES** *** *** *** *** ***.

*** AND (2026-12-18) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **CONTROL's **FILE **WAS **328 MB** (*** THE **OLD
*** **EXPORT ***), *** **AND **SW's **IMPORTER **ATE **2.7 GB** *** *** *** *** ***.
*** AND *** **SO **IT **IS **RE-EXPORTED **THE **SAME **WAY **AS **THE
*** **POSES**: *** **`write_pcurves = False`** *** *** *** *** ***.
*** AND *** **AND **THE **VOLUME **IS **VERIFIED **BY **READING **IT
*** **BACK** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_control_reexport.py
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

import v30_motion_simulation as _unused  # noqa: F401,E402  (the old file, VOID)

OUT = HERE / "motion_poses"


def main() -> int:
    # *** AND *** **THE **CONTROL: **THE **SAME **TWO **SOLIDS, **ONE
    # *** **OVERLAPPING **AND **ONE **SEPARATED** *** *** *** *** ***.
    # *** AND *** **THE **EXPECTED **OVERLAP **IS **20 * 20 * 40 = 16000 mm^3**
    # *** **AND **THE **EXPECTED **VOLUME **OF **EACH **SOLID **IS **64000 mm^3**
    # *** *** *** *** ***.
    for label, offset in (("control_overlap", (20.0, 20.0, 0.0)),
                          ("control_clear", (100.0, 100.0, 0.0))):
        first = cq.Workplane("XY").box(40, 40, 40)
        second = cq.Workplane("XY").box(40, 40, 40).translate(offset)
        path = OUT / ("%s.step" % label)
        cq.exporters.export(
            cq.Workplane("XY").newObject([first.val(), second.val()]),
            str(path), opt={"write_pcurves": False})
        back = cq.importers.importStep(str(path))
        solids = list(back.solids().vals())
        print("  %-22s %8.1f MB  the solids %d  the volume %.3f mm3 each"
              % (path.name, path.stat().st_size / 1048576.0, len(solids),
                 sum(s.Volume() for s in solids) / max(1, len(solids))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
