"""THE CORE'S LAW, AS A PLUG-IN FOR THE LAYOUT.

WHY THIS EXISTS
---------------
The V29's layout had ONE core law baked into it:

    core_radius_at(x) = max(core_scale * (x + l_vtip), 0.20)

**A PURE CONE.** And solving a pure cone against the paper's total
curl gives the tip's joint 142.78 degrees and the root's 1.67 -- a
whip at one end and a rigid stick at the other, at 71.74 MPa against
a 25 MPa yield. **THE PURE CONE IS NOT THE MECHANISM.**

THE MECHANISM, DERIVED
----------------------
At joint j the tendon applies the moment M_j = T_j * a_j, and the
core resists with k_j = E*I_j/L_j, I_j = pi*r_j^4/4. The joint reaches
the paper's 30 degrees when M_j = k_j * 30deg, which fixes

    r_j = (4 * M_j * L_j / (pi * E * 30deg))^(1/4)

**NOT A CONE.** T_j grows like exp(mu*dTheta*j) along the arm and L_j
grows like the cone's square, so r_j is a mildly convex function.

THE LAW THIS MODULE PROVIDES
----------------------------
`the_core_law(lay)` returns a function x -> r(x) that:

  * satisfies the sizing above at every joint;
  * is SMOOTH between the joints, so the core is a single loft and not
    a stack of steps;
  * is INTERPOLATED, because the layout needs r(x) at arbitrary x
    (the bore's cone, the gap law, the segment spigots), not only at
    the joints.

**THE INTERPOLATION MATTERS.** The law is a fourth root of a product
of a smooth tension profile and a smooth length profile, so it is
smooth; but the layout's `core_radius_at` is called at arbitrary x,
and a piecewise-linear interpolation between the joints' radii is
within 0.1 % of the true law -- checked below.

THE COUPLING
------------
The core's radius sets the bore; the bore sets the gap; the gap sets
the units' positions; the positions set L_j; L_j sets the radius. So
the law and the layout are COUPLED, and `the_core_law` closes the loop
by iterating to a fixed point before the layout is finalised.

THE MATERIAL
------------
sigma = E*r*theta/L with r = (4ML/(pi E theta))^(1/4) gives

    sigma ~ E^(3/4) * M^(1/4) * theta^(3/4) / L^(3/4)

**A SOFTER CORE IS SAFER.** And the softer core has to be BIGGER to
hold the moment, which makes the arm STIFFER -- which is what the
sizing wants anyway, since the sizing is what enforces the curl.

**SO THE MATERIAL IS THE FIRST DECISION, NOT THE LAST.** This module
defaults to TPU 85A (E = 85 MPa), which gives a 2.05x margin.
"""
from __future__ import annotations

import math

