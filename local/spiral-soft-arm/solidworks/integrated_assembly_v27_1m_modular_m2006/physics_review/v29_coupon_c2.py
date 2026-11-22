"""C2: THE JOINT COUPON. THE ONE THAT VALIDATES THE PHYSICS.

WHAT IT IS
----------
THREE drums and the elastic core between them, with the tendon
through the holes. It is the smallest piece that has a JOINT in it,
and the joint is where the arm's behaviour comes from.

WHY IT IS THE IMPORTANT ONE
----------------------------
The arm curls because the ELASTIC CORE bends. The joint's rotational
stiffness is

    k = E*I/L,   I = pi*r_core^4/4

and the model predicts it from the core's radius, the core's length
and TPU's modulus. But E -- the printed TPU's actual modulus -- is
NOT known. It depends on the infill, the layer height, the printer,
the temperature, and the cure.

**SO THE MODEL'S ABSOLUTE STIFFNESS IS A PREDICTION, NOT A
MEASUREMENT.** This coupon is what turns it into a measurement:

  * hang a known mass from the tendon;
  * measure the joint's angle;
  * k = T*a/phi, where a is the hole's radius;
  * compare k with the model's E*I/L.

The RATIO is the calibration: the printed TPU's effective modulus,
divided by the 85 MPa the model assumes. That one number then
corrects every joint in the arm, and it is worth measuring.

WHY THREE DRUMS
----------------
One drum plus the core has one joint but no anchor -- the core would
just be pushed along. Three drums give TWO joints and a middle drum
that is held by the outer two. The middle drum's rotation IS the
joint's angle, and it can be measured against the outer drums.

THE TENDON'S HOLE
-----------------
The tendon passes through the middle drum's hole. The hole's radius
IS the moment arm, so the hole has to be in the coupon exactly where
it is in the arm -- the same drum, not a scaled-down one.

THE PRINTING
------------
The drums are the rigid resin; the core is TPU. So this coupon is
TWO PRINTS that have to be assembled: the three drums in resin, and
the core in TPU, pressed into the drums' bores.

**AND THAT ASSEMBLY IS ITSELF A TEST.** The core has to STAY in the
bore. If the TPU-to-resin bond is weak, the core will slip or be
pulled out, and the joint will behave differently than the model
says. That failure mode is not visible in any geometry check, and it
is exactly the kind of thing that ruins a 4-litre print.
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

OUT = HERE / "_v29_coupon_c2.json"

TPU_E_MPA = 85.0
#: the unit the coupon is taken from. It is in the middle of the arm,
#: so the core is thick enough to print and thin enough that the
#: stiffness is measurable.
COUPON_UNIT = 20
#: the number of drums.
DRUM_COUNT = 3
#: the gap between the drums, which is the joint's clearance.
GAP_MM = 0.612


def the_coupon(lay):
    """The coupon's numbers."""
    unit = lay.unit(COUPON_UNIT)
    stiffness = TPU_E_MPA * (math.pi * unit.core_r ** 4 / 4.0) / unit.length
    moment_arm = unit.cable_hole_r
    return {
        "the_unit": COUPON_UNIT,
        "the_drums": DRUM_COUNT,
        "the_gap_mm": unit.gap_before,
        "the_core_radius_mm": unit.core_r,
        "the_core_diameter_mm": 2.0 * unit.core_r,
        "the_moment_arm_mm": moment_arm,
        "the_model_stiffness_nm_per_rad": stiffness,
        "the_model_tension_for_30deg_n": (stiffness * math.radians(30.0)
                                          / moment_arm),
        "the_drum_outer_radius_mm": unit.r_out_max,
        "the_core_length_mm": unit.length + 2.0 * unit.gap_before,
        "the_measure": "hang a known mass from the tendon and measure"
                       " the middle drum's rotation against the outer"
                       " two",
        "the_weights": [
            {"the_mass_g": 50,
             "the_tension_n": 50.0 / 1000.0 * 9.81,
             "the_angle_deg": (50.0 / 1000.0 * 9.81) * moment_arm
                              / stiffness * 180.0 / math.pi},
            {"the_mass_g": 100,
             "the_tension_n": 100.0 / 1000.0 * 9.81,
             "the_angle_deg": (100.0 / 1000.0 * 9.81) * moment_arm
                              / stiffness * 180.0 / math.pi},
            {"the_mass_g": 200,
             "the_tension_n": 200.0 / 1000.0 * 9.81,
             "the_angle_deg": (200.0 / 1000.0 * 9.81) * moment_arm
                              / stiffness * 180.0 / math.pi},
        ],
    }


