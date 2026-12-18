"""THE **POSES' **RE-EXPORT**, *** **WITHOUT **THE **PARAMETRIC **CURVES** *** *** *** *** ***.

*** AND (2026-12-18) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **POSED **FILES **WERE **328 MB **EACH**, *** **AND
*** **SOLIDWORKS's **IMPORTER **ATE **2.7 GB **ON **ONE **OF **THEM**,
*** **AND **THE **MACHINE **HAS **ONLY **15.4 GB** *** *** *** *** ***.
*** AND *** **SO **THE **STEP **IS **RE-EXPORTED **WITH
*** **`write_pcurves = False`**, *** **WHICH **DROPS **THE **PARAMETRIC
*** **CURVES** *** **-- **AND **THE **SURFACES **STAY **EXACT** *** *** *** *** ***.
*** AND *** **AND **THE **DRUMS **ARE **CACHED** (*** THE **CACHE's **KEY
*** **INCLUDES **THE **BORE, *** **AND **THE **BORE **IS **RE-SOLVED **AT
*** **EACH **POSE's **TURN** ***), *** **SO **THIS **IS **FAST** *** *** *** *** ***.
*** AND *** **AND **THE **RESULT **IS **VERIFIED**, *** **NOT **ASSUMED**:
*** **THE **RE-EXPORTED **FILE's **VOLUME **IS **COMPARED **WITH **THE
*** **VOLUME **MEASURED **ON **THE **SOLIDS** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_pose_reexport.py
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402

import v30_layout as vl  # noqa: E402
import v30_motion_poses as mp  # noqa: E402

OUT = HERE / "motion_poses"


def main() -> int:
    lay = vl.the_layout()
    print("  the layout: %d units, dTheta %.4f deg"
          % (lay.unit_count, lay.dtheta_deg))
    for factor in mp.THE_FRACTIONS:
        turn = math.radians(lay.dtheta_deg * factor)
        t0 = time.time()
        placed, drums = mp.the_drums(lay, turn)
        the_volume = sum(d.Volume() for d in drums)
        name = "curl_%03d.step" % int(round(factor * 100))
        path = OUT / name
        cq.exporters.export(cq.Workplane("XY").newObject(list(drums)),
                            str(path), opt={"write_pcurves": False})
        # *** AND *** **VERIFY **THE **RE-EXPORTED **FILE**: *** **READ
        # *** **IT **BACK **AND **COMPARE **THE **VOLUME** *** *** *** *** ***.
        back = cq.importers.importStep(str(path))
        solids = list(back.solids().vals())
        the_back = sum(s.Volume() for s in solids)
        print("  %-16s %6.1f s  %8.1f MB  the solids %d  "
              "the volume %.4f -> %.4f mm3  (the error %.2e)"
              % (name, time.time() - t0, path.stat().st_size / 1048576.0,
                 len(solids), the_volume, the_back,
                 abs(the_back - the_volume)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