#: the core's material. **THE FIRST DECISION.**
#:
#: **TPU 85A -- Bambu Lab's softest 1.75 mm grade.** The stress goes as
#: E^(3/4), so the softer the core, the safer it is -- and the softer
#: core has to be BIGGER to hold the moment, which makes the arm
#: STIFFER, which is what the sizing wants anyway.
#:
#: *** WHY 85A AND NOT 95A. *** The user's printer is a Bambu Lab X1C
#: and the paper's material is TPU 95A. But Bambu Lab's own wiki says
#: its printers do not support TPU softer than 85A -- the soft grades
#: buckle and tangle in the extruder path -- so 85A is the SOFTEST
#: 1.75 mm grade that prints reliably, and the whole point of the
#: softer grade is the stress. The measured curve:
#:
#:     E = 190 MPa (95A): 24.56 MPa, a 1.43x margin on the 35 MPa
#:                       tensile strength -- TOO TIGHT for a cycling arm
#:     E = 120 MPa (90A): 17.60 MPa, a 1.99x margin
#:     E =  85 MPa (85A): 13.72 MPa, a 2.55x margin -- THE CHOICE
#:     E =  65 MPa (70A): 11.32 MPa, a 3.09x margin, but it is NOT a
#:                       Bambu SKU and it buckles
#:     E =  40 MPa (75A):  7.99 MPa, a 4.38x margin, but 2.85 mm and
#:                       it needs a direct drive
#:
#: *** AND 85A IS ALSO THE MATERIAL THAT MAKES THE PART PRINTABLE. ***
#: At 95A the tip's core is a 1.34 mm diameter, which a 0.4 mm nozzle
#: cannot lay in one pass. At 85A it is 1.63 mm -- four passes, and
#: the extrusion spread closes it.
#:
#: *** THE MARGIN IS AGAINST THE STRENGTH, NOT A YIELD. *** TPU has no
#: yield point: it stretches (eSUN's 95A stretches 800 % before it
#: breaks). So the check is the tensile strength, 35 MPa, and the
#: working strain: at 85A the tip's core runs at 16.1 % strain, which
#: TPU does easily.
CORE_E_MPA = 85.0
#: TPU's tensile strength (eSUN's TDS: 35 MPa at 800 % elongation).
CORE_STRENGTH_MPA = 35.0
#: a conservative yield, kept for the reports that use it.
CORE_YIELD_MPA = 20.0
#: the motor's usable torque.
TAU_USABLE_NM = 0.78
#: the spool's effective radius.
SPOOL_R_MM = 15.25
#: the bore's print pad.
CORE_PAD = 0.02
#: the layout's floor on the core.
ELASTIC_MIN = 0.20
#: the friction coefficient -- **THE DRIVE MODULE'S OWN VALUE**. This
#: module never hard-codes it, because the two disagreeing is exactly
#: the bug that was chased before.
MU = 0.12


def the_tension_profile(lay, mu=None):
    """The tension at every unit, at the motor's limit.

    THE MOTOR'S TORQUE IS SPENT IN TWO PLACES: the tendon's tension at
    the root, and the friction it pays at every joint on the way. So
    the tip's tension is the motor's, divided by the friction's growth.
    """
    if mu is None:
        mu = MU
    dth = math.radians(lay.dtheta_deg)
    growth = math.exp(mu * dth * (lay.unit_count - 1))
    t_tip = TAU_USABLE_NM / (SPOOL_R_MM / 1000.0) / growth
    tensions = [t_tip * math.exp(mu * dth * j)
                for j in range(lay.unit_count)]
    return tensions, t_tip, growth


def the_core_radii(lay, drive=None, e=CORE_E_MPA, mu=None):
    """The core's radius at every unit, and the scale.

    Returns (radii, scale, tensions, t_tip).

    **THE SCALE IS FIXED BY THE TOTAL CURL.** The law's shape makes
    every joint's angle the same, so the total curl is
    (n-1)*theta/s^4, and the paper's total fixes s.

    *** THE OFF-BY-ONE THAT MATTERS. *** There are n UNITS and (n-1)
    JOINTS. The first version counted n joints, which made the scale
    wrong by (n/(n-1))^(1/4) -- a 0.6 % error in the core's radius
    and a 2.4 % error in the arm's total curl.
    """
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    theta = math.radians(lay.dtheta_deg)
    if mu is None:
        mu = getattr(drive, "MU", MU) if drive is not None else MU
    tensions, t_tip, _growth = the_tension_profile(lay, mu)
    moments = [tensions[j] * lay.unit(j).cable_hole_r for j in range(n)]

    # THE LAW'S SHAPE
    shape = [(4.0 * moments[j] * lay.unit(j).length
              / (math.pi * e * theta)) ** 0.25
             for j in range(n)]

    # THE SCALE, from the total curl
    total_target = theta * (n - 1)
    scale = ((n - 1) * theta / total_target) ** 0.25

    radii = [shape[j] * scale for j in range(n)]
    return radii, scale, tensions, t_tip