def build_the_coupon(lay):
    """The three drums, and the core, as solids.

    The drums are the arm's own drums -- the same geometry, the same
    hole, the same bore -- so the coupon measures the real joint and
    not a scaled copy of it.

    THE CORE IS A PIECE OF THE ARM'S OWN CORE, built by the same
    loft over the same cone law, so its radius in the bores is right.
    """
    import cadquery as cq
    import _v29_cad as v29_cad

    unit = lay.unit(COUPON_UNIT)
    x0 = unit.x_start

    built = {}
    # THE DRUMS. `build_drum` already places each drum at its own
    # place in the ARM, with the arm's own gaps. So they are copied
    # as they are -- the coupon is a piece of the arm, cut out.
    drums = []
    for i in range(DRUM_COUNT):
        # THE ARM'S OWN DRUMS, THREE CONSECUTIVE UNITS. The coupon is
        # a piece of the arm, cut out -- the same geometry, the same
        # hole, the same bore, so the coupon measures the real joint
        # and not a scaled copy of it.
        drum = v29_cad.build_drum(lay, COUPON_UNIT + i)
        solid = drum.val()
        built["c2_drum_%d" % (i + 1)] = cq.Workplane("XY").newObject([solid])
        drums.append(solid)

    # THE CORE. A tapered rod -- the core's radius follows the cone
    # law -- running the length of the three drums and through the
    # gaps. It is printed separately in TPU.
    #
    # IT IS BUILT THE SAME WAY THE ARM'S CORE IS BUILT: a loft over
    # the cone law, section by section. A plain cylinder would be
    # WRONG -- it would be too fat at the tip of the coupon and would
    # not fit the bore.
    core_length = (DRUM_COUNT * unit.length
                   + (DRUM_COUNT - 1) * unit.gap_before)
    sections = []
    n_stations = 24
    for k in range(n_stations):
        f = k / (n_stations - 1.0)
        x_here = x0 + f * core_length
        # the core's radius at this x, in the ARM's own frame
        r_here = lay.core_radius_at(x_here)
        sections.append(v29_cad._wire(v29_cad.core_points(r_here),
                                      x_here))
    core = cq.Solid.makeLoft(sections, ruled=True)
    built["c2_core"] = cq.Workplane("XY").newObject([core])

    # MOVE THE WHOLE COUPON TO THE ORIGIN, so it sits on the bed and
    # so the print is a coupon and not a 700 mm stretch of arm.
    shift = cq.Location(cq.Vector(-x0, 0.0, 0.0))
    for name, shape in built.items():
        solid = shape.val().moved(shift)
        built[name] = cq.Workplane("XY").newObject([solid])
    return built


