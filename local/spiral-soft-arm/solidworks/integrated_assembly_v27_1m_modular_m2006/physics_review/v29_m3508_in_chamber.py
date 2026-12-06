"""THE M3508 IN THE V27's CHAMBER: PLACED ON THE OFFICIAL STEP.

THE QUESTION
------------
The swap analysis (`v29_risk_m3508_impact.md`) sizes the M3508 as a
**Ø42 casing** and concludes it "goes 6.76 mm through the wall" at
r = 128.0, and that growing the chamber to r ≈ 138-140 and the cover
to r ≈ 168-171 fixes it.

That sizing uses ONE number from the official STEP: the casing
radius 21.0. But the official STEP has **24 solids**, and the whole
assembly must clear the wall, not just the casing.

*** THIS SCRIPT PLACES THE OFFICIAL M3508 STEP IN THE V27's CHAMBER
AND MEASURES THE REAL CLEARANCE. ***

WHAT THE OFFICIAL STEP CONTAINS (measured, not assumed)
--------------------------------------------------------
| solid | what it is | max radius from the motor axis |
|---|---|---|
| 7, 12, 17 | the casing, r = 21.000 | 21.010 |
| 3, 8 | connectors and bosses | 19.75, 24.01 |
| 9..23 | the upper mount, the fan duct, the connectors | <= 31.27 |
| **4, 5, 6** | **the pigtail's three conductors** (r = 1.25 / r = 0.8 cylinders, bearing -70..-75 deg from the axis) | **112.95** |

**The three conductors reach 112.95 mm from the motor's axis -- 5.4x
the casing's radius.** They are a cable that leaves the motor's side
and runs away from it. Which way they point is a function of how the
motor is ROTATED, and the machine rotates the motor.

THE MOTOR'S AXIS IS NOT THE STEP ORIGIN
---------------------------------------
The r = 21.0 cylindrical faces have their axis at
**(-1.789, 18.268)**, not (0, 0). Measuring the envelope from the
STEP origin is wrong by 18.3 mm.

THE PLACEMENT
-------------
The V27 places its motors by `optimize_drive_axes`: the motor's axis
is at radial = the tendon tangent radius 110.0, tangential = the
motor tangent offset -29.0, so the axis is at

    r = hypot(110, 29) = 113.7585 mm,  azimuth -14.7692 / 105.2308
    / 225.2308 deg

and the motor's axis is VERTICAL. The M2006's casing spans
z -102 .. -37.2 (its output tip is at z = -37.2) and the output
shaft points UP toward the arm's root.

The M3508's STEP has its output end at the HIGH z (the casing spans
z 15.34 .. 113.74). To mount it the same way round -- output up --
the STEP must be flipped 180 deg about the motor's axis.

*** THE ROTATION ANGLE ABOUT THE MOTOR'S OWN AXIS IS A FREE VARIABLE
OF THE DESIGN, AND THE CONDUCTORS' BEARING IS THE WHOLE GAME. ***

So this script SWEEPS that angle and reports, for each angle, the
worst clearance between the placed motor and the chamber's wall. If
no angle works the swap is impossible as drawn; if some do, it says
which.

*** AND THE MOTOR'S LENGTH IS A SECOND, HARDER PROBLEM: THE M3508 IS
98.4 mm LONG AGAINST THE M2006's 64.8 mm. *** The V27's chamber is
z -110 .. -8, so 98.4 mm of motor standing on the plate at z = -102
would have its output tip at z = -3.6 -- **above the chamber's top at
z = -8, and inside the fixed top plate at z = -8 .. 8.** That is
measured, not guessed, below.

Run:  python.exe -X utf8 v29_m3508_in_chamber.py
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
OUT = HERE / "_v29_m3508_in_chamber.json"

BASE = ROOT / "SpiRobs_v27_固定传动密封基座.step"
COVER = ROOT / "SpiRobs_v27_开放式六边形包覆附件.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

#: the V27's chamber: a ring from r = 128.0 to r = 132.0, z -110 .. -8
CHAMBER_INNER_R = 128.0
CHAMBER_OUTER_R = 132.0
CHAMBER_Z0, CHAMBER_Z1 = -110.0, -8.0
#: the fixed top plate: z -8 .. 8
TOP_PLATE_Z0, TOP_PLATE_Z1 = -8.0, 8.0

#: the motor's axis radius, from `optimize_drive_axes`
MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)
#: the M2006's casing spans z -102 .. -37.2
MOTOR_BACK_Z = -102.0
MOTOR_TIP_Z = -37.2
#: the M3508's own geometry, measured from its STEP
M3508_CASING_R = 21.0
M3508_AXIS = (-1.789, 18.268)
M3508_Z_MIN, M3508_Z_MAX = 15.34, 113.74
M3508_LENGTH = M3508_Z_MAX - M3508_Z_MIN

D_ROT = 15.0


def the_placed_motor(rot_deg, az_deg, back_z):
    """The official M3508, placed in the V27's motor position.

    1. move the STEP so the motor's own axis is at (0, 0);
    2. flip it 180 deg about that axis, so the output end is up,
       and drop it so the STEP's low z sits at `back_z`;
    3. turn it about its axis by `rot_deg`;
    4. move it out to the motor's radius at `az_deg`.
    """
    out = []
    for s in cq.importers.importStep(str(M3508)).solids().vals():
        t = s.translate((-M3508_AXIS[0], -M3508_AXIS[1], 0.0))
        t = t.rotate((0, 0, 0), (0, 0, 1), 180.0)
        t = t.translate((0, 0, back_z - M3508_Z_MIN))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        a = math.radians(az_deg)
        # the machine's motor position: radial 110, tangential -29,
        # measured in the frame of the motor's own azimuth
        x = MOTOR_R * math.cos(a)
        y = MOTOR_R * math.sin(a)
        out.append(t.translate((x, y, 0.0)))
    return out


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("THE M3508 IN THE V27's CHAMBER, ON THE OFFICIAL STEP")
    print("=" * 78)
    if not M3508.exists():
        print("*** MISSING: %s" % M3508)
        return 1

    # ---- the chamber's wall ---------------------------------------
    wall = (cq.Solid.makeCylinder(CHAMBER_OUTER_R,
                                   CHAMBER_Z1 - CHAMBER_Z0,
                                   cq.Vector(0, 0, CHAMBER_Z0))
            .cut(cq.Solid.makeCylinder(CHAMBER_INNER_R,
                                       CHAMBER_Z1 - CHAMBER_Z0,
                                       cq.Vector(0, 0, CHAMBER_Z0))))
    print("  the chamber's wall: r %.1f .. %.1f, z %.1f .. %.1f"
          % (CHAMBER_INNER_R, CHAMBER_OUTER_R, CHAMBER_Z0, CHAMBER_Z1))

    motor_solids = cq.importers.importStep(str(M3508)).solids().vals()
    total = sum(s.Volume() for s in motor_solids)
    print("  the official M3508: %d solids, %.1f mm3 (%.1f cm3)"
          % (len(motor_solids), total, total / 1000.0))
    print("  the motor's axis radius in the V27: %.4f mm" % MOTOR_R)
    print("  the M3508's length: %.2f mm (the M2006's is 64.8)"
          % M3508_LENGTH)

    # ---- THE AXIAL PROBLEM -----------------------------------------
    # the motor stands on the drive plate; the chamber's top is z = -8
    print()
    print("  THE AXIAL PROBLEM")
    tip_z = MOTOR_BACK_Z + M3508_LENGTH
    print("     the M2006's output tip is at z %.1f" % MOTOR_TIP_Z)
    print("     the M3508's output tip would be at z %.1f"
          % tip_z)
    print("     the chamber's TOP is at z %.1f, and the fixed top plate"
          % CHAMBER_Z1)
    print("       spans z %.1f .. %.1f" % (TOP_PLATE_Z0, TOP_PLATE_Z1))
    axial_bad = tip_z > CHAMBER_Z1
    print("     the M3508's output tip would be %.2f mm ABOVE the "
          "chamber's top: %s"
          % (tip_z - CHAMBER_Z1, "*** THE MOTOR DOES NOT FIT ***"
             if axial_bad else "it fits"))
    print("     *** the analysis never asked this: the M3508 is 98.4 mm "
          "long")
    print("         against the M2006's 64.8, and the chamber is only "
          "102 mm tall. ***")

    # ---- THE RADIAL SWEEP -------------------------------------------
    # *** THE CASING AND THE CONDUCTORS MUST BE SEPARATED. *** The
    # casing hits the wall at EVERY rotation (it is rotationally
    # symmetric), so a single "hit volume" number is dominated by the
    # casing and hides whether the conductors -- the 113 mm pigtail --
    # also hit. And the conductors' bearing depends on the rotation,
    # so the answer differs per rotation.
    print()
    print("  THE RADIAL SWEEP: the rotation about the motor's own axis")
    print("  (the conductors are solids 4, 5, 6; the casing is 7, 12, 17)")
    rows = []
    for rot in range(0, 360, int(D_ROT)):
        hits = {}
        for i, s in enumerate(the_placed_motor(rot, MOTOR_AZ[0],
                                               MOTOR_BACK_Z)):
            try:
                v = s.intersect(wall).Volume()
            except Exception:
                v = 0.0
            if v > 0.0:
                hits[i] = v
        cond_hit = sum(hits.get(i, 0.0) for i in (4, 5, 6))
        case_hit = sum(hits.get(i, 0.0) for i in (7, 12, 17))
        other_hit = sum(v for i, v in hits.items()
                        if i not in (4, 5, 6, 7, 12, 17))
        rows.append({"the_rotation_deg": rot,
                     "the_hits": {str(k): v for k, v in hits.items()},
                     "the_casing_hit_mm3": case_hit,
                     "the_conductor_hit_mm3": cond_hit,
                     "the_other_hit_mm3": other_hit})
        print("     rot %3d deg: the casing %8.1f  the conductors %8.1f"
              "  the other %8.1f mm3"
              % (rot, case_hit, cond_hit, other_hit))

    # ---- AND THE SAME QUESTION FOR A GROWN CHAMBER ------------------
    # the swap's proposal is to grow the wall's inner face to
    # 136.76 (2 mm of clearance) or 138 (3 mm). Does the CONDUCTORS
    # fit then?
    print()
    print("  THE SAME QUESTION IN A GROWN CHAMBER")
    grown = []
    for inner in (128.0, 134.0, 136.76, 138.0, 140.0, 142.0):
        w = (cq.Solid.makeCylinder(inner + 4.0, CHAMBER_Z1 - CHAMBER_Z0,
                                   cq.Vector(0, 0, CHAMBER_Z0))
             .cut(cq.Solid.makeCylinder(inner, CHAMBER_Z1 - CHAMBER_Z0,
                                        cq.Vector(0, 0, CHAMBER_Z0))))
        best = None
        for rot in range(0, 360, 15):
            cond = 0.0
            case = 0.0
            for i, s in enumerate(the_placed_motor(rot, MOTOR_AZ[0],
                                                   MOTOR_BACK_Z)):
                try:
                    v = s.intersect(w).Volume()
                except Exception:
                    v = 0.0
                if i in (4, 5, 6):
                    cond += v
                elif i in (7, 12, 17):
                    case += v
            if cond < 0.01:
                if best is None:
                    best = rot
        print("     the wall's inner face at r %6.2f: the conductors fit at "
              "%s" % (inner, ("rot %d deg" % best) if best is not None
                      else "NO ROTATION"))
        grown.append({"the_inner_r": inner, "the_best_rotation": best})

    # ---- the verdict -------------------------------------------------
    clean = [r for r in rows if r["the_conductor_hit_mm3"] < 0.01]
    print()
    print("  THE VERDICT")
    print("     %d of %d rotations leave the CONDUCTORS clear of the "
          "wall" % (len(clean), len(rows)))
    if clean:
        print("     the working rotations: %s"
              % [r["the_rotation_deg"] for r in clean])
    else:
        print("     *** NO ROTATION FITS: the M3508's conductors cannot "
              "be")
        print("         put anywhere in this chamber. ***")

    OUT.write_text(json.dumps({
        "the_chamber_inner_r": CHAMBER_INNER_R,
        "the_chamber_outer_r": CHAMBER_OUTER_R,
        "the_chamber_z": [CHAMBER_Z0, CHAMBER_Z1],
        "the_motor_axis_radius_mm": MOTOR_R,
        "the_m3508_length_mm": M3508_LENGTH,
        "the_m2006_length_mm": 64.8,
        "the_output_tip_z_mm": tip_z,
        "the_axial_problem": axial_bad,
        "the_rows": rows,
        "the_clean_rotations": [r["the_rotation_deg"] for r in clean],
        "the_grown_chamber": grown,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
