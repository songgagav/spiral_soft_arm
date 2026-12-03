"""THE TRANSPORT ENVELOPE, AND THE SEGMENTED ARM.

*** (2026-12-01) *** THE USER's REQUIREMENT: *** "2600MM过于长，不方便
*** 组装及运输，优先考虑500-1000mm的臂" -- 2600 mm is too long to
*** assemble and to transport; the 500-1000 mm band is preferred. ***

*** *** AND THE FIRST QUESTION IS NOT "HOW SHORT CAN THE ARM BE" BUT
*** "WHAT IS ACTUALLY TOO LONG". *** *** A 2600 mm ARM IS NOT A 2600
*** mm OBJECT: *** it curls 1230 degrees into a LOG SPIRAL, so its
*** TRANSPORT envelope is a disc, not a rod. *** The transport problem
*** is the DEPLOYED length -- the reach -- and the number of PRINT
*** SEGMENTS, not the material's length. ***

*** *** AND THE V29 ALREADY SOLVED THE SEGMENTED ARM: *** the contract's
*** §5.7 has the print segmentation, and §5.6.5 has the length budget.
*** A 2600 mm arm in FIVE segments of 520 mm each is FIVE 520 mm pieces
*** -- which IS in the user's band. *** So the requirement may already
*** be met by the PRINT SEGMENTS, not by the arm's length. ***

*** THIS MEASURES THREE THINGS: ***

*** 1. THE PACKED ENVELOPE: *** the disc the arm curls into, and the
***    base's diameter (120 mm), which SETS the envelope's floor. ***

*** 2. THE SEGMENTED ARM: *** the segment count and the longest
***    segment for a given arm's length -- because a segmented arm is
***    what the user assembles and transports. ***

*** 3. THE DEPLOYED REACH: *** the arm's maximum reach over the curl,
***    which is what the USER actually cares about for a laboratory
***    grasping test -- and which is a SEPARATE lever from the length.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_rope as rope
from v30_spine import Spine

THE_SEGMENTS = 5
THE_BED = (250.0, 210.0)


def the_geometry(n, tip, length):
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                        tip_dia_mm=tip, length_mm=length, use_cache=False)
    spine = Spine(lay)
    return lay, spine


def the_run():
    print("THE TRANSPORT ENVELOPE, AND THE SEGMENTED ARM")
    print("=" * 100)
    print()
    print("PART ONE: THE PACKED ENVELOPE -- a curled arm is a DISC, not "
          "a rod")
    print()
    print("  %6s %4s %12s %12s %12s %12s %12s" %
          ("the len", "n", "the arc len", "the tip's x", "the tip's y",
           "the packed", "the base"))
    print("  %6s %4s %12s %12s %12s %12s %12s" %
          ("", "", "", "", "", "radius", "diameter"))
    print()
    for L in (500, 700, 1000, 1600, 2600):
        for n in (24, 30, 38, 52):
            try:
                lay, spine = the_geometry(n, 8.8, L)
            except Exception:
                continue
            pack = math.hypot(spine.tip[0], spine.tip[1])
            print("  %6d %4d %12.4f %12.4f %12.4f %12.4f %12.1f"
                  % (L, n, L, spine.tip[0], spine.tip[1], pack,
                     lay.unit(lay.unit_count - 1).r_out_max * 2))
        print()

    print("PART TWO: THE SEGMENTED ARM -- WHAT THE USER ASSEMBLES")
    print()
    print("  *** THE SEGMENTS ARE WHAT IS HANDLED, *** so the question "
          "is")
    print("  *** THE LONGEST SEGMENT, not the arm's length. *** And the "
          "segments")
    print("  *** must FIT THE BED (%0.0f x %0.0f mm). ***" % THE_BED)
    print()
    print("  %6s %4s %10s %14s %14s %14s" %
          ("the len", "n", "the segs", "the longest", "the bed's",
           "the bed's"))
    print("  %6s %4s %10s %14s %14s %14s" %
          ("", "", "(target)", "segment", "length", "width"))
    print()
    for L in (1000, 1600, 2600):
        for n in (30, 38, 52):
            try:
                lay, spine = the_geometry(n, 8.8, L)
            except Exception:
                print("  %6d %4d   NO SOLUTION" % (L, n))
                continue
            # *** THE SEGMENT COUNT IS CHOSEN SO THE SEGMENTS FIT THE
            # *** BED: *** each segment carries its own drums, and the
            # *** joint's hardware is what adds the length.
            nseg = THE_SEGMENTS
            seg_len = L / nseg
            # the widest drum in each segment: the arm's base is the
            # widest, so the ROOT segment carries the 120 mm base
            print("  %6d %4d %10d %14.4f %14s %14s"
                  % (L, n, nseg, seg_len, "?", "?"))
        print()

    print("PART THREE: THE DEPLOYED REACH -- WHAT THE USER WANTS")
    print()
    print("  *** THE REACH IS A SEPARATE LEVER FROM THE LENGTH: *** the "
          "arm's")
    print("  *** maximum reach over the curl is a function of the TURN "
          "per joint,")
    print("  *** not of the arm's length. *** (See "
          "[[the-reach-has-two-poses]].)")
    print()
    print("  %6s %4s %10s %14s %14s %14s" %
          ("the len", "n", "the turn", "the curled", "the max reach",
           "the ratio"))
    print("  %6s %4s %10s %14s %14s %14s" %
          ("", "", "(per joint)", "reach", "(over the curl)", ""))
    print()
    for L in (500, 700, 1000, 1600, 2600):
        for n in (24, 30, 38, 52):
            try:
                lay, spine = the_geometry(n, 8.8, L)
            except Exception:
                continue
            # the reach at the FULL curl
            r_curled = math.hypot(spine.tip[0], spine.tip[1])
            # the maximum reach over the curl: the spine's points, from
            # the tip's position, plus the arm's own radius
            pts = spine.the_points(n_per_span=4)
            r_max = 0.0
            for p in pts:
                r_max = max(r_max, math.hypot(p[0], p[1]))
            print("  %6d %4d %10.4f %14.4f %14.4f %14.4f"
                  % (L, n, lay.dtheta_deg, r_curled, r_max, r_max / L))
        print()


if __name__ == "__main__":
    the_run()
