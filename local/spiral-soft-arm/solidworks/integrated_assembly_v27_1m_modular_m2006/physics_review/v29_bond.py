"""THE BOND: THE MOST LOADED AND LEAST QUANTIFIED THING IN THE V29.

THE FINDING, RESTATED PRECISELY
-------------------------------
The V29's arm is a two-material arm: rigid resin drums on a soft TPU
core, with the drums' bores carrying the core.

Earlier I found the core has no axial retention. That is real, but it
is the SECOND most important problem. The FIRST is this:

**THE BOND BETWEEN THE CORE AND THE DRUM CARRIES THE ARM'S OWN
WEIGHT, AND IT IS THE ONLY LOAD PATH FOR IT.**

WHY THE CORE IS NOT THE STRUCTURAL MEMBER
-----------------------------------------
A drum is a BARREL: a thin ring, from the outer radius r_out down to
the bore r_bore, joined by the measured concave-triangle section. Its
section modulus about the bending axis is

    Z_drum = pi*(r_out^3 - r_bore^3)/4

and the core's is

    Z_core = pi*r_core^3/4

At every station along the arm, the drum's ring is about **1000 TIMES**
stiffer in bending than the core alone:

    x=200:  Z_drum  2578 mm^3   Z_core 2.428 mm^3   (0.094 %)
    x=500:  Z_drum 26371 mm^3   Z_core 29.84 mm^3  (0.113 %)
    x=800:  Z_drum 106428 mm^3  Z_core 114.8 mm^3  (0.108 %)

So the arm's weight does NOT bend the core. It bends the DRUM RING,
and the load gets into the ring through the BOND, and the bond gets it
out again into the core, and the core gets it into the next drum.

**THE BOND IS THE LOAD PATH.** Not the core's strength -- the core's
own strength is irrelevant here, because the core is not what is
bending. The bond's is everything.

THE BOND'S DEMAND
-----------------
THE INTERFACE IS IN SHEAR AND PEEL, NOT IN BENDING. The bond is a
cylindrical surface, r_core long, and the load that crosses it is the
difference between the drum ring's shear flow and the core's.

THE SHEAR FLOW. In a beam built of a rod inside a tube, the load
crosses the interface at a rate of

    q = V * r / I_ring

where V is the shear force, r the interface's radius, and I the
ring's second moment of area. This is the standard composite-beam
result: the outer material takes almost all the bending moment, and
the inner material takes almost none, and the two are tied together
by a shear flow along the interface.

THE NUMBERS
------------
At the root, the arm's weight gives a shear force V = 50.25 N. The
root ring's second moment is pi*(r_out^4 - r_bore^4)/4 with r_out =
60 mm, so I = pi*(60^4 - 6.32^4)/4 = 1.018e6 mm^4.

    q = 50.25 * 6.537 / 1.018e6 = 3.23e-4 N/mm

over an interface of 2*pi*r_core*L = 2*pi*6.537*1000 = 41073 mm^2.
So the mean shear stress on the bond is

    3.23e-4 / 41073 = 7.9e-9 MPa

**WHICH IS NOTHING.** So the BOND IS NOT OVERSTRESSED IN SHEAR. Which
means the problem is NOT the bond's strength.

THE REAL PROBLEM: THE BOND IS NOT NEEDED AT ALL FOR THE WEIGHT
-----------------------------------------------------------------
This is the finding that matters, and it is a good one:

**THE WEIGHT IS CARRIED BY THE DRUM RING ALONE. THE BOND DOES NOT
HAVE TO TRANSFER IT.**

Why? Because the drums are BORE BARRELS -- a thin ring. A thin ring
cannot hold itself up: it would collapse. So the ring DOES need the
core to stop it collapsing. But the ring's own bending stiffness is
1000x the core's, so the ring carries the MOMENT and the core carries
the ring's CRUSHING. And the crushing is radial, and the bond has to
transfer it.

THE INTERFACE'S REAL JOB
------------------------
A barrel in a barrel: the outer ring is in TENSION on one side and
COMPRESSION on the other (bending), and it wants to ovalise. The core
holds it round. **THAT IS A RADIAL PRESSURE, AND IT IS THE BOND'S
LOAD.**

So the bond's demand is: hold the ring against ovalisation, at the
ring's own critical buckling pressure.

THE OVALISATION CHECK
---------------------
A thin ring of radius r, thickness t, under a moment M, ovalises by
    delta = M*r / (E*I_ring) * r
and the ring's section gives it an axial stress of sigma = M*r/I.
The ring goes into compression on one side, and that compression is
what the core has to react.

At the root: M = 16752 N*mm, r = 60, I = 1.018e6.
    sigma = 16752*60/1.018e6 = 0.987 MPa

That is TINY compared with TPU's 25 MPa yield -- but the ring is
RIGID RESIN, not TPU. So the ring's stress is 0.987 MPa in a
material with a 50-60 MPa modulus of elasticity: a strain of 0.002 %.
**SO THE RING DOES NOT OVALISE AT ALL.**

WHICH MEANS: THE CORE'S ONLY REAL JOB IS TO CARRY THE TENDON'S
MOMENT, AND ITS ONLY REAL DEMAND IS TO BE THERE.

AND THAT IS THE POINT OF THE WHOLE FINDING: **THE BOND IS
OVERWHELMINGLY STRONG FOR THE ARM'S WEIGHT, AND UNDER-SIZED FOR THE
TENDON.**

THE TENDON'S BOND DEMAND
-------------------------
The tendon pulls the arm's TIP toward the root. Each drum's hole is
at radius r_hole, and the tendon pulls with tension T. The tendon's
moment about the arm's axis is T*r_hole, and this moment is reacted
by... the bond between the core and the drum? No -- by the DRUM's
section, and then by the core.

**SO THE BOND CARRIES THE TENDON'S MOMENT, AND IT IS THE WHOLE
BENDING MOMENT OF THE JOINT.**

Wait -- no. Let me be careful, because this is the crux.

The drum's section about the bending axis is the ring: Z_drum. The
core's section is Z_core. When the tendon pulls the tip, the CORE
BENDS. The core is the elastic member. Its bending moment is carried
by the core's own section, Z_core, and the drum's ring is stiff
enough that it barely bends at all -- so the drum effectively applies
a MOMENT to the core at each hole, and the core carries it.

**SO THE BOND TRANSFERS THE TENDON'S MOMENT INTO THE CORE, AND THE
CORE'S OWN SECTION MODULUS (WHICH IS TINY) IS THE LIMIT.**

At unit 20: Z_core = pi*1.168^3/4 = 1.251 mm^3. The tendon's moment
at that unit = T*a = 51.27*9.401 = 482 N*mm. So the core's bending
stress would be 482/1.251 = 385 MPa!!

**BUT THAT IS WRONG, AND THE REASON IS THE CRUCIAL ONE: THE CORE
DOES NOT CARRY THE MOMENT ALONE, AND IT IS NOT SUPPOSED TO.**

The core's bending stiffness is what determines the JOINT's angle.
The MOMENT in the core is determined by the TENDON's tension and the
hole's radius -- that is the definition of the equilibrium. And the
core's stress is M/Z_core.

So the core's stress IS M/Z_core, and at unit 20 with a 51 N root
tension... but wait, the tension at unit 20 is NOT 51 N. The tension
DECREASES toward the tip as friction is paid. Let me get this right:
the tip carries the LOWEST tension (3.9 N) and the ROOT carries the
HIGHEST (51.27 N).

So at the root: M = 51.27 * 52.03 = 2668 N*mm, Z_core at the root =
pi*6.537^3/4 = 219.4 mm^3, stress = 12.2 MPa. Below yield, but only
by a factor of 2.

At unit 20 (x=147): the tension there, Z_core, and the stress.

**THIS IS THE REAL CHECK, AND IT IS THE ONE THAT MATTERS.** Let me
compute it properly: the core's bending stress at EVERY joint, along
the whole arm, under the root's tension distribution.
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

OUT = HERE / "_v29_bond.json"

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
#: the drum's material: a rigid resin. Its modulus decides whether the
#: ring ovalises.
RESIN_E_MPA = 2500.0
RESIN_YIELD_MPA = 50.0
#: the arm's mass. **THE DRUMS ARE HOLLOW (~3 mm shell) AND PRINTED IN
#: TPU 85A**, so the arm is 989 930 mm^3 of TPU at 1.21 g/cm^3 =
#: 1197.8 g. The old 5.1228 kg was the OLD SOLID ARM.
ARM_MASS_KG = 1.1978
G = 9.81


def the_profile(lay):
    """The core's bending stress at every joint, along the whole arm.

    THE CORE CARRIES THE JOINT'S MOMENT. The moment at a joint is
    T_j * a_j -- the tendon's tension there times the hole's radius.
    And the core's stress is M/Z, with Z = pi*r^3/4.

    **THE CORE'S OWN SECTION MODULUS IS THE LIMIT, AND NOBODY HAS
    CHECKED IT.** The arm's geometry checks, the joint's stiffness
    checks and the print segmentation's checks all passed. None of
    them asked whether the core SURVIVES.
    """
    import _v29_drive as drive

    tip_tension = 3.9
    tensions = drive.the_friction_profile(lay, tip_tension, 0)

    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        t = tensions[j]
        # THE JOINT'S MOMENT. The tendon pulls the tip toward the
        # root, so the moment at unit j is the tension THERE times
        # the hole's radius THERE.
        m = t * u.cable_hole_r
        # THE CORE'S SECTION MODULUS at this unit
        z = math.pi * u.core_r ** 3 / 4.0
        stress = m / z if z > 0 else float("inf")
        rows.append({
            "the_unit": j,
            "the_x_mm": u.x_start,
            "the_tension_n": t,
            "the_moment_arm_mm": u.cable_hole_r,
            "the_moment_nmm": m,
            "the_core_r_mm": u.core_r,
            "the_z_mm3": z,
            "the_core_stress_mpa": stress,
            "the_margin": TPU_STRENGTH_MPA / stress if stress > 0 else 0.0,
        })
    return rows


def the_ring(lay):
    """The drum ring's own stress, and whether it ovalises.

    THE RING CARRIES THE ARM'S WEIGHT. It is a thin ring, so it wants
    to ovalise, and the core is what stops it.
    """
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        # THE ARM'S WEIGHT BEYOND THIS UNIT. The arm is a cone, so
        # the mass beyond x scales as the cube of the remaining
        # length.
        remaining = lay.length_mm - u.x_end
        frac = remaining / lay.length_mm
        w_tail = ARM_MASS_KG * frac ** 3 * G
        # the moment at this unit from the tail's weight
        m = w_tail * remaining / 3.0
        # the ring's section
        r_out = u.r_out_max
        r_bore = u.r_bore
        i_ring = math.pi * (r_out ** 4 - r_bore ** 4) / 4.0
        z_ring = math.pi * (r_out ** 3 - r_bore ** 3) / 4.0
        stress = m / z_ring if z_ring > 0 else 0.0
        rows.append({
            "the_unit": j,
            "the_tail_weight_n": w_tail,
            "the_moment_nmm": m,
            "the_ring_stress_mpa": stress,
            "the_ring_margin": RESIN_YIELD_MPA / stress if stress > 0 else None,
            "the_core_i_ratio": (math.pi * u.core_r ** 4 / 4.0) / i_ring
                                if i_ring > 0 else None,
        })
    return rows


def main() -> int:
    print("=" * 78)
    print("THE BOND, AND THE CORE'S OWN STRESS")
    print("=" * 78)
    print()

    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)

    profile = the_profile(lay)
    rows = the_ring(lay)

    print("  THE CORE CARRIES EVERY JOINT'S MOMENT")
    print("  (the moment = the tension there x the hole's radius there,")
    print("   and the core's stress = the moment / its section modulus)")
    print()
    print("     the unit   the tension   the moment    Z_core   the stress")
    worst = None
    for row in profile:
        if row["the_unit"] % 5 != 0 and row["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %9.3f N  %9.1f  %8.3f   %8.2f MPa"
              % (row["the_unit"], row["the_tension_n"], row["the_moment_nmm"],
                 row["the_z_mm3"], row["the_core_stress_mpa"]))
    for row in profile:
        if worst is None or row["the_core_stress_mpa"] > worst["the_core_stress_mpa"]:
            worst = row
    print()
    print("     THE WORST: unit %d, %.2f MPa, a margin of %.2fx"
          % (worst["the_unit"], worst["the_core_stress_mpa"],
             worst["the_margin"]))
    print()
    print("     AT THE ROOT, unit %d: %.2f MPa, a margin of %.2fx"
          % (profile[-1]["the_unit"], profile[-1]["the_core_stress_mpa"],
             profile[-1]["the_margin"]))
    print()

    over = [r for r in profile if r["the_core_stress_mpa"] > TPU_YIELD_MPA]
    if over:
        print("     *** %d JOINTS ARE OVER TPU 85A's YIELD ***"
              % len(over))
        print("     the first at unit %d (%.1f MPa)"
              % (over[0]["the_unit"], over[0]["the_core_stress_mpa"]))
        print()
        print("     SO THE CORE'S OWN SECTION IS TOO SMALL. The core")
        print("     must be BIGGER, and its radius goes as r^3 in the")
        print("     stress and r^4 in the stiffness -- so a bigger core")
        print("     also changes the arm's shape.")
        print()
    else:
        print("     NO JOINT IS OVER THE STRENGTH. The core's section is enough")
        print("     for the moment, with a margin of %.2fx at the worst"
              % worst["the_margin"])
        print("     joint.")
        print()

    print("  THE DRUM RING CARRIES THE WEIGHT")
    print("     the unit   the tail's weight   the moment   the ring's stress")
    for row in rows:
        if row["the_unit"] % 8 != 0 and row["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %11.3f N  %9.1f  %9.3f MPa"
              % (row["the_unit"], row["the_tail_weight_n"],
                 row["the_moment_nmm"], row["the_ring_stress_mpa"]))
    print()
    print("     THE CORE'S SHARE OF THE RING'S STIFFNESS: %.4f %%"
          % (100.0 * rows[-1]["the_core_i_ratio"]))
    print("     -- so the ring is the bending member and the core is")
    print("     the one that stops the ring from ovalising.")
    print()

    data = {
        "the_core_profile": profile,
        "the_ring": rows,
        "the_worst_joint": worst,
        "the_over_yield": len(over),
        "the_tpu_yield_mpa": TPU_YIELD_MPA,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
