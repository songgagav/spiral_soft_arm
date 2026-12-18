"""THE **PROBE**: *** **WHY **IS **THE **POSED **STEP **EMPTY** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_export_probe.py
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
import v30_motion_poses as mp  # noqa: E402

OUT = HERE / "motion_poses"


def main() -> int:
    lay = vl.the_layout()
    turn = math.radians(lay.dtheta_deg)
    placed = mp.the_core_path(lay, turn)
    print("  the path: %d drums" % len(placed))

    # *** THE **PLACED **DRUMS, *** **ONE **AT **A **TIME** *** *** *** *** ***.
    made = []
    for d in placed[:3]:
        solid = vc.build_the_drum_cached(lay, d["j"], d["r_face"], d["r_bore"])
        print("    j=%2d the type %s, the volume %.4f"
              % (d["j"], type(solid).__name__, solid.Volume()))
        ang = math.degrees(d["heading"])
        solid = solid.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
        solid = solid.translate(cq.Vector(d["p_tip"][0], d["p_tip"][1], 0.0))
        bb = solid.BoundingBox()
        print("        after the placement: x %.3f .. %.3f, y %.3f .. %.3f, "
              "the volume %.4f"
              % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, solid.Volume()))
        made.append(solid)

    OUT.mkdir(parents=True, exist_ok=True)
    for label, obj in (
            ("a list", cq.Workplane("XY").newObject([made])),
            ("the list itself", cq.Workplane("XY").newObject(made)),
            ("a compound", cq.Workplane("XY").newObject(
                [cq.Compound.makeCompound(made)])),
            ("the list, raw", made)):
        path = OUT / ("_probe_%s.step" % label.replace(" ", "_"))
        t0 = time.time()
        try:
            cq.exporters.export(obj, str(path))
            print("  the export of %-16s: %.1f s, %d bytes"
                  % (label, time.time() - t0, path.stat().st_size))
        except Exception as exc:
            print("  the export of %-16s FAILED: %s" % (label, exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
