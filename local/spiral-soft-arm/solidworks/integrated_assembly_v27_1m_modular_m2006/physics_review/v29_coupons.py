"""THE V29's COUPONS: THE SHORT PRINTS THAT PROVE THE MACHINE.

WHY COUPONS FIRST
-----------------
The arm's geometry passes every check. That is NOT a functional
validation, and the project is explicit about the difference. A full
1 m arm is a 42-drum, 4.3-litre print that takes days, and if it
fails -- a joint too soft, a core that peels, a hole that drifts --
the failure is expensive and hard to diagnose.

So the first prints are COUPONS: short, cheap, and each one tests
exactly ONE question. A coupon that answers its question well is
worth more than the full arm printed early.

WHAT THE PHYSICS ACTUALLY RESTS ON
----------------------------------
Four things, in the order they can go wrong:

  1. **THE JOINT'S STIFFNESS.** The arm curls because the ELASTIC
     CORE bends, not because the drums move. The joint's stiffness is
     k = E*I/L with I = pi*r_core^4/4, so it depends on the core's
     DIAMETER to the FOURTH POWER. A 10 % error in the printed core's
     diameter is a 46 % error in the stiffness -- and the arm's
     shape changes accordingly. **This is the single most sensitive
     number in the whole design**, and it is also the hardest to
     print: the tip's core is 0.40 mm in diameter, which a 0.4 mm
     nozzle cannot lay at all.

  2. **THE CORE'S INTEGRITY.** The core is what carries the moment.
     If it peels off the drum's bore, or if the bond between the
     printed core and the printed drum is weak, the arm goes slack
     at the joint instead of bending. The core is a separate print
     in a separate material (TPU), so THE ADHESION IS THE QUESTION.

  3. **THE CABLE HOLE'S POSITION.** The tendon passes through 42
     holes at a radius that grows from 1.33 mm to 52.03 mm, and the
     hole's radius IS the moment arm. A hole that is 0.1 mm off in
     radius at the tip is a 7.5 % error in the moment arm, and the
     holes must stay aligned ALONG THE ARM -- a hole that drifts in
     angle changes the moment arm's direction.

  4. **THE GAP.** The gap between the drums (0.122 mm at the tip to
     3.258 mm at the root) is the joint's clearance. Too tight and
     the drums bind; too loose and the joint rattles. It is also
     what the printed tolerance has to hit, and at 0.12 mm that is
     inside a typical printer's accuracy.

THE COUPONS
-----------
  C1  THE CORE'S DIAMETER. A set of core rods, printed with the
      printer's own settings, measured with a micrometer against the
      model's prediction. **This is coupon C1 because every other
      number depends on it.**

  C2  THE JOINT. Three drums plus the elastic core between them,
      with the tendon through the holes. It measures the joint's
      stiffness DIRECTLY -- the angle per newton -- and compares it
      with the model's E*I/L. This validates the whole physics chain.

  C3  THE TIP. The first 3 units, printed rigid (no core), because
      the tip's core is 0.40 mm. It checks that the tip's hole
      pattern, the rigid tip's construction and the tendon routing
      are printable at all.

  C4  THE ROOT. The root drum plus the flange, with the measured
      section's bore. It checks the joint between the arm and the
      base -- the load path that carries the whole arm's weight.

WHAT THIS DOES NOT DO
---------------------
None of these coupons tests the WET behaviour, the friction, or the
gripping force. Those come later, and they need the rig. This stage
is about the printed dimensions and the joint's stiffness, and
nothing else.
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

OUT = HERE / "_v29_coupons.json"

#: the print bed the coupons must fit on.
BED_X_MM = 250.0
BED_Y_MM = 210.0
#: the resin or filament: the drum is a rigid resin, the core is TPU.
DRUM_MATERIAL = "a rigid resin (the V27's drums)"
CORE_MATERIAL = "TPU 95A, eSUN eTPU"
#: the model's material constants, for the joint's stiffness.
TPU_E_MPA = 190.0


def the_coupons(lay):
    """The coupon set, with the numbers each one has to reproduce."""
    coupons = []

    # ---- C1: the core's diameter ---------------------------------------
    # A set of core rods, one per unit of a chosen stretch of the arm,
    # each with a measuring collar so a micrometer can be put on it.
    # THE MODEL SAYS WHAT DIAMETER TO EXPECT. The coupon measures
    # what the printer ACTUALLY PRODUCED, and the difference is the
    # error in the stiffness.
    #
    # THE STIFFNESS'S SENSITIVITY: k ~ r^4, so the error in k is
    # 4x the error in r. Every 5 % error in the core's diameter is a
    # 22 % error in the joint's stiffness.
    core_units = [1, 3, 5, 10, 20, 30, 39, 41]
    rods = []
    for j in core_units:
        u = lay.unit(j)
        diameter = 2.0 * u.core_r
        rods.append({
            "the_unit": j,
            "the_model_diameter_mm": diameter,
            "the_measured_diameter_mm": None,
            "the_length_mm": 30.0,
            "the_stiffness_error": None,
        })
    coupons.append({
        "the_id": "C1",
        "the_name": "the core's diameter",
        "the_question": "what diameter does the printer actually"
                        " produce, against the model's prediction",
        "the_parts": len(rods),
        "the_detail": rods,
        "the_material": CORE_MATERIAL,
        "the_measure": "a micrometer, at three places along each rod",
        "the_note": "the tip's core is %.3f mm in diameter, which a 0.4"
                    " mm nozzle cannot lay at all -- so the tip's first"
                    " 3 units are printed rigid and the core starts at"
                    " unit 3, where it is %.3f mm"
                    % (2.0 * lay.core_r_tip, 2.0 * lay.unit(3).core_r),
    })

    # ---- C2: the joint -------------------------------------------------
    # Three drums and the core between them. The tendon goes through
    # the holes and a known weight hangs from it; the joint's angle
    # is measured. Then the joint's stiffness is k = T*a/phi, and it
    # is compared with the model's E*I/L.
    j = 20
    unit = lay.unit(j)
    k_model = TPU_E_MPA * (math.pi * unit.core_r ** 4 / 4.0) / unit.length
    coupons.append({
        "the_id": "C2",
        "the_name": "the joint's stiffness",
        "the_question": "does the joint bend as the model says it does",
        "the_unit": j,
        "the_model_stiffness_nm_per_rad": k_model,
        "the_model_tension_for_30deg_n": k_model * math.radians(30.0)
                                         / unit.cable_hole_r,
        "the_measure": "hang a known mass from the tendon and measure the"
                       " joint's angle with a protractor or a photo",
        "the_note": "the model says %.5f N*m/rad, and %.5f N to reach"
                    " the full 30 deg" % (k_model,
                                          k_model * math.radians(30.0)
                                          / unit.cable_hole_r),
    })

    # ---- C3: the tip ----------------------------------------------------
    tip_units = 3
    coupons.append({
        "the_id": "C3",
        "the_name": "the tip",
        "the_question": "is the tip printable at all -- the hole"
                        " pattern, the rigid tip's construction, and"
                        " the tendon's entry",
        "the_units": tip_units,
        "the_material": DRUM_MATERIAL,
        "the_note": "the tip's first %d units have NO core (the core"
                    " would be %.3f mm in diameter), so they are rigid"
                    " and the first compliant joint is the one at"
                    " x = %.1f mm"
                    % (tip_units, 2.0 * lay.core_r_tip,
                       lay.unit(tip_units).x_start),
    })

    # ---- C4: the root ---------------------------------------------------
    root = lay.unit(lay.unit_count - 1)
    # THE FLANGE'S BORE IS THE MEASURED SECTION, and its radius is
    # the ROOT DRUM'S OUTER RADIUS -- not the core's bore. The core's
    # bore is `r_bore`, which is the elastic core's own radius, and
    # it has nothing to do with the flange.
    bore_max = root.r_out_max
    bore_min = bore_max * 0.4752
    coupons.append({
        "the_id": "C4",
        "the_name": "the root",
        "the_question": "does the root drum join the flange properly --"
                        " the bore on the measured section, the lock"
                        " pin, and the load path",
        "the_bore_r_max_mm": bore_max,
        "the_bore_r_min_mm": bore_min,
        "the_material": DRUM_MATERIAL,
        "the_note": "the flange's bore is the MEASURED section, not a"
                    " circle: the bore's radius varies from %.3f mm at"
                    " the flats to %.3f mm at the corners"
                    % (bore_min, bore_max),
    })

    return coupons


def main() -> int:
    print("=" * 78)
    print("THE V29's COUPONS")
    print("=" * 78)
    print()

    import v29_arm
    lay = v29_arm.solve(verbose=False)

    coupons = the_coupons(lay)
    for coupon in coupons:
        print("  %s. %s" % (coupon["the_id"], coupon["the_name"].upper()))
        print("     the question: %s" % coupon["the_question"])
        if coupon.get("the_note"):
            print("     %s" % coupon["the_note"])
        if "the_model_stiffness_nm_per_rad" in coupon:
            print("     the model's stiffness: %.5f N*m/rad"
                  % coupon["the_model_stiffness_nm_per_rad"])
        print()

    # ---- the sensitivity, which is the reason C1 comes first -----------
    print("  WHY C1 COMES FIRST: THE STIFFNESS'S SENSITIVITY")
    print("     k = E*I/L and I = pi*r^4/4, so the error in k is FOUR")
    print("     TIMES the error in the core's radius.")
    for error in (0.02, 0.05, 0.10):
        print("     a %2.0f %% error in the core's diameter -> a %4.1f %%"
              " error in the joint's stiffness"
              % (100.0 * error, 100.0 * ((1.0 + error) ** 4 - 1.0)))
    print()
    print("     and the model's joint stiffness varies by %.0fx from"
          % (TPU_E_MPA * (math.pi * lay.unit(lay.unit_count - 1).core_r ** 4 / 4.0)
             / lay.unit(lay.unit_count - 1).length
             / (TPU_E_MPA * (math.pi * lay.unit(1).core_r ** 4 / 4.0)
                / lay.unit(1).length)))
    print("     the tip to the root, so the tip's core has to be right")
    print("     for the arm's SHAPE to be right.")
    print()

    # ---- the printing ---------------------------------------------------
    print("  THE PRINTING")
    print("     the bed: %.0f x %.0f mm" % (BED_X_MM, BED_Y_MM))
    print("     the drums: %s" % DRUM_MATERIAL)
    print("     the core: %s" % CORE_MATERIAL)
    print("     C1's rods: %d x 30 mm long, 0.8 mm in diameter -- they"
          % len(coupons[0]["the_detail"]))
    print("       fit on the bed side by side, so all of them print in"
          " one go.")
    print()

    data = {
        "the_coupons": coupons,
        "the_bed_mm": [BED_X_MM, BED_Y_MM],
        "the_materials": {"the_drums": DRUM_MATERIAL, "the_core": CORE_MATERIAL},
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
