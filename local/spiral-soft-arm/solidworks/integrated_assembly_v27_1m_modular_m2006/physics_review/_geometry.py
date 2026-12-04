"""THE CANDIDATES, ON THE GEOMETRY THAT COULD DISQUALIFY ONE.

*** (2026-12-01) *** Three more constraints, none of them stress:

*** 1. THE GAP's ARC. *** The joint's turn is `a1 + a2`, where `a1` is
***    the drum's own arc and `a2` is the gap's arc.  So the gap's arc
***    must stay POSITIVE, and `a1` must stay below the turn --
***    otherwise the drums touch before the joint has turned.

*** 2. THE DRUM's END FACE. *** The drum's end face is
***    `r_face = r_bore + END_WALL` (0.30 mm), and the drum's outer
***    radius at that station must be AT LEAST that -- otherwise the
***    bore breaks out of the end face and the drum is not a drum.
***    *** (The first version of this probe measured the wall against
***    *** the drum's PROFILE, which tapers, and reported a hugely
***    *** negative wall. *** The real law is the FACE law: the face is
***    *** a flat annulus at `r_face`, and it must fit inside the
***    *** drum's own outer radius at that station. ***)

*** 3. THE CABLE's BEND RADIUS AT THE JOINT. *** The cable crosses the
***    gap, and its bend radius there is the CABLE HOLE's radius.  The
***    user gave the rope's data: UHMWPE's bending life is
***    `> 240 x 10^3` cycles.  *** The minimum bend radius for a
***    synthetic rope is about `d/D = 6`, so at `D = 0.5 mm` the bend
***    radius must be >= 3.0 mm. *** The hole's radius is `0.64..0.82`
***    of the arm's radius, so this is a real constraint at the tip --
***    and it is INDEPENDENT of the unit count, because the hole's
***    radius is set by the ARM's radius profile, not by the turn.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
import v29_arm
from v30_drum import the_unit_geometry, the_wall
import v30_drum as vd
from v29_arm import the_channel_axis, the_channel_radius

CANDIDATES = [18, 20, 22, 24, 26, 28, 30, 32, 34]
CABLE_D = 0.5          # the rope's diameter, mm
BEND_MIN_D_OVER_D = 6.0
END_WALL = v29_arm.END_WALL

print("=" * 116)
print("THE GEOMETRY THAT COULD DISQUALIFY A CANDIDATE")
print("=" * 116)
print()
print("  %-4s %-10s %-12s %-12s %-14s %-14s"
      % ("n", "the turn", "a1/turn max", "a2 min deg",
         "the end face", "the face fits"))
for n in CANDIDATES:
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta)
    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    a1_max = 0.0
    a2_min = 1e9
    face_ok = True
    worst_face = 1e9
    for j in range(n):
        R, a1, sag = the_unit_geometry(lengths[j], gaps[j], bonds[j], theta)
        a1_max = max(a1_max, a1)
        a2_min = min(a2_min, theta - a1)
        u = lay.unit(j)
        # *** THE CAD's OWN BORE LAW, NOT MY OWN. *** (2026-12-01)
        # *** The first version of this probe used `r_core + sag +
        # *** CLEAR`, and reported a hugely negative wall -- 63 mm --
        # *** which is not a wall, it is a sign that the probe and
        # *** the CAD disagree about what the bore is. *** The CAD
        # *** uses `the_bore_radius(r_core, sag, a1)`, and the ROOT
        # *** drum's sag is 0. *** A check that does not call the
        # *** producer's own law is not checking the producer. *** See
        # *** [[a-check-must-measure-against-the-law-it-verifies]].
        if j >= n - 1:
            R_j, a1_j, sag_j = 0.0, 0.0, 0.0
        else:
            R_j, a1_j, sag_j = the_unit_geometry(lengths[j], gaps[j],
                                                 bonds[j])
        r_bore = vd.the_bore_radius(radii[j], sag_j, a1_j)
        r_face = r_bore + the_wall(u.r_out_max)
        # *** AND THE FACE MUST FIT INSIDE THE DRUM's OWN OUTER
        # *** RADIUS, AT BOTH ENDS. ***
        for xl in (0.0, u.length):
            prof = u.outer_radius(xl)
            slack = prof - r_face
            worst_face = min(worst_face, slack)
            if slack < 0.0:
                face_ok = False

    print("  %-4d %-10.4f %-12.4f %-12.4f %-14.4f %-14s"
          % (n, lay.dtheta_deg, a1_max / theta,
             math.degrees(a2_min), worst_face,
             "OK" if face_ok else "BREAKS OUT"))

print()
print("  THE CABLE HOLE's radius -- THE BEND's RADIUS AT THE JOINT.")
print("  It is set by the ARM's radius profile, so it does NOT depend")
print("  on the unit count; it is the same at every candidate.")
print()
for n in CANDIDATES:
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1))
    tip = lay.unit(0)
    r_tip = (the_channel_axis(lay, tip.mid)
             - the_channel_radius(lay, tip.mid))
    print("     n = %2d: the tip's hole r %.4f mm, the bend's d/D = %.2f"
          "  (the rope wants >= %.1f)"
          % (n, r_tip, r_tip / CABLE_D, BEND_MIN_D_OVER_D))
print()
print("  *** SO THE BEND AT THE TIP IS A SEPARATE PROBLEM, NOT A ***")
print("  *** UNIT-COUNT PROBLEM. *** It is the same at every candidate,")
print("  *** and it is fixed by the TIP's GEOMETRY -- the hole's radius")
print("  *** at the tip must be >= %.2f mm for a %.1f mm rope. ***"
      % (BEND_MIN_D_OVER_D * CABLE_D, CABLE_D))
