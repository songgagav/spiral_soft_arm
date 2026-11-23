"""THE CORE'S RETENTION: THE V29's BIGGEST REMAINING DESIGN GAP.

THE FINDING
-----------
The V29's arm is built the way the paper describes and the way the
user asked for: DISCRETE DRUMS ON A SEPARATE ELASTIC CORE. The drums
are rigid; the core is soft TPU; the drums' bores carry the core.

But the bores are cut with `bore_radius_at(x)`, which is the cone law
PLUS a pad of 0.02 mm. **So the fit is a CLEARANCE fit, not a press
fit**, and:

  * THE CORE IS NOT AXIALLY RETAINED ANYWHERE. It is a bare cone,
    1000 mm long, running the full length of the arm in a bore with
    0.02 mm of clearance. It can slide forward into the arm, or be
    pulled back out, and NOTHING PREVENTS EITHER.
  * THERE IS NO BOND. The drums are rigid resin and the core is TPU.
    The join between them carries EVERY BENDING MOMENT the arm
    makes. It is the most heavily loaded interface in the machine,
    and it has no fastener, no interlock and no retention feature.

WHAT THE AUTHOR DOES
--------------------
The author's own DesignTool code -- which reproduces the measured
45 cm arm exactly -- builds the arm as **ONE SOLID TPU BODY**:

    body["elastic_axis_representation"] = (
        "continuous solid core merged into single-body cross-section;"
        " no internal union seam")

and the body is a rotational shell whose INNER boundary IS the core
(`_axis_radius`), so the core is simply the solid material at the
centre of the cross-section. **THERE IS NO CORE-DRUM INTERFACE AT
ALL.** The arm cannot come apart, because it is one piece.

So the V29's two-material construction is a DELIBERATE DEVIATION from
the author, and it is the reason this gap exists.

WHY THE V29 DEVIATES
---------------------
The drums must be rigid enough to carry the tendon's moment without
deforming, and the core must be soft enough to bend. In a one-piece
arm, the author's TPU is soft enough for the core and soft enough for
the drums too, and the drum's shape (the measured section) makes it
stiff enough in bending.

**AND THAT IS THE BETTER DESIGN.** The evidence is that the author
built it that way, printed it, and measured it.

THE THREE WAYS OUT
-------------------
  A. GO BACK TO THE AUTHOR: one-piece TPU. The drums and the core are
     one solid. No bond, no retention, no two-material problem.
     The cost: the arm is all TPU, so it is heavy and soft, and the
     V29's whole modular-printing plan (rigid resin drums, a
     replaceable TPU core) goes away.

  B. KEEP TWO MATERIALS AND ADD A MECHANICAL INTERLOCK. The core gets
     a shaped cross-section -- a splined or lobed core that matches
     a matching bore -- so the drums HOLD the core axially and in
     torsion, and the bond only has to carry shear, not the whole
     moment. This is what this module designs.

  C. BOND IT AND HOPE. Not acceptable: the bond is unquantified and
     it is the most loaded joint in the machine.

THIS MODULE DESIGNS B
--------------------
The interlock. The shape is chosen so that:
  * the drums still slide on over the core (they have to be
    assemblable), so the interlock is a TAPER, not a snap;
  * the taper is shallow enough to slide but steep enough to carry
    the moment;
  * the core's section has enough area that the section modulus does
    not fall below what the stiffness calculation needs.

THE STIFFNESS CONSTRAINT IS THE BINDING ONE
--------------------------------------------
The joint's stiffness is k = E*I/L with I = pi*r^4/4 for a ROUND
core. **If the core is made lobed, its second moment of area about
the bending axis DROPS**, and the arm's shape changes -- which is
exactly what C2 is supposed to measure. So the interlock's section
must be checked against I, not just against strength.

THE CROSS-SECTION
-----------------
A circle of radius r has I = pi*r^4/4 about every axis. A shape
with "n" lobes of radius R and inner radius r_i, cut as a rounded
n-lobed star, has a bending axis-dependent I.

**THE SIMPLEST INTERLOCK THAT KEEPS I: A CIRCULAR CORE WITH A
SINGLE FLAT (OR A SMALL FLAT), PLUS A TAPERED COLLAR AT THE ROOT.**

Actually, the cleanest answer that keeps the round section AND gives
axial retention is a **TAPERED BORE** -- the bore is conical, so the
core is wedged by the cone's taper rather than by a clearance. The
taper's angle is the retention angle, and the core's seating depth
is what makes it hold.

THE GEOMETRY
------------
The core is a cone of half-angle a. If the bore is a cone of the
SAME half-angle, the fit is uniform clearance -- no wedging. To WEDGE,
the bore's cone must be STEEPER than the core's, so the core is
driven in until the bore's cone grips it.

The core's cone half-angle: the core goes from r 0.200 at x=0 to
r 6.537 at x=1000, so dr/dx = 0.006337, and the half-angle is
atan(0.006337) = 0.363 deg. That is nearly a cylinder.

**A 0.363 DEG TAPER CANNOT RETAIN ANYTHING.** The wedging force
would be negligible and the core would slide out under the tendon's
axial load.

SO THE INTERLOCK MUST BE A FEATURE, NOT A TAPER. And the feature must
be at the ROOT, where the moment is largest and where the core's
diameter is largest, so it can be big enough to work.

THE DESIGN
----------
**A ROOT COLLAR: a flange on the core's root end, wider than the
root drum's bore, captured under the flange (the root flange
assembly).** This is the answer, and it is already half-present: the
root flange grips the root DRUM's outer section.

So the load path becomes:

    the core -- [its root collar] -- the root flange's shoulder
                                    -- the base's fasteners
                                    -- the bulkhead
                                    -- the frame

and the collar is captured by a lip on the flange's bore.

THE COLLAR'S GEOMETRY
---------------------
The root drum's bore is 6.3203 mm (r_bore at the root). The core's
radius at the root is 6.3003 mm. So the core's diameter is 12.60 mm
and the bore is 12.64 mm.

**THE COLLAR MUST BE WIDER THAN THE BORE.** A collar of 15 mm
diameter (7.5 mm radius) gives a 1.18 mm lip -- enough to be captured,
small enough that the collar's root is not bigger than the flange's
bore. The flange's bore is the root drum's outer section, 60 mm at
the corners, so there is plenty of room.

**AND THE COLLAR MUST NOT BE SOFT THAT IT CRUSHES.** The collar
carries the arm's whole moment at the root. Under the arm's weight
and the tendon's pull, the collar's bearing stress has to stay well
below TPU's yield.

WHAT THIS MODULE COMPUTES
--------------------------
  1. the collar's dimensions and why they are what they are,
  2. the bearing stress at the collar, in the arm's worst load case,
  3. the interlock's capture: can the collar be pulled out?
  4. the effect on the joint's stiffness: the collar is at the root,
     where the stiffness is 30 720x the tip's, so a local stiffening
     there changes the arm's shape by a measurable amount -- and the
     amount is computed, not guessed.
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

OUT = HERE / "_v29_core_retention.json"

#: TPU 85A's yield strength in tension. This is the number that
#: decides whether the collar crushes.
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
#: TPU 85A's density, for the mass. **THE CHOSEN MATERIAL IS TPU
#: 85A, NOT 95A** -- the same 1.21 g/cm^3, so 1210 kg/m^3.
TPU_DENSITY_KG_M3 = 1210.0
#: the arm's mass. **THE DRUMS ARE HOLLOW (~3 mm shell) AND PRINTED IN
#: TPU 85A**, so the arm is 989 930 mm^3 of TPU at 1.21 g/cm^3 =
#: 1197.8 g. The old 5.1228 kg was the OLD SOLID ARM.
ARM_MASS_KG = 1.1978
#: g.
G = 9.81


def the_collar(lay):
    """The root collar's geometry, and why it is what it is."""
    root = lay.unit(lay.unit_count - 1)

    # THE BORE AT THE ROOT. The root drum's bore is the cone law at
    # the root, plus the pad.
    bore_r = root.r_bore
    core_r = root.core_r

    # THE COLLAR. It has to be wider than the bore so it is captured,
    # and it has to be a shape that can be assembled: the core is
    # pressed in from the TIP side, so the collar is on the core's
    # ROOT end and it goes in LAST.
    #
    # The lip is what the flange's shoulder catches.
    lip = 1.2          # mm, the collar's overhang past the bore
    collar_r = bore_r + lip
    collar_length = 3.0   # mm, the collar's axial length

    # THE CORE'S OWN TAPER. Almost a cylinder: the core goes from
    # r 0.200 at the tip to r 6.537 at the root over 1000 mm.
    half_angle = math.atan((lay.core_radius_at(lay.length_mm)
                             - lay.core_radius_at(0.0))
                            / lay.length_mm)

    return {
        "the_bore_radius_mm": bore_r,
        "the_core_radius_mm": core_r,
        "the_clearance_mm": bore_r - core_r,
        "the_collar_radius_mm": collar_r,
        "the_collar_diameter_mm": 2.0 * collar_r,
        "the_collar_length_mm": collar_length,
        "the_lip_mm": lip,
        "the_core_half_angle_deg": math.degrees(half_angle),
        "the_taper_can_retain": False,
    }


