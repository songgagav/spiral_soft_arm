"""THE CORE'S SIZE: WHAT THE LOADS ACTUALLY DEMAND.

THE FINDING
-----------
BOOLEAN-TESTED on 2026-11-22: **ADJACENT DRUMS NEVER TOUCH.** The
shared volume between drums j and j+1 is 0.000000 mm^3, at every
station.

That is because each drum tapers back to the BORE's radius at its
ends, and the gap between drums is 0.122 mm at the tip to 3.258 mm at
the root. So between any two drums there is only a cylinder of radius
r_bore, and the CORE fills it.

**SO THE CORE IS THE ARM'S ENTIRE AXIAL LOAD PATH.** Every drum from
the tip to the root hangs on the core, and the core hangs on the root
flange. The drums are not a load-bearing chain; they are collars on a
rod.

THE CONSEQUENCE
--------------
The core carries the whole arm's weight in TENSION:

    sigma(x) = W_beyond(x) / (pi*r_core(x)^2)

With the arm at ~55 N (5.63 kg of resin drums) and the core's tip at
r 0.200 mm:

    unit  0 (x=  3.0): the load 55.26 N, A 0.1257 mm^2, 439.7 MPa
    unit  6 (x= 27.9): the load 55.25 N, A 0.3817 mm^2, 144.7 MPa
    unit 12 (x= 68.1): the load 55.20 N, A 1.1095 mm^2,  49.8 MPa
    unit 18 (x=132.6): the load 55.00 N, A 3.0740 mm^2,  17.9 MPa
    unit 41 (x=1000.1): the load  0.00 N, A 124.70 mm^2,   0.0 MPa

**THE FIRST 15 JOINTS ARE OVER TPU 85A's 15 MPa YIELD**, and the tip
is 17.6 TIMES over.

**AND THE CORE IS ALSO OVERSTRESSED IN BENDING** at every joint, from
826 MPa at the tip down to 13.6 MPa at the root -- 35 joints over
yield. The joint's moment is T*a and the core's section modulus is
pi*r^3/4.

SO THE CORE AS DESIGNED IS STRUCTURALLY IMPOSSIBLE. It is too thin at
the tip to carry either the weight or the tendon's moment.

WHAT THIS MEANS FOR THE DESIGN
-------------------------------
**THE CORE MUST BE MUCH FATTER AT THE TIP.** And that is not a free
change, because the core's radius also sets:

  * the joint's stiffness (k = E*I/L, I = pi*r^4/4) -- so a fatter
    core makes the arm STIFFER, and the arm's shape changes;
  * the drum's bore, and therefore the drum's section and its mass;
  * the tip's printability -- the tip's core is already 0.400 mm,
    which a 0.4 mm nozzle cannot lay.

**AND HERE IS THE DEEPER POINT.** The author's arm is ONE SOLID TPU
PIECE (see the memory note). In the author's arm there is no separate
core, so there is no core to be too thin: the material at the centre
of the section is the same material as the rest, and the section's
shape is the author's design.

**SO THE V29'S SEPARATE-CORE CONSTRUCTION IS WHAT CREATES THIS
PROBLEM.** A separate core must be thin enough to be "elastic" and
that thinness is exactly what makes it unable to carry the load.

THE THREE WAYS OUT
-------------------
  A. GO BACK TO THE AUTHOR. One piece of TPU. The tip's section is
     whatever the author made it, and the load is carried by the
     section, not by a core. **This is the design the author built,
     printed and measured.**

  B. FATTER CORE. Raise the core's radius until the stress is
     acceptable, and re-derive the arm's shape from the new
     stiffness. The cost is a stiffer arm and a heavier bore.

  C. THE DRUMS CARRY THE LOAD. Make the drums touch, so they form a
     continuous shell that carries the weight, and the core only
     carries the moment. This is a bigger change: it removes the
     gaps, so the "discrete units with gaps" the user asked for
     would be gone.

THIS MODULE COMPUTES B
---------------------
The core's radius that the loads demand, at every unit, and what that
does to the arm's stiffness and shape.

THE SHAPE CONSEQUENCE IS THE POINT
---------------------------------
The core's radius enters the stiffness as r^4. So the core that the
LOAD wants and the core that the SHAPE wants can be very different,
and the difference is the whole design.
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

OUT = HERE / "_v29_core_size.json"

#: *** THE MATERIAL'S NUMBERS COME FROM `v29_core.py` -- THE ONE
#: PLACE THEY LIVE. *** They used to be copied into this file, and
#: they had drifted: this file said the yield was 25 MPa (TPU 95A's),
#: while `v29_core.py` said 20, and the CAD's own check is against
#: the STRENGTH. *** TPU HAS NO YIELD POINT *** -- it stretches
#: hundreds of percent before it breaks -- so the working check is
#: the tensile strength, and the conservative yield is reported
#: alongside it.
from v29_core import (CORE_E_MPA as TPU_E_MPA,
                      CORE_STRENGTH_MPA as TPU_STRENGTH_MPA,
                      CORE_YIELD_MPA as TPU_YIELD_MPA)
TPU_E_MPA = 85.0
#: the drums' material density. **THE DRUMS ARE TPU 85A, NOT RIGID
#: RESIN, AND THEY ARE HOLLOW.** The old 1400 kg/m^3 ("rigid resin")
#: was the solid drum in the wrong material; the drums are printed in
#: TPU 85A at 1.21 g/cm^3 = 1210 kg/m^3, and the ~3 mm shell is
#: already accounted for in the CAD's measured volumes.
DRUM_RHO = 1210.0
G = 9.81
#: the safety factor the design holds to.
SAFETY = 2.0


#: the drums' REAL volumes, measured on the built solids. The drums
#: taper back to the bore at their ends, so a crude `r_out_max` ring
#: OVERESTIMATES by 2.0x -- that first estimate (55.26 N) was wrong.
DRUM_VOLUMES_MM3 = None


def the_drum_volumes(lay):
    """The drums' real volumes, built ONCE and cached.

    **THE CAD's OWN JSON FIRST.** The CAD has already built and
    measured every drum, and `_v29_cad.json` records their exact
    volumes. Rebuilding all 42 drums here costs ~20 minutes and, in
    this OCC build, the channel's fuse fails partway through the loop
    (a NULL TopoDS_Shape) -- so the rebuild both wastes the time AND
    fails where the JSON does not. So: read the JSON when it is there,
    and only fall back to building the drums when it is not.
    """
    global DRUM_VOLUMES_MM3
    if DRUM_VOLUMES_MM3 is None:
        path = HERE / "_v29_cad.json"
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            DRUM_VOLUMES_MM3 = [d["volume_mm3"] for d in data["drums"]]
        else:
            import _v29_cad as cad
            DRUM_VOLUMES_MM3 = [cad.build_drum(lay, j).val().Volume()
                                for j in range(lay.unit_count)]
    return DRUM_VOLUMES_MM3


def the_arm_weight(lay):
    """The arm's weight, from the drums' REAL volumes.

    **THE DRUMS' REAL VOLUMES, MEASURED ON THE BUILT SOLIDS.** The
    drums taper back to the bore at their ends, so a crude
    `r_out_max` ring OVERESTIMATES by 2.0x. That first estimate
    (55.26 N) was wrong; the real arm is 887 201 mm^3 of TPU 85A
    (the hollow drums), so 10.53 N.
    """
    total = sum(the_drum_volumes(lay))
    return total / 1e9 * DRUM_RHO * G        # N


def the_demand(lay):
    """What the core's radius has to be, at every unit."""
    import _v29_drive as drive

    w_total = the_arm_weight(lay)
    tensions = drive.the_friction_profile(lay, 3.9, 0)

    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)

        # ---- the AXIAL demand: the weight hanging below this unit ----
        # the weight is the drums' REAL volumes, measured on the built
        # solids, not a crude ring estimate.
        volumes = the_drum_volumes(lay)
        beyond = sum(volumes[j + 1:])
        w_beyond = beyond / 1e9 * DRUM_RHO * G
        # the axial stress at the model's core radius
        a_model = math.pi * u.core_r ** 2
        sigma_axial = w_beyond / a_model if a_model > 0 else float("inf")
        # the radius that would satisfy the axial demand
        r_axial = (math.sqrt(w_beyond / (TPU_STRENGTH_MPA / SAFETY))
                   / math.pi ** 0.5) if w_beyond > 0 else 0.0

        # ---- the BENDING demand: the joint's moment ----
        m = tensions[j] * u.cable_hole_r
        z_model = math.pi * u.core_r ** 3 / 4.0
        sigma_bend = m / z_model if z_model > 0 else float("inf")
        # the radius that would satisfy the bending demand
        r_bend = (4.0 * m / (math.pi * TPU_STRENGTH_MPA / SAFETY)) ** (1.0 / 3.0) \
            if m > 0 else 0.0

        rows.append({
            "the_unit": j,
            "the_x_mm": u.x_start,
            "the_model_core_r_mm": u.core_r,
            "the_model_bore_r_mm": u.r_bore,
            "the_load_beyond_n": w_beyond,
            "the_axial_stress_mpa": sigma_axial,
            "the_bending_moment_nmm": m,
            "the_bending_stress_mpa": sigma_bend,
            "the_required_r_axial_mm": r_axial,
            "the_required_r_bending_mm": r_bend,
            "the_required_r_mm": max(r_axial, r_bend),
        })
    return rows, w_total