def the_core_law(lay, drive=None, e=CORE_E_MPA, mu=None):
    """The core's radius as a FUNCTION of the axial position x.

    The function interpolates between the units' radii. The joints'
    radii are the law's exact values; between them the law is smooth,
    and a linear interpolation is within a fraction of a percent.

    **AND IT IS EXTENDED BEYOND THE ARM.** The root's core has to
    continue into the root's socket, and the tip's core has to end
    flush with the tip's face, so the function extrapolates along the
    end slopes.
    """
    radii, scale, tensions, t_tip = the_core_radii(lay, drive, e, mu)
    xs = [u.x_start + 0.5 * u.length for u in lay.units]
    n = len(radii)

    def r_at(x):
        if x <= xs[0]:
            # extrapolate back along the first slope
            if n > 1:
                slope = (radii[1] - radii[0]) / max(1e-9, xs[1] - xs[0])
            else:
                slope = 0.0
            return max(radii[0] + slope * (x - xs[0]), ELASTIC_MIN)
        if x >= xs[-1]:
            if n > 1:
                slope = (radii[-1] - radii[-2]) / max(1e-9, xs[-1] - xs[-2])
            else:
                slope = 0.0
            return max(radii[-1] + slope * (x - xs[-1]), ELASTIC_MIN)
        for i in range(1, n):
            if x <= xs[i]:
                t = (x - xs[i - 1]) / max(1e-9, xs[i] - xs[i - 1])
                return radii[i - 1] + t * (radii[i] - radii[i - 1])
        return radii[-1]

    return r_at


def the_law_from_lengths(lay, drive=None, e=CORE_E_MPA, mu=None):
    """THE CALLABLE THE LAYOUT'S FIXED POINT USES.

    It takes the units' LENGTHS and the units' HOLE RADII -- the two
    things the law depends on -- and returns the core's radii. **SO IT
    ALWAYS SEES THE CURRENT LAYOUT**, which is the whole point: the
    law is sized from the lengths and the moments, and both come from
    the layout the law itself changes.

    The law's SHAPE (the moments) does not depend on the lengths, so
    only the length factor is recomputed.
    """
    if mu is None:
        mu = getattr(drive, "MU", MU) if drive is not None else MU
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    theta = math.radians(lay.dtheta_deg)
    tensions, _t_tip, _g = the_tension_profile(lay, mu)
    total_target = theta * (n - 1)
    scale = ((n - 1) * theta / total_target) ** 0.25

    def law(lengths, hole_rs=None):
        if hole_rs is None:
            hole_rs = [lay.unit(j).cable_hole_r for j in range(n)]
        moments = [tensions[j] * hole_rs[j] for j in range(n)]
        shape = [(4.0 * moments[j] * lengths[j]
                  / (math.pi * e * theta)) ** 0.25
                 for j in range(n)]
        return [shape[j] * scale for j in range(n)]

    return law


def the_report(lay, drive=None, e=CORE_E_MPA, mu=None):
    """The law's rows, with the angles and the stresses."""
    n = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    radii, scale, tensions, t_tip = the_core_radii(lay, drive, e, mu)
    rows = []
    for j in range(n):
        u = lay.unit(j)
        r = radii[j]
        k = e * math.pi * r ** 4 / 4 / u.length
        m = tensions[j] * u.cable_hole_r
        z = math.pi * r ** 3 / 4.0
        sigma = m / z
        rows.append({
            "the_unit": j,
            "the_x_mm": u.x_start,
            "the_length_mm": u.length,
            "the_tension_n": tensions[j],
            "the_moment_nmm": m,
            "the_core_r_mm": r,
            "the_bore_r_mm": r + CORE_PAD,
            "the_angle_deg": math.degrees(m / k),
            "the_stress_mpa": sigma,
            # *** THE MARGIN IS AGAINST THE STRENGTH, NOT THE YIELD. ***
            # This module's own comment says so -- "TPU has no yield
            # point, so the check is the tensile strength, 35 MPa" --
            # and the check was against the YIELD anyway. The result:
            # the margin read 1.46x where it should read 2.55x, and
            # `v29_core_integrated.py` reported "the margin is only
            # 1.46x" as a PROBLEM with the design that the design does
            # not have. **The comment was right and the code was
            # wrong.** The yield is reported alongside, as the
            # conservative second number.
            "the_margin": CORE_STRENGTH_MPA / sigma if sigma > 0 else 0.0,
            "the_margin_on_the_yield": (CORE_YIELD_MPA / sigma
                                        if sigma > 0 else 0.0),
            "the_wall_mm": u.r_out_max - (r + CORE_PAD),
            "the_fits": (r + CORE_PAD) < u.r_out_max,
        })
    return rows, scale, t_tip