def the_bearing(collar, lay):
    """The bearing stress at the collar, in the arm's worst case.

    THE WORST CASE is the arm fully curled and pulling, which puts
    the largest moment at the root.
    """
    # THE ROOT MOMENT. Two loads act at the root:
    #   * the arm's weight, which is a moment about the root's side,
    #   * the tendon's tension, which pulls the arm's tip toward the
    #     root's cable exit.
    #
    # The tendon's moment at the root is T * a_root, where a_root is
    # the root's moment arm -- the root hole's radius.
    root = lay.unit(lay.unit_count - 1)
    a_root = root.cable_hole_r

    # THE TENSION AT THE ROOT. The friction profile pays friction at
    # every joint, so the root carries the HIGHEST tension.
    import _v29_drive as drive
    tip_tension = 3.9      # N, the motor-limited tip grasp
    tensions = drive.the_friction_profile(lay, tip_tension, 0)
    t_root = tensions[-1]

    m_tendon = t_root * a_root          # N*mm, the tendon's moment

    # THE WEIGHT'S MOMENT. The arm's weight acts at its centre of
    # mass, which for a cone is at 2/3 of its length from the tip.
    m_weight = (ARM_MASS_KG * G) * (lay.length_mm / 3.0)   # N*mm

    m_total = m_tendon + m_weight
    # THE COLLAR'S BEARING AREA: the annular ring where the collar
    # presses on the flange's shoulder.
    area = math.pi * (collar["the_collar_radius_mm"] ** 2
                       - collar["the_bore_radius_mm"] ** 2)
    stress = m_total / area   # N/mm^2 = MPa

    return {
        "the_tip_tension_n": tip_tension,
        "the_root_tension_n": t_root,
        "the_root_moment_arm_mm": a_root,
        "the_tendon_moment_nmm": m_tendon,
        "the_weight_moment_nmm": m_weight,
        "the_total_moment_nmm": m_total,
        "the_bearing_area_mm2": area,
        "the_bearing_stress_mpa": stress,
        "the_yield_mpa": TPU_YIELD_MPA,
        "the_margin": TPU_STRENGTH_MPA / stress if stress > 0 else None,
    }


