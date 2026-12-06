"""THE SHORT-ARM REQUIREMENT, QUANTIFIED. -- THE USER's CONSTRAINT.

*** (2026-12-01) *** "2600MM过于长，不方便组装及运输，优先考虑500-1000mm
*** 的臂" -- the arm is too long to assemble and to transport, and the
*** 500-1000 mm band is preferred. ***

*** *** BUT THE MEASUREMENT SAYS THE 500-1000 mm BAND IS NOT
*** FEASIBLE: *** at 1000 mm the core's margin is 0.46-0.86x (it must
*** be 1.5x), the rope's d/D is 2.0-3.8 (the fatigue limit is 6), and at
*** 500 mm there is NO SOLUTION AT ALL. *** And the reason is not a
*** tuning problem: *** THE 120 mm BASE DRUM SETS THE ARM's LENGTH's
*** FLOOR, and the base is the root assembly -- it does not shrink with
*** the arm.

*** *** SO THE QUESTION IS NOT "CAN THE ARM BE SHORTER" BUT "WHY IS THE
*** BASE 120 mm, AND CAN THE ARM's LENGTH BE DECOUPLED FROM IT?" ***

*** THIS MEASURES THE DECOUPLING's LEVERS:
***
*** 1. THE BASE's DIAMETER -- the 120 mm root drum. *** If the root
***    drum is the base's SIZE, and the arm's length is measured as the
***    arm's MATERIAL LENGTH, then a shorter arm means a SHORTER ROOT
***    DRUM, not a smaller one. *** The root drum's length is a free
***    parameter; its RADIUS is set by the moment it carries.
*** 2. THE ARM's LENGTH's MEANING -- is it the material's length, the
***    spine's arc length, or the reach? *** A 2600 mm arm with 1230 deg
***    of curl packs into a ~400 mm log spiral; the TRANSPORT problem
***    may be the deployed length, not the packed one.
*** 3. THE NUMBER OF UNITS -- the turn per joint. *** More units with
***    the same curl means less turn per joint, and the drum's length
***    and the sag both shrink.
***
*** AND IT MEASURES WHAT THE SHORT ARMS ACTUALLY LOOK LIKE: *** the
*** packed diameter, the deployed reach, and the transport envelope.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_rope as rope
import v30_seat as seat
from v30_spine import Spine


def the_row(n, tip, length, k=0.0):
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                        tip_dia_mm=tip, length_mm=length,
                        gap_drum_k=k, use_cache=False)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    th = math.radians(lay.dtheta_deg)
    walls = [lay.unit(j).r_out_max
             - (lay.bore_radius_at(lay.unit(j).mid)
                + vd.the_wall(lay.unit(j).r_out_max)) for j in range(nn)]
    wj = min(range(nn), key=lambda j: walls[j])
    s = math.sin(th / 2.0)
    dod = min(max(G[j] / (2.0 * s), G[j] / math.sin(th))
              for j in range(nn - 1)) / rope.CABLE_DIA
    core = vc.STRENGTH / max(sig)
    return lay, {"the_n": n, "the_tip": tip, "the_len": length,
                 "the_turn": lay.dtheta_deg,
                 "the_core": core, "the_core_mpa": max(sig),
                 "the_wall": walls[wj], "the_wall_unit": wj,
                 "the_dod": dod,
                 "the_root_len": lay.unit(nn - 1).length,
                 "the_root_bore": lay.bore_radius_at(lay.unit(nn - 1).mid),
                 "the_root_r": lay.unit(nn - 1).r_out_max,
                 "the_min_len": min(L), "the_max_len": max(L)}


def the_run():
    print("THE SHORT-ARM REQUIREMENT: WHY 500-1000 mm IS NOT FREE")
    print("=" * 104)
    print()
    print("PART ONE: THE 120 mm BASE IS THE ROOT's RADIUS, AND IT IS "
          "SET BY THE MOMENT")
    print()
    print("  the root drum's radius comes from the CORE's law: the core "
          "carries")
    print("  the whole arm's moment into the pod, so r_core ~ (M*L)^0.25")
    print("  and the drum around it must be bigger.  A SHORTER ARM HAS A "
          "SMALLER")
    print("  MOMENT, so the root's radius SHOULD shrink -- but the base "
          "is the")
    print("  root ASSEMBLY, and its 120 mm is the mounting interface, not "
          "the law.")
    print()
    print("  %4s %6s %10s %10s %10s %10s %10s %10s" %
          ("n", "the tip", "the turn", "the core", "the wall", "the d/D",
           "the root r", "the root L"))
    print()
    for L in (500, 700, 1000, 1200, 1600, 2000, 2600):
        print("  --- the length %d mm ---" % L)
        for n in (18, 24, 30, 38, 52):
            for tip in (8.8,):
                try:
                    lay, r = the_row(n, tip, L)
                except Exception as e:
                    print("    %4d %6.1f   NO SOLUTION" % (n, tip))
                    continue
                ok = (r["the_core"] >= 1.5 and r["the_wall"] >= 0.0
                      and r["the_dod"] >= 6.0)
                print("    %4d %6.1f %10.4f %10.4f %10.4f %10.3f %10.4f "
                      "%10.4f%s"
                      % (n, tip, r["the_turn"], r["the_core"], r["the_wall"],
                         r["the_dod"], r["the_root_r"], r["the_root_len"],
                         "  *** ALL THREE CLEAR" if ok else ""))
        print()

    print("PART TWO: THE PACKED ENVELOPE -- THE TRANSPORT QUESTION IS "
          "MAYBE NOT THE LENGTH")
    print()
    print("  %6s %4s %12s %12s %12s %12s" %
          ("the len", "n", "the arc len", "the reach", "the tip's",
           "the packed"))
    print("  %6s %4s %12s %12s %12s %12s" %
          ("", "", "", "(curled)", "position", "diameter"))
    print()
    for L in (1000, 1600, 2600):
        for n in (30, 38, 52):
            try:
                lay, r = the_row(n, 8.8, L)
                spine = Spine(lay)
                # the reach in the CURLED pose and the maximum reach
                # over the curl
                reach_c = math.hypot(spine.tip[0], spine.tip[1])
                # the arc's length
                arc = sum(s["a1"] + s["a2"] for s in spine.spans) * 1.0
                # the packed diameter: the tip's distance from the base
                pack = math.hypot(spine.tip[0], spine.tip[1])
                print("  %6d %4d %12.4f %12.4f %12s %12.4f"
                      % (L, n, r["the_len"], reach_c,
                         "(%.1f, %.1f)" % (spine.tip[0], spine.tip[1]),
                         pack))
            except Exception as e:
                print("  %6d %4d   NO SOLUTION: %s" % (L, n, str(e)[:40]))
    print()

    print("PART THREE: THE ROOT DRUM's LENGTH IS A FREE PARAMETER")
    print()
    print("  *** THE ARM's LENGTH IS THE MATERIAL's LENGTH, AND THE "
          "LAYOUT SPREADS IT")
    print("  OVER THE UNITS BY THE TAPER LAW. *** So a shorter arm means "
          "SHORTER")
    print("  DRUMS -- and the root drum's length is NOT set by the law, "
          "it is")
    print("  whatever is left over. *** The 120 mm is the root's RADIUS "
          "(the")
    print("  mounting interface), and the radius is set by the CORE's "
          "law. ***")
    print()
    print("  %6s %4s %12s %12s %12s %12s" %
          ("the len", "n", "the root L", "the root r", "the min L",
           "the max L"))
    print()
    for L in (1000, 1600, 2600):
        for n in (30, 38, 52):
            try:
                lay, r = the_row(n, 8.8, L)
                print("  %6d %4d %12.4f %12.4f %12.4f %12.4f"
                      % (L, n, r["the_root_len"], r["the_root_r"],
                         r["the_min_len"], r["the_max_len"]))
            except Exception:
                print("  %6d %4d   NO SOLUTION" % (L, n))
    print()


if __name__ == "__main__":
    the_run()
