"""THE V30's SEAT -- THE SEAM's LOAD PATH, RESOLVED.

*** THIS MODULE IS THE AUTHORITY ON THE SEAM, AND IT REPLACES THE V29's
*** BALL-SEAT TABLE, WHICH WAS WRONG IN TWO WAYS. ***

*** WHY THE V29's TABLE WAS WRONG. ***
*** 1. THE MOMENT. *** It used the V29's LOCAL moment at the seam. *** In
***    the V30 the core is a SEPARATE, CONTINUOUS printed part (the
***    elastic axis), so the core spans every seam and the seam carries
***    the ACCUMULATED moment -- everything tipward of it. *** That is
***    5.6x to 7.1x larger than the local one, so the V29's "2.20x to
***    3.00x PASS" was a PASS against the wrong load. *** See
***    [[a-check-must-measure-against-the-law-it-verifies]].
*** 2. THE ELEMENT. *** It checked the NECK's bending. *** But the
***    neck's radius is not a free parameter: it is set by the
***    stiffness match, so the neck's stress is a CLOSED FORM of the
***    seam's proportions:
***        sigma_neck = sigma_core * (L_unit / L_avail)^(3/4)
***    *** and it does not depend on the material, the moment, or the
***    unit count at all. *** So the neck's stress is a FACT about the
***    geometry, and the V29's table could never have shown it.

*** AND THE REAL LOAD PATH. *** The seat's job is to transmit the
*** moment in COMPRESSION through the socket's wall, and that wall is
*** an annulus with a huge margin (60x to 100x). *** So the wall is NOT
*** the problem; the NECK is, and the neck's stress is what the design
*** has to manage.

*** THE REACH IS THE LEVER, AND IT HAS TWO GEOMETRIC LIMITS: ***
***   1. the boundary drum's cylinder -- the socket is bored from that
***      material, so the depth cannot exceed it;
***   2. THE BALL's FIT -- a spherical pocket's depth IS its radius,
***      and the ball plus the clearance plus the wall must fit inside
***      the drum's radius. *** (2) IS THE BINDING ONE.
*** So the maximum reach is
***     L_avail_max = the gap + (r_out - clearance - wall)
"""
from __future__ import annotations

import math

#: the ball's radial clearance in the pocket
BALL_CLEAR_MM = 0.20
#: the wall left around the pocket at the socket's bottom
POCKET_WALL_MM = 1.50
#: the safety factor the neck must clear against TPU's strength
SAFETY = 1.5


def the_neck_stress(sigma_core, l_unit, l_avail):
    """The neck's stress, from the CLOSED FORM.

    *** AND THE CLOSED FORM IS DERIVED, NOT ASSUMED: ***
    the core's law gives `r_core^4 = 4*M*l_free/(pi*E*TH)`; the
    stiffness match gives `r_neck^4 = 4*k*L_avail/(pi*E)` with
    `k = E*I_core/L_unit`; so `r_neck/r_core = (L_avail/l_free)^(1/4)`
    and `sigma_neck/sigma_core = (r_core/r_neck)^3`.  *** The factor
    `(L_unit/L_avail)^(3/4)` FOLLOWS. *** (It is also verified against
    the direct computation to 0.01 MPa.)
    """
    return sigma_core * (l_unit / l_avail) ** 0.75


def the_max_reach(gap, r_out, l_unit=None, cyl=None):
    """The reach the geometry allows: the gap + the deepest pocket.

    The pocket's depth is the ball's radius, and the ball has to fit
    inside the drum with its clearance and its wall.  The socket is
    also bored from the boundary drum's cylindrical end, so the depth
    cannot exceed that either.
    """
    depth = r_out - BALL_CLEAR_MM - POCKET_WALL_MM
    if cyl is not None and l_unit is not None:
        # the socket cannot be deeper than the unit's own material
        depth = min(depth, max(cyl, 0.0) + max(0.0, l_unit - cyl) * 0.0)
    return gap + depth, depth