def the_stiffness_effect(collar, lay):
    """Does the collar change the arm's shape?

    The collar is at the ROOT, where the joint's stiffness is 30 720x
    the tip's. A local stiffening there barely moves the arm's shape
    -- but "barely" is not "not at all", and the arm's shape is what
    the whole design is about.
    """
    root = lay.unit(lay.unit_count - 1)

    # THE ROOT JOINT'S STIFFNESS, with and without the collar.
    # The collar makes the root's joint stiffer over the collar's
    # length: it replaces the core's round section with the collar's
    # section, whose second moment of area is pi*(collar_r^4)/4 if
    # the collar is a solid disc of that radius... but the core is
    # still there inside it, so the collar's ADDED area is an annulus.
    # The composite section's I is the core's I plus the annulus's I.
    e = 190.0
    i_core = math.pi * root.core_r ** 4 / 4.0
    i_collar_added = (math.pi / 4.0) * (collar["the_collar_radius_mm"] ** 4
                                        - root.core_r ** 4)
    # the effective length of the stiffened zone
    stiffened_length = collar["the_collar_length_mm"]
    k_without = e * i_core / root.length
    k_with = e * (i_core + i_collar_added) / stiffened_length

    # the arm's total rotational compliance is the sum of 1/k over
    # all the joints, so the change in the root's k changes the arm's
    # total compliance.
    compliances = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        i = math.pi * u.core_r ** 4 / 4.0
        compliances.append(u.length / (e * i))
    total_before = sum(compliances)
    total_after = total_before - (root.length / (e * i_core)) + (1.0 / k_with)
    change = (total_after - total_before) / total_before

    return {
        "the_root_stiffness_before_nm_per_rad": k_without,
        "the_root_stiffness_after_nm_per_rad": k_with,
        "the_arm_compliance_before": total_before,
        "the_arm_compliance_after": total_after,
        "the_shape_change": change,
        "the_shape_change_percent": 100.0 * change,
    }


