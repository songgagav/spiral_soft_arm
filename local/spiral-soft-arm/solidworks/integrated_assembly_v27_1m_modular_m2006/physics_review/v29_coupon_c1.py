"""C1: THE CORE-ROD COUPON. THE CHEAPEST PRINT, AND THE FIRST ONE.

WHAT IT IS
----------
A set of rods, one per unit of a chosen stretch of the arm, each
printed in the same TPU the core will be printed in, each with a
measuring collar at one end so a micrometer can be put on it.

WHY IT IS FIRST
---------------
The joint's stiffness is k = E*I/L with I = pi*r^4/4, so the error in
the stiffness is FOUR TIMES the error in the core's radius. A 5 %
error in the printed diameter is a 22 % error in the stiffness, and
the stiffness is what decides the arm's SHAPE -- how far it curls
and where.

So the core's printed diameter is the most sensitive number in the
whole design, and it is measurable on a rod in ten minutes.

THE ROD'S DIAMETERS
-------------------
The model predicts a core diameter at every unit, from 0.400 mm at
the tip to 12.60 mm at the root. **THE SMALL ONES CANNOT BE PRINTED
WITH A 0.4 mm NOZZLE.** So this coupon set is the ones that CAN be
printed, and it reports which ones cannot -- because that is a
design constraint, not a printing accident.

THE ROD'S LENGTH
----------------
30 mm. Long enough that a micrometer's anvil can reach the middle of
it, and short enough that the bed holds the whole set at once.

WHY A COLLAR
------------
A 0.5 mm rod is very hard to measure with a micrometer -- the anvil
would crush it. So each rod ends in a COLLAR: a short thick section
that a caliper can grip, and the rod's own diameter is measured with
the micrometer's depth rod on a flat end. The collar is 4 mm in
diameter and 6 mm long, which is easy to print and easy to hold.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_coupon_c1.json"

#: the nozzle. A 0.4 mm nozzle cannot lay a feature narrower than
#: about 0.8 mm reliably -- below that the extrusion does not form.
NOZZLE_MM = 0.4
MIN_PRINTABLE_DIA_MM = NOZZLE_MM * 2.0

#: the rod's length, and the collar's size.
ROD_LENGTH_MM = 30.0
COLLAR_DIA_MM = 4.0
COLLAR_LENGTH_MM = 6.0
#: the clearance between the rods on the bed.
BED_CLEARANCE_MM = 4.0


def the_rods(lay):
    """One rod per unit of a chosen stretch, with what to measure."""
    # THE UNITS. Every unit's core is different, so a rod per unit
    # would be 42 rods. The set is chosen to span the range where the
    # core is printable, and to include the tip's first compliant
    # joint -- the one the arm's shape depends on most.
    units = [3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 39, 41]
    rods = []
    for j in units:
        u = lay.unit(j)
        diameter = 2.0 * u.core_r
        printable = diameter >= MIN_PRINTABLE_DIA_MM
        rods.append({
            "the_unit": j,
            "the_model_diameter_mm": diameter,
            "the_printable": printable,
            "the_length_mm": ROD_LENGTH_MM,
            "the_measured_diameter_mm": None,
            "the_diameter_error": None,
            "the_stiffness_error": None,
        })
    return rods


def build_the_rods(lay):
    """The rods, as solids, laid out on the bed."""
    import cadquery as cq

    rods = the_rods(lay)
    printable = [r for r in rods if r["the_printable"]]
    if not printable:
        return {}, []

    # the layout: the rods side by side, along the bed's X
    positions = []
    x = 5.0
    for rod in printable:
        positions.append(x)
        x += COLLAR_DIA_MM + BED_CLEARANCE_MM

    built = {}
    for rod, x in zip(printable, positions):
        diameter = rod["the_model_diameter_mm"]
        # the collar first, then the rod
        collar = (cq.Workplane("XY")
                  .circle(COLLAR_DIA_MM / 2.0)
                  .extrude(COLLAR_LENGTH_MM))
        shaft = (cq.Workplane("XY")
                 .circle(diameter / 2.0)
                 .extrude(ROD_LENGTH_MM)
                 .translate((0.0, 0.0, COLLAR_LENGTH_MM)))
        solid = collar.union(shaft).translate((x, 100.0, 0.0))
        built["c1_core_rod_unit_%02d" % rod["the_unit"]] = solid
    return built, printable


def main() -> int:
    print("=" * 78)
    print("C1: THE CORE-ROD COUPON")
    print("=" * 78)
    print()

    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)

    rods = the_rods(lay)
    printable = [r for r in rods if r["the_printable"]]
    unprintable = [r for r in rods if not r["the_printable"]]

    print("  THE NOZZLE: %.1f mm, so the minimum reliable diameter is"
          % NOZZLE_MM)
    print("  %.1f mm" % MIN_PRINTABLE_DIA_MM)
    print()
    print("  THE RODS")
    print("     the unit   the model dia   printable")
    for rod in rods:
        print("     %5d      %8.3f mm    %s"
              % (rod["the_unit"], rod["the_model_diameter_mm"],
                 "yes" if rod["the_printable"] else "NO -- too thin"))
    print()
    print("     %d rods to print, %d that a %.1f mm nozzle cannot make"
          % (len(printable), len(unprintable), NOZZLE_MM))
    print()

    built, printable = build_the_rods(lay)
    print("  THE SOLIDS")
    total = 0.0
    for name, shape in built.items():
        volume = shape.val().Volume()
        total += volume
        box = shape.val().BoundingBox()
        print("     %-26s %8.2f mm^3   the span %.2f x %.2f x %.2f mm"
              % (name, volume, box.xlen, box.ylen, box.zlen))
    print("     the total: %.2f mm^3" % total)
    print()

    # the bed check
    if built:
        import cadquery as cq
        compound = cq.Compound.makeCompound([s.val() for s in built.values()])
        box = compound.BoundingBox()
        print("  THE BED")
        print("     the coupon's span: %.1f x %.1f mm (the bed is 250 x 210)"
              % (box.xlen, box.ylen))
        fits = box.xlen <= 250.0 and box.ylen <= 210.0
        print("     it fits: %s" % ("YES" if fits else "NO"))
        print()

    print("  WHAT TO MEASURE, AND WHAT IT MEANS")
    print("     1. the collar's diameter, as a sanity check on the")
    print("        printer's calibration")
    print("     2. each rod's diameter, with a micrometer's depth rod")
    print("        on a flat end, at three places along the rod")
    print("     3. the measured diameter against the model's")
    print()
    print("     THE STIFFNESS'S SENSITIVITY, WHICH IS WHY IT MATTERS:")
    for error in (0.02, 0.05, 0.10):
        print("       a %2.0f %% error in the diameter -> a %4.1f %% error"
              " in the joint's stiffness"
              % (100.0 * error, 100.0 * ((1.0 + error) ** 4 - 1.0)))
    print()
    print("     If the printed core is systematically thin, the fix is")
    print("     in the SLICER (the extrusion width, the flow), not in")
    print("     the model. The model is right; the printer is what has")
    print("     to be adjusted.")
    print()

    data = {
        "the_nozzle_mm": NOZZLE_MM,
        "the_min_printable_dia_mm": MIN_PRINTABLE_DIA_MM,
        "the_rods": rods,
        "the_printable_count": len(printable),
        "the_unprintable_count": len(unprintable),
        "the_solid_names": sorted(built),
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