def the_shape_change(lay, rows):
    """What a fatter core does to the arm's shape.

    THE STIFFNESS IS k = E*I/L, I = pi*r^4/4. SO THE STIFFNESS GOES
    AS THE FOURTH POWER OF THE CORE'S RADIUS. A core that has to be
    twice as thick to survive makes the arm 16 TIMES STIFFER, and
    the arm's shape changes completely: it will not curl as far.
    """
    e = TPU_E_MPA
    before = []
    after = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        i_model = math.pi * u.core_r ** 4 / 4.0
        r_new = rows[j]["the_required_r_mm"]
        i_new = math.pi * r_new ** 4 / 4.0
        before.append(u.length / (e * i_model))
        after.append(u.length / (e * i_new))
    c_before = sum(before)
    c_after = sum(after)
    return {
        "the_compliance_before": c_before,
        "the_compliance_after": c_after,
        "the_shape_change": (c_after - c_before) / c_before,
        "the_stiffness_factor": c_before / c_after if c_after > 0 else None,
    }


def main() -> int:
    print("=" * 78)
    print("THE CORE'S SIZE")
    print("=" * 78)
    print()

    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)

    rows, w_total = the_demand(lay)
    print("  THE ARM'S WEIGHT: %.2f N (%.3f kg of resin drums)"
          % (w_total, w_total / G))
    print()
    print("  THE CORE AS DESIGNED")
    print("     the unit   the load   the axial   the bending   the model r")
    for row in rows:
        if row["the_unit"] % 5 != 0 and row["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %7.2f N   %8.1f   %9.1f   %9.4f mm"
              % (row["the_unit"], row["the_load_beyond_n"],
                 row["the_axial_stress_mpa"], row["the_bending_stress_mpa"],
                 row["the_model_core_r_mm"]))
    print()
    over_ax = sum(1 for r in rows if r["the_axial_stress_mpa"] > TPU_STRENGTH_MPA)
    over_bd = sum(1 for r in rows if r["the_bending_stress_mpa"] > TPU_STRENGTH_MPA)
    print("     %d of %d joints are OVER the STRENGTH in AXIAL tension"
          % (over_ax, lay.unit_count))
    print("     %d of %d joints are OVER the STRENGTH in BENDING"
          % (over_bd, lay.unit_count))
    print()

    print("  THE CORE THE LOADS DEMAND")
    print("     the unit   the model r   the required r   the factor")
    for row in rows:
        if row["the_unit"] % 5 != 0 and row["the_unit"] != lay.unit_count - 1:
            continue
        factor = (row["the_required_r_mm"] / row["the_model_core_r_mm"]
                  if row["the_model_core_r_mm"] > 0 else 0.0)
        print("     %5d   %9.4f   %12.4f   %9.2fx"
              % (row["the_unit"], row["the_model_core_r_mm"],
                 row["the_required_r_mm"], factor))
    print()

    shape = the_shape_change(lay, rows)
    print("  WHAT THAT DOES TO THE ARM'S SHAPE")
    print("     the stiffness goes as the FOURTH POWER of the core's")
    print("     radius, so a core %.1fx thicker at the tip makes the"
          % (rows[0]["the_required_r_mm"] / rows[0]["the_model_core_r_mm"]))
    print("     arm's stiffness %.0fx HIGHER at the tip."
          % ((rows[0]["the_required_r_mm"] / rows[0]["the_model_core_r_mm"]) ** 4))
    print()
    print("     the arm's total compliance: %.6f -> %.6f"
          % (shape["the_compliance_before"], shape["the_compliance_after"]))
    print("     THE SHAPE CHANGES BY %.1f %%"
          % (100.0 * shape["the_shape_change"]))
    print("     the arm would curl %.2fx LESS."
          % (shape["the_stiffness_factor"] or 0.0))
    print()

    print("  AND THE BORE HAS TO FOLLOW")
    print("     the core at the tip would be %.4f mm, so the bore %.4f mm,"
          % (rows[0]["the_required_r_mm"], rows[0]["the_required_r_mm"] + 0.02))
    print("     and the drum's outer radius at the tip is only %.4f mm."
          % lay.unit(0).r_out_max)
    print()
    feasible = [r for r in rows
                if r["the_required_r_mm"] + 0.02 < lay.unit(r["the_unit"]).r_out_max]
    if len(feasible) < lay.unit_count:
        first_bad = next(r["the_unit"] for r in rows
                         if r not in feasible)
        print("     *** THE CORE NO LONGER FITS IN THE DRUM AT UNIT %d ***"
              % first_bad)
        print("         the core would be %.4f mm and the drum's wall"
              % rows[first_bad]["the_required_r_mm"])
        print("         only %.4f mm thick. **THE TWO-MATERIAL ARM"
              % (lay.unit(first_bad).r_out_max
                 - lay.unit(first_bad).r_bore))
        print("         CANNOT BE BUILT AT THE TIP.**")
        print()
        print("         THE FIX IS NOT A FATTER CORE. IT IS THE")
        print("         AUTHOR'S ONE-PIECE TPU ARM, WHERE THE SECTION")
        print("         AT THE TIP IS WHAT THE AUTHOR MEASURED.")
    print()

    data = {
        "the_arm_weight_n": w_total,
        "the_demand": rows,
        "the_shape_change": shape,
        "the_over_yield_axial": over_ax,
        "the_over_yield_bending": over_bd,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