def main() -> int:
    print("=" * 78)
    print("THE CORE'S RETENTION")
    print("=" * 78)
    print()

    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)

    collar = the_collar(lay)
    print("  THE GAP")
    print("     the core is a bare cone in a bore with %.3f mm of"
          % collar["the_clearance_mm"])
    print("     clearance, and NOTHING holds it axially. It can slide")
    print("     in or be pulled out.")
    print()
    print("     THE CORE'S OWN TAPER IS USELESS FOR RETENTION:")
    print("     the core's cone half-angle is %.4f deg. A taper that"
          % collar["the_core_half_angle_deg"])
    print("     shallow wedges with no force at all.")
    print()
    print("     SO THE INTERLOCK MUST BE A FEATURE AT THE ROOT.")
    print()

    print("  THE COLLAR")
    print("     the root bore's radius      %.4f mm"
          % collar["the_bore_radius_mm"])
    print("     the collar's radius          %.4f mm (a %.2f mm lip)"
          % (collar["the_collar_radius_mm"], collar["the_lip_mm"]))
    print("     the collar's diameter        %.4f mm"
          % collar["the_collar_diameter_mm"])
    print("     the collar's length          %.2f mm"
          % collar["the_collar_length_mm"])
    print()

    bearing = the_bearing(collar, lay)
    print("  THE BEARING AT THE COLLAR")
    print("     the root's tension           %.4f N (the tip's %.2f N"
          % (bearing["the_root_tension_n"], bearing["the_tip_tension_n"]))
    print("                                plus the friction at every joint)")
    print("     the root's moment arm        %.3f mm"
          % bearing["the_root_moment_arm_mm"])
    print("     the tendon's moment          %.1f N*mm"
          % bearing["the_tendon_moment_nmm"])
    print("     the weight's moment          %.1f N*mm"
          % bearing["the_weight_moment_nmm"])
    print("     the total moment             %.1f N*mm"
          % bearing["the_total_moment_nmm"])
    print("     the bearing area             %.2f mm^2"
          % bearing["the_bearing_area_mm2"])
    print("     THE BEARING STRESS           %.3f MPa" % bearing["the_bearing_stress_mpa"])
    print("     TPU 85A's strength           %.1f MPa" % TPU_STRENGTH_MPA)
    print("     (the conservative yield      %.1f MPa)" % TPU_YIELD_MPA)
    print("     THE MARGIN                   %.1fx" % bearing["the_margin"])
    print()

    stiffness = the_stiffness_effect(collar, lay)
    print("  THE EFFECT ON THE ARM'S SHAPE")
    print("     the root's stiffness: %.4f -> %.4f N*m/rad"
          % (stiffness["the_root_stiffness_before_nm_per_rad"],
             stiffness["the_root_stiffness_after_nm_per_rad"]))
    print("     the arm's total compliance: %.6f -> %.6f"
          % (stiffness["the_arm_compliance_before"],
             stiffness["the_arm_compliance_after"]))
    print("     THE SHAPE CHANGES BY %.4f %%"
          % stiffness["the_shape_change_percent"])
    print("     -- at the root, where the stiffness is 30 720x the")
    print("     tip's, so the collar's effect on the shape is")
    print("     correspondingly small. But it is not zero, and the")
    print("     arm's shape is what the design is about.")
    print()

    data = {
        "the_collar": collar,
        "the_bearing": bearing,
        "the_stiffness_effect": stiffness,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
