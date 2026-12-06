"""WHERE DOES THE SHORT ARM FAIL, AND WHAT IS THE LEVER?

*** (2026-12-01) *** THE USER's REQUIREMENT: *** "之前的设计目标为兼容
*** 500mm至1600mm的长度" -- cover the 500-1600 mm band, with 1600 mm set
*** by the motor's pull. ***

*** *** AND THE MEASUREMENT SAYS THE CORE's STRESS GOES THE WRONG WAY
*** WHEN THE ARM SHORTENS. *** The core's law says `sigma ~ M^0.25 *
*** E^0.75 * R^-0.75`, and for a FIXED arm's length the arc's radius
*** `R = (L_drum - L_bond)/sin(a1)` is INDEPENDENT of the unit count
*** (because both the drum's length and the turn scale together) -- so
*** `sigma ~ L^1.25`, and a 1000 mm arm should be **3.3x WEAKER in
*** stress** than the 2600 mm one (13.32 MPa -> 4.0 MPa). ***

*** *** BUT THE MEASUREMENT SAYS THE OPPOSITE: *** at 1000 mm the core's
*** margin is 0.53x, i.e. **38.8 MPa** -- WORSE than the 2600 mm arm's
*** 13.32 MPa. *** So the law's scaling does NOT hold, and something
*** else dominates at the short arm's TIP. *** THIS MEASURES WHERE the
*** stress sits, and by how much the tip's drum is too short. ***

*** *** AND THE TIP IS THE CLUE: *** the tip's drum is the SHORTEST (the
*** shape tapers), so its arc's radius is the smallest, so the core
*** there must be thin -- and the tip's moment, though small, is not
*** small enough. *** *** SO THE TIP's DRUM's LENGTH IS A LEVER, *** and
*** it is a design parameter of the layout's shape that has never been
*** exposed.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_rope as rope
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
    return lay, {"the_n": n, "the_tip": tip, "the_len": length,
                 "the_turn": lay.dtheta_deg,
                 "the_core": vc.STRENGTH / max(sig),
                 "the_core_mpa": max(sig), "the_worst_j":
                     max(range(nn), key=lambda j: sig[j]),
                 "the_wall": walls[wj], "the_dod": dod,
                 "the_sig": sig, "the_M": M, "the_R": R,
                 "the_L": L, "the_G": G,
                 "the_root_r": lay.unit(nn - 1).r_out_max}


def the_run():
    print("WHERE THE SHORT ARM FAILS, AND THE LEVER")
    print("=" * 100)
    print()
    print("PART ONE: THE STRESS's DISTRIBUTION ALONG THE ARM")
    print()
    for length, n in ((2600, 52), (1600, 52), (1000, 52)):
        lay, r = the_row(n, 8.8, length)
        sig = r["the_sig"]
        print("  THE ARM %d mm, n=%d, the tip Ø8.8" % (length, n))
        print("     %3s %10s %12s %10s %10s %12s %12s" %
              ("j", "L_drum", "the gap", "M", "R", "r_core", "sigma"))
        for j in (0, 1, 2, 3, 5, 10, 25, 50, 51):
            if j >= len(sig):
                continue
            print("     %3d %10.3f %12.3f %10.4f %10.3f %12.4f %12.4f"
                  % (j, r["the_L"][j], r["the_G"][j], r["the_M"][j],
                     r["the_R"][j], lay.core_radius_at(lay.unit(j).mid),
                     sig[j]))
        print("     *** THE WORST: %.4f MPa at the unit %d "
              "(the margin %.4fx) ***"
              % (max(sig), r["the_worst_j"], r["the_core"]))
        print()

    print("PART TWO: THE TIP's DRUM's LENGTH -- THE LEVER")
    print()
    print("  %6s %4s %4s %10s %10s %10s %10s %12s" %
          ("the len", "n", "the tip", "the tip L", "the tip R",
           "the tip r", "the tip M", "the tip sigma"))
    print()
    for length in (1000, 1600, 2600):
        for n in (38, 52):
            for tip in (5.0, 8.8):
                lay, r = the_row(n, tip, length)
                u = lay.unit(0)
                R0, a10, sag0 = vd.the_unit_geometry(
                    r["the_L"][0], r["the_G"][0], 0.0,
                    theta=math.radians(lay.dtheta_deg))
                print("  %6d %4d %4.1f %10.4f %10.3f %10.4f %10.4f %12.4f"
                      % (length, n, tip, r["the_L"][0], R0,
                         lay.core_radius_at(u.mid), r["the_M"][0],
                         r["the_sig"][0]))
        print()

    print("PART THREE: WHAT IF THE TIP's DRUM WERE LONGER?")
    print()
    print("  *** THE TIP's ARC's RADIUS `R = L_drum/sin(a1)` IS PROPORTIONAL")
    print("  *** TO THE TIP's DRUM's LENGTH, *** and `r_core` goes as")
    print("  *** `R^0.25` and `sigma` as `R^-0.75`. *** So DOUBLING the")
    print("  *** tip's drum's length cuts the tip's stress by 2^0.75 = "
          "1.68x. ***")
    print()
    print("  %6s %4s %4s %12s %12s %12s %10s" %
          ("the len", "n", "the tip", "the tip L", "the tip sigma",
           "the core", "the margin"))
    print()
    for length in (1000, 1600):
        for n in (38, 52):
            lay, r = the_row(n, 8.8, length)
            # the tip's drum's length, and what it would be if it were
            # 2x and 3x longer -- the CORE's law is what changes
            for mult in (1.0, 2.0, 3.0):
                L0 = r["the_L"][0] * mult
                th = math.radians(lay.dtheta_deg)
                R0, a10, sag0 = vd.the_unit_geometry(L0, r["the_G"][0],
                                                      0.0, theta=th)
                # the core's radius at the tip, from the law
                l_free = R0 * th
                rc = (4.0 * r["the_M"][0] * l_free
                      / (math.pi * vc.E * th)) ** 0.25
                s0 = 4.0 * r["the_M"][0] / (math.pi * rc ** 3)
                print("  %6d %4d %4.1f %12.4f %12.4f %12.4f %10.4f"
                      % (length, n, 8.8, L0, s0, vc.STRENGTH / s0,
                         vc.STRENGTH / s0))
        print()


if __name__ == "__main__":
    the_run()
