"""THE M3508 IN THE V27's DRIVE CHAMBER: THE DEFINITIVE TEST.

THE ORIENTATION IS NOW PINNED, NOT GUESSED
-------------------------------------------
The M3508's official STEP has its **output end at the HIGH z** (the
casing runs z 15.34 .. 58.74 and the connector runs z 88.44 ..
113.74; the STEP's +z is the output direction). The repo's own
working three-M3508 design (`electronics_enclosure_v23`, whose audit
records a 9.0751 mm motor-to-shell clearance) places the motor with
that same orientation: its assembled casing spans z -167.10 ..
-123.70 and its output tip is at the TOP of that band.

*** SO THE MOTOR IS NOT FLIPPED. *** A 180 deg flip about z would
turn the motor upside down, and one earlier version of this script
did exactly that -- which is why it produced nonsense.

THE PLACEMENT
-------------
The M2006's output tip is at z = -37.2 (the bevel gear's input, and
the whole wet-side train below it). To leave that train untouched,
the M3508's output tip must ALSO be at z = -37.2.

But the M3508 is **98.40 mm long** and the M2006 is **64.8 mm**, so:

    the M3508's output end (its high z) at z = -37.2
    => its back (its low z) at z = -37.2 - 98.40 = -135.60

*** THE MOTOR HANGS 27.6 mm BELOW THE DRIVE PLATE (z -108..-98),
INTO THE ELECTRONICS CANISTER. *** It cannot stand on the plate,
because standing on the plate would put its output tip at z = -3.6,
which is **4.4 mm inside the fixed top plate** (z -8 .. 8).

THE QUESTION
------------
With the output tip pinned at z = -37.2 and the motor's axis at the
machine's own position (r = 113.7585, azimuth -14.7692 / 105.2308
/ 225.2308), and the motor turned by an angle about its own axis:

    does any of the M3508's 24 solids hit anything in the machine?

The rotation is a free variable of the design, and the M3508's
pigtail -- three conductors reaching **112.95 mm** from the motor's
axis, at z = -63.7 .. -66.2 -- points either INWARD (to r = 0.8 mm,
into the canister and the plate) or OUTWARD (to r = 226.7 mm, past
the cover). So the rotation is not cosmetic: it decides whether the
conductors have any room at all.

Run:  python.exe -X utf8 v29_m3508_full_fit.py
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "_v29_m3508_full_fit.json"

BASE = ROOT / "SpiRobs_v27_固定传动密封基座.step"
COVER = ROOT / "SpiRobs_v27_开放式六边形包覆附件.step"
DRIVE = ROOT / "SpiRobs_v27_M2006三电机驱动模块.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)
MOTOR_TIP_Z = -37.2
M3508_LENGTH = 98.40
M3508_AXIS = (-1.789, 18.268)
M3508_Z_MIN, M3508_Z_MAX = 15.34, 113.74

#: the solids of interest in the official STEP
COND_SOLIDS = (4, 5, 6)        # the pigtail's three conductors
CASE_SOLIDS = (7, 12, 17)      # the casing

D_ROT = 15.0


def the_motor_solids():
    return cq.importers.importStep(str(M3508)).solids().vals()


def the_placed(rot_deg, az_deg, tip_z):
    """The official M3508, output up, output tip at `tip_z`.

    1. centre the STEP on the motor's own axis;
    2. lift it so its high z (the output end) lands on `tip_z`;
    3. turn it about its axis;
    4. move it out to the machine's motor position.
    """
    dz = tip_z - M3508_Z_MAX
    a = math.radians(az_deg)
    out = []
    for s in the_motor_solids():
        t = s.translate((-M3508_AXIS[0], -M3508_AXIS[1], 0.0))
        t = t.translate((0, 0, dz))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        out.append(t.translate((MOTOR_R * math.cos(a),
                                MOTOR_R * math.sin(a), 0.0)))
    return out


def the_obstacles():
    """Everything the M3508 could hit, in the machine's own frame.

    *** THE THREE M2006 MOTORS ARE NOT OBSTACLES. *** They live in
    the drive module STEP, and the swap REPLACES them. Leaving them
    in makes every rotation report a huge hit against "the motor
    that is being taken out" -- a false positive that buries the
    real answer. They are identified by their volume (22771.83 mm3,
    the M2006 casing + shaft) and their z range (-102 .. -37.2).
    """
    out = []
    for tag, path in (("base", BASE), ("cover", COVER), ("drive", DRIVE)):
        if not path.exists():
            continue
        for s in cq.importers.importStep(str(path)).solids().vals():
            b = s.BoundingBox()
            v = s.Volume()
            if (tag == "drive" and abs(v - 22771.83) < 1.0
                    and abs(b.zmin + 102.0) < 0.01):
                continue                      # the M2006 being replaced
            out.append((tag, s))
    return out


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("THE M3508 IN THE V27's DRIVE CHAMBER: THE DEFINITIVE TEST")
    print("=" * 78)

    # ---- the placement ----------------------------------------------
    back_z = MOTOR_TIP_Z - M3508_LENGTH
    plate_z0, plate_z1 = -108.0, -98.0
    print("  the M2006's output tip:     z %.1f" % MOTOR_TIP_Z)
    print("  the M3508's length:         %.2f mm" % M3508_LENGTH)
    print("  so the M3508's back is at:  z %.2f" % back_z)
    print("  the drive plate:            z %.1f .. %.1f" % (plate_z0, plate_z1))
    print("  *** the motor's back is %.1f mm BELOW the plate's bottom: it"
          % abs(back_z - plate_z0))
    print("      hangs down into the electronics canister. ***")
    print("  *** and it CANNOT stand on the plate: its output tip would "
          "then be")
    print("      at z %.1f, which is %.1f mm inside the fixed top plate "
          "(z -8..8). ***"
          % (plate_z1 + M3508_LENGTH, plate_z1 + M3508_LENGTH + 8.0))

    motor_solids = the_motor_solids()
    print("  the official M3508: %d solids, %.1f cm3"
          % (len(motor_solids),
             sum(s.Volume() for s in motor_solids) / 1000.0))

    # ---- the placed motor's own extent ------------------------------
    placed0 = the_placed(0.0, MOTOR_AZ[0], MOTOR_TIP_Z)
    print()
    print("  THE PLACED MOTOR (rotation 0), per solid:")
    for i, s in enumerate(placed0):
        b = s.BoundingBox()
        rm = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
        print("     solid %2d  z %8.2f .. %8.2f   r_max %8.2f  vol %9.1f"
              % (i, b.zmin, b.zmax, rm, s.Volume()))

    # ---- the obstacles, pre-filtered to the motor's reach -----------
    obstacles = the_obstacles()
    reach = 140.0
    keep = []
    for tag, s in obstacles:
        b = s.BoundingBox()
        if b.zmax < back_z - 2.0 or b.zmin > MOTOR_TIP_Z + 2.0:
            continue
        if max(abs(b.xmin), abs(b.xmax), abs(b.ymin),
               abs(b.ymax)) < 20.0:
            continue
        keep.append((tag, s))
    print()
    print("  the obstacles: %d solids, %d of them near the motor"
          % (len(obstacles), len(keep)))

    # ---- the sweep --------------------------------------------------
    print()
    print("  THE SWEEP (every obstacle, every rotation)")
    rows = []
    for rot in range(0, 360, int(D_ROT)):
        placed = the_placed(rot, MOTOR_AZ[0], MOTOR_TIP_Z)
        hits = {}
        for i, ms in enumerate(placed):
            mb = ms.BoundingBox()
            for tag, ob in keep:
                obb = ob.BoundingBox()
                if (mb.xmax < obb.xmin or mb.xmin > obb.xmax
                        or mb.ymax < obb.ymin or mb.ymin > obb.ymax
                        or mb.zmax < obb.zmin or mb.zmin > obb.zmax):
                    continue
                try:
                    v = ms.intersect(ob).Volume()
                except Exception:
                    continue
                if v > 0.01:
                    hits.setdefault(i, []).append((tag, round(v, 2)))
        cond = sum(sum(v for _, v in hits.get(i, [])) for i in COND_SOLIDS)
        case = sum(sum(v for _, v in hits.get(i, [])) for i in CASE_SOLIDS)
        other = sum(sum(v for _, v in hs) for i, hs in hits.items()
                    if i not in COND_SOLIDS + CASE_SOLIDS)
        rows.append({"the_rotation_deg": rot,
                     "the_conductor_hit_mm3": cond,
                     "the_casing_hit_mm3": case,
                     "the_other_hit_mm3": other,
                     "the_hits": {str(k): v for k, v in hits.items()}})
        print("     rot %3d: the conductors %9.1f  the casing %9.1f  "
              "the other %9.1f"
              % (rot, cond, case, other))

    # ---- the verdict -------------------------------------------------
    clean = [r for r in rows if r["the_conductor_hit_mm3"] < 0.01
             and r["the_casing_hit_mm3"] < 0.01
             and r["the_other_hit_mm3"] < 0.01]
    cond_only = [r for r in rows if r["the_conductor_hit_mm3"] < 0.01]
    print()
    print("  THE VERDICT")
    print("     the conductors clear the wall at %d of %d rotations"
          % (len(cond_only), len(rows)))
    print("     the WHOLE motor clears at %d of %d rotations"
          % (len(clean), len(rows)))
    if clean:
        print("     the working rotations: %s"
              % [r["the_rotation_deg"] for r in clean])
    else:
        print("     *** NO ROTATION PUTS THE M3508 IN THE V27's CHAMBER "
              "CLEAR. ***")
    # what is the best rotation, and what does it still hit?
    best = min(rows, key=lambda r: (r["the_conductor_hit_mm3"]
                                     + r["the_casing_hit_mm3"]
                                     + r["the_other_hit_mm3"]))
    print("     the best rotation is %d deg, and it still hits:"
          % best["the_rotation_deg"])
    for i, hs in sorted(best["the_hits"].items()):
        print("        solid %3s: %s" % (i, hs))

    OUT.write_text(json.dumps({
        "the_motor_tip_z": MOTOR_TIP_Z,
        "the_motor_back_z": back_z,
        "the_m3508_length_mm": M3508_LENGTH,
        "the_rows": rows,
        "the_clean_rotations": [r["the_rotation_deg"] for r in clean],
        "the_best": best,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