def the_self_check() -> int:
    """The closed form must match the direct computation."""
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    # *** THE CLOSED FORM vs THE DIRECT COMPUTATION. *** The direct
    # *** computation is done HERE, from the core's law, with no
    # *** reference to the closed form. *** *** AND THE REFERENCE
    # *** VALUES ARE NOT HARD-CODED: *** an earlier version of this
    # *** check carried three hard-coded numbers, and two of them came
    # *** from a DIFFERENT law (the V29's local moment) -- so the
    # *** check failed on values that were right for the wrong reason.
    # *** *** A CHECK THAT CARRIES ITS OWN EXPECTATION IS A CHECK
    # *** AGAINST ITSELF. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    E = 190.0
    TH = math.radians(37.2727272727)
    cases = [
        # (l_unit, l_avail, M, l_free)
        (23.0748, 8.1635, 1037.819, 28.3678),
        (17.6097, 6.5895, 1155.683, 17.5816),
        (23.0748, 16.5307, 940.105, 28.3678),
    ]
    for l_unit, l_avail, m, l_free in cases:
        # ---- the DIRECT route: the core's law, the stiffness match,
        # ---- and the neck's section modulus.  No closed form.
        r_core = (4.0 * m * l_free / (math.pi * E * TH)) ** 0.25
        sigma_core_check = 4.0 * m / (math.pi * r_core ** 3)
        i_core = math.pi * r_core ** 4 / 4.0
        k_target = E * i_core / l_unit
        i_neck = k_target * l_avail / E
        r_neck = (4.0 * i_neck / math.pi) ** 0.25
        z_neck = math.pi * r_neck ** 3 / 4.0
        direct = m / z_neck
        got = the_neck_stress(sigma_core_check, l_unit, l_avail)
        add("the neck's CLOSED FORM must match the DIRECT computation "
            "(the unit's length %.4f, the reach %.4f)"
            % (l_unit, l_avail),
            "%.3f MPa" % direct, "%.3f MPa" % got,
            abs(got - direct) < 0.02)
        # *** AND THE CORE's OWN STRESS MUST MATCH TOO, so the case
        # *** cannot pass by having a wrong sigma_core.
        add("the core's stress for that case must be UNDER TPU's "
            "strength -- so the case is a real one (the unit's length "
            "%.4f)" % l_unit,
            "< 35 MPa", "%.3f MPa" % sigma_core_check,
            sigma_core_check < 35.0)

    # *** AND THE NEGATIVE CONTROL: THE CLOSED FORM MUST BE ABLE TO
    # *** FAIL. *** A formula that cannot fail is not a check.
    got = the_neck_stress(18.183, 23.0748, 8.1635)
    bad = the_neck_stress(18.183, 23.0748, 16.3270)
    add("the NEGATIVE CONTROL: doubling the reach must lower the stress "
        "by 2^(3/4) = %.4f" % (2.0 ** 0.75),
        "%.3f MPa" % (got / 2.0 ** 0.75), "%.3f MPa" % bad,
        abs(bad - got / 2.0 ** 0.75) < 0.02)

    # *** AND THE MAX REACH MUST RESPECT THE BALL's FIT. ***
    reach, depth = the_max_reach(1.5, 15.0)
    add("the max reach must be the gap plus the drum's radius less the "
        "clearance and the wall",
        "%.4f mm" % (1.5 + 15.0 - BALL_CLEAR_MM - POCKET_WALL_MM),
        "%.4f mm" % reach,
        abs(reach - (1.5 + 15.0 - BALL_CLEAR_MM - POCKET_WALL_MM)) < 1e-12)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("THE V30's SEAT: THE SEAM's LOAD PATH AND THE NECK's CLOSED FORM")
    print("=" * 78)
    print()
    print("     the neck's stress = sigma_core * (L_unit/L_avail)^(3/4)")
    print("     the max reach    = the gap + (r_out - %.2f - %.2f)"
          % (BALL_CLEAR_MM, POCKET_WALL_MM))
    print()
    raise SystemExit(the_self_check())
