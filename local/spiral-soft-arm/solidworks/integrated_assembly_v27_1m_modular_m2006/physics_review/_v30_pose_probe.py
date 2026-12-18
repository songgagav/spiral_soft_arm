"""THE **PROBE**: *** **WHY **ARE **THE **POSED **STEP's **EMPTY**, *** **AND
*** **WHY **IS **ONE **POSE **SO **SLOW** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_pose_probe.py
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
import v30_cad as vc  # noqa: E402
import v30_drum as vd  # noqa: E402
import v30_motion_poses as mp  # noqa: E402


def main() -> int:
    lay = vl.the_layout(use_cache=False)
    for factor in (1.0, 0.25):
        turn = math.radians(lay.dtheta_deg * factor)
        print("=== the factor %.2f" % factor)
        t0 = time.time()
        placed = mp.the_core_path(lay, turn)
        print("   the path: %.1f s, the root's bore %.4f, the tip's bore %.4f"
              % (time.time() - t0, placed[0]["r_bore"], placed[-1]["r_bore"]))
        for j in (0, 1, 20, 33):
            d = placed[j]
            print("     j=%2d  the bore %.4f  the face %.4f  the sag %.4f  "
                  "the R %.4f  a1 %.4f deg"
                  % (j, d["r_bore"], d["r_face"], d.get("sag", 0.0),
                     d.get("R", 0.0), math.degrees(d.get("a1", 0.0))))
        t0 = time.time()
        solid = vc.build_the_drum_cached(lay, 20, placed[20]["r_face"],
                                         placed[20]["r_bore"])
        print("   the drum 20 built: %.1f s, the volume %.4f mm3"
              % (time.time() - t0, solid.Volume()))
        bb = solid.BoundingBox()
        print("   the bbox: x %.4f .. %.4f, y %.4f .. %.4f, z %.4f .. %.4f"
              % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
        t0 = time.time()
        path = HERE / "motion_poses" / "_probe.step"
        path.parent.mkdir(parents=True, exist_ok=True)
        cq.exporters.export(cq.Workplane("XY").newObject([solid]), str(path))
        print("   the export: %.1f s, %d bytes"
              % (time.time() - t0, path.stat().st_size))
        # *** AND *** **THE **COMPOUND **FORM** *** *** *** *** ***.
        comp = cq.Compound.makeCompound([solid, solid])
        t0 = time.time()
        path2 = HERE / "motion_poses" / "_probe2.step"
        cq.exporters.export(cq.Workplane("XY").newObject([comp]), str(path2))
        print("   the compound export: %.1f s, %d bytes"
              % (time.time() - t0, path2.stat().st_size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