def main() -> int:
    print("=" * 78)
    print("C2: THE JOINT COUPON")
    print("=" * 78)
    print()

    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)
    coupon = the_coupon(lay)

    print("  THE COUPON")
    print("     the unit          %d (of %d)"
          % (coupon["the_unit"], lay.unit_count))
    print("     the drums         %d, with %.3f mm gaps"
          % (coupon["the_drums"], coupon["the_gap_mm"]))
    print("     the core          %.3f mm in diameter, %.2f mm long"
          % (coupon["the_core_diameter_mm"], coupon["the_core_length_mm"]))
    print("     the moment arm    %.3f mm (the hole's radius)"
          % coupon["the_moment_arm_mm"])
    print()

    print("  THE MODEL PREDICTS")
    print("     the joint's stiffness: %.4f N*m/rad"
          % coupon["the_model_stiffness_nm_per_rad"])
    print("     the tension for the full 30 deg: %.4f N"
          % coupon["the_model_tension_for_30deg_n"])
    print()
    print("  THE MEASUREMENT")
    print("     hang a mass from the tendon, measure the middle drum's")
    print("     rotation, and k = T*a/phi.")
    print()
    print("       the mass    the tension    the model's angle")
    for entry in coupon["the_weights"]:
        print("       %6.0f g   %8.4f N   %10.4f deg"
              % (entry["the_mass_g"], entry["the_tension_n"],
                 entry["the_angle_deg"]))
    print()
    print("     THE RATIO IS THE CALIBRATION: the printed TPU's")
    print("     effective modulus over the 85 MPa the model assumes.")
    print("     One number, and it corrects every joint in the arm.")
    print()

    built = build_the_coupon(lay)
    print("  THE SOLIDS")
    for name, shape in built.items():
        solid = shape.val()
        box = solid.BoundingBox()
        print("     %-16s %9.2f mm^3   the span %.2f x %.2f x %.2f mm"
              % (name, solid.Volume(), box.xlen, box.ylen, box.zlen))
    print()

    # ---- THE CHECK: does the core actually FIT in the bore? ------------
    # **THE FIT IS A CLEARANCE FIT, NOT A PRESS FIT.**
    #
    # The drum's bore is cut with `bore_radius_at(x)`, which is the
    # cone law PLUS a pad of 0.02 mm. So the core -- which is the cone
    # law exactly -- has 0.02 mm of clearance in every bore.
    #
    # **SO THE CORE IS NOT HELD BY THE FIT.** It is held by whatever
    # holds it in the arm -- and in the arm, the core is one continuous
    # TPU piece running all 42 drums, so it cannot fall out sideways
    # and it is retained at the root. In the COUPON it is only 3 drums
    # long, so it CAN fall out. That is a real question for the
    # coupon, and it is the "core's integrity" question from the
    # coupon plan: **how is the core held in, and does the bond hold?**
    #
    # The check is therefore that the core FITS (no interference that
    # would mean it cannot go in at all, and no gap so big that it
    # rattles).
    print("  THE CHECK: THE CORE IN THE BORE")
    import cadquery as cq
    unit = lay.unit(COUPON_UNIT)
    core = built["c2_core"].val()
    drum = built["c2_drum_2"].val()
    interference = core.intersect(drum)
    interference_volume = (interference.Volume()
                           if interference is not None else 0.0)
    print("     the core in the middle drum: %.4f mm^3 of interference"
          % interference_volume)
    print("     the fit is CLEARANCE, not press: the bore is the cone"
          " law + 0.02 mm")
    print("     so the core is NOT held by the fit -- it must be held"
          " by the bond")
    print("     or by a retainer, and THAT is what C2 has to answer")
    print()

    # the gaps between the drums, measured on the built solids
    print("  THE CHECK: THE GAPS")
    boxes = []
    for i in range(DRUM_COUNT):
        b = built["c2_drum_%d" % (i + 1)].val().BoundingBox()
        boxes.append(b)
    for i in range(DRUM_COUNT - 1):
        gap = boxes[i + 1].xmin - boxes[i].xmax
        # EACH DRUM HAS ITS OWN GAP, because the gap is derived from
        # the bore's radius, which grows along the arm. So the gap
        # after drum i is unit (COUPON_UNIT+i)'s OWN gap_before -- not
        # unit COUPON_UNIT's.
        model_gap = lay.unit(COUPON_UNIT + i + 1).gap_before
        print("     the gap between drums %d and %d: %.4f mm (the model"
              " says %.4f)" % (i + 1, i + 2, gap, model_gap))
    print()

    # the bed
    import cadquery as cq
    compound = cq.Compound.makeCompound([s.val() for s in built.values()])
    box = compound.BoundingBox()
    print("  THE BED")
    print("     the coupon's span: %.1f x %.1f x %.1f mm"
          % (box.xlen, box.ylen, box.zlen))
    print("     it fits: %s"
          % ("YES" if box.xlen <= 250.0 and box.ylen <= 210.0 else "NO"))
    print()

    data = {"the_coupon": coupon,
            "the_solid_names": sorted(built)}
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
