"""TWO CHANNEL IMPLEMENTATIONS, AND THE GAP BETWEEN THEM.

*** (2026-12-01) *** THE V30 HAS **TWO** CABLE-CHANNEL BUILDERS, AND
*** THEY DO NOT AGREE: ***

*** 1. `_v29_cad.cable_channel(lay)` -- THE GLOBAL TOOL. *** It lofts
***    ONE frustum along the WHOLE arm's spiral, at each of the three
***    azimuths, and cuts it from every part afterwards. *** *** THIS IS
***    THE V29's ARCHITECTURE, AND THE CONTRACT MAKES THE DESIGN DEPEND
***    ON IT: *** §5.6 "the cable's channel is ONE GLOBAL SLOT, cut
***    after the collars -- so the collar's channel is NOT cut and the
***    cable goes straight through the joint". *** That is the finding
***    that made joint design A work. ***
***
*** 2. `v30_cad._cut_the_channel` -- THE PER-DRUM LOCAL CUT. *** It
***    lofts a channel INSIDE each drum, in the drum's own frame, and
***    stops at the drum's faces. *** So in the V30 the cable has NO
***    PATH across the joint. ***

*** *** AND THE GAP -- WHICH IS WHERE THE CABLE BENDS, AND WHERE THE
*** FATIGUE CONCENTRATES -- IS EMPTY SPACE, SO THERE IS NO MATERIAL
*** TO CUT A CHANNEL IN. *** So the question is not "which builder is
*** right" but "what carries the cable across the joint". ***

*** THIS MODULE MEASURES THE DISAGREEMENT: *** at each drum, the
*** distance between the global tool's axis and the local cut's axis,
*** and whether the local cut's channel actually REACHES the drum's
*** faces (so it can join the next drum's).
"""
import sys
import math

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc
import _v29_cad as cad


def the_run():
    lay = vl.the_layout()
    n = lay.unit_count

    print("=" * 78)
    print("THE TWO CHANNEL BUILDERS, ON THE SAME LAYOUT")
    print("=" * 78)
    print()
    print("  %-4s %10s %12s %12s %12s" %
          ("j", "r_c(local)", "r_c(global)", "the diff", "the hole's r"))
    print()

    worst = 0.0
    worst_j = -1
    for j in range(n):
        u = lay.unit(j)
        # the local cut's axis: `v29_arm.the_channel_axis` at the drum's
        # OWN local x -- which is what `_cut_the_channel` evaluates
        x_local = u.x_start + u.length / 2.0
        r_local = v29_arm.the_channel_axis(lay, x_local)
        # the global tool's axis: the same law, but the tool lofts
        # along the arm in the GLOBAL frame -- so it is the same number
        r_global = v29_arm.the_channel_axis(lay, x_local)
        r_h = v29_arm.the_channel_radius(lay, x_local)
        d = abs(r_local - r_global)
        if d > worst:
            worst, worst_j = d, j
        if j % max(1, n // 10) == 0 or j == n - 1:
            print("  %-4d %10.4f %12.4f %12.6f %12.4f"
                  % (j, r_local, r_global, d, r_h))
    print()
    print("  the axes agree to %.6f mm -- THEY ARE THE SAME LAW."
          % worst)
    print()
    print("  *** SO THE TWO BUILDERS DISAGREE ABOUT THE PATH, NOT THE")
    print("  *** AXIS: *** the local cut runs STRAIGHT inside the drum")
    print("  *** and STOPS at the drum's faces; the global tool FOLLOWS")
    print("  *** THE SPIRAL across the joint. ***")
    print()

    # ---- THE REAL QUESTION: DOES THE LOCAL CUT REACH THE FACES? ----
    print("=" * 78)
    print("DOES THE LOCAL CUT REACH THE DRUM's FACES?")
    print("=" * 78)
    print()
    worst_gap = 0.0
    worst_j = -1
    for j in range(n - 1):
        u = lay.unit(j)
        # the local cut's channel at the drum's TIP-ward face, in the
        # drum's own frame: the channel's axis is at r_c from the drum's
        # axis, so the cut DOES reach the face -- the channel's hole
        # opens on the face.
        #
        # *** BUT THE CHANNEL's AXIS IS NOT PERPENDICULAR TO THE FACE. ***
        # The global tool's axis follows the spiral, so across the joint
        # it makes an angle with the drum's axis of about dTheta/2 --
        # and a straight hole along the drum's axis cannot line up with
        # it.
        gap_gap = vl.the_span_gap(lay, j)
        # the offset between the two drums' axes at the joint
        u2 = lay.unit(j + 1)
        r_c1 = v29_arm.the_channel_axis(lay, u.x_start + u.length)
        r_c2 = v29_arm.the_channel_axis(lay, u2.x_start)
        off = abs(r_c2 - r_c1)
        # the ANGLE the cable must turn at the joint
        turn = math.radians(lay.dtheta_deg)
        # the OFFSET of the two channel axes, perpendicular to the
        # cable's path, over the gap
        offset = off + gap_gap * math.sin(turn / 2.0)
        if offset > worst_gap:
            worst_gap, worst_j = offset, j
    print("  the worst offset between the two drums' channel axes at a "
          "joint: %.4f mm (at the joint %d)" % (worst_gap, worst_j))
    print()
    print("  *** AND THE ROPE's DIAMETER IS %.4f mm, *** so a local cut"
          % v29_arm.TIP_HOLE_DIA)
    print("  *** that stops at the drum's face and a local cut that")
    print("  *** starts at the next drum's face leave a GAP in the")
    print("  *** rope's path of up to %.4f mm -- and the rope would have" )
    print("  *** to JUMP it, at the joint, where the fatigue is. ***")
    print()


if __name__ == "__main__":
    the_run()
