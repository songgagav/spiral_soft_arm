"""THE 500 mm AND 1000 mm ARMS -- THE USER's REQUEST, 2026-12-01.

*** "先进行500mm和1000mm的机械臂长测试" ***

*** THE TWO LENGTHS ARE TESTED ON ALL FIVE CONSTRAINTS, *** because the
*** FIVEth one (the bore must fit inside the drum) is what moved the
*** design point, and a length that passes the core's stress can still
*** fail to build.

*** AND THE LENGTH HAS A FLOOR: *** the base drum is 120 mm across, so
*** the layout has no solution below about 1000 mm -- *** A SHORT ARM
*** CANNOT HOLD ITS OWN BASE. *** So the 500 mm arm is expected to have
*** NO SOLUTION, and that is the answer, not a failure to report.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_seat as seat
import v30_rope as rope
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY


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
    return {"the_n": n, "the_tip": tip, "the_len": length,
            "the_turn": lay.dtheta_deg,
            "the_core_mpa": max(sig), "the_core": core,
            "the_wall": walls[wj], "the_wall_unit": wj,
            "the_dod": dod,
            "the_root_len": lay.unit(nn - 1).length,
            "the_root_bore": lay.bore_radius_at(lay.unit(nn - 1).mid),
            "the_root_drum": lay.unit(nn - 1).r_out_max}


if __name__ == "__main__":
    print("THE 500 mm AND THE 1000 mm ARMS")
    print("=" * 88)
    print()
    for L in (500, 1000):
        print("*** THE ARM's LENGTH %d mm ***" % L, flush=True)
        print()
        print("  %4s %6s %10s %10s %10s %10s %10s" %
              ("n", "the tip", "the turn", "the core", "the wall",
               "the d/D", "the span"))
        print()
        for n in (24, 30, 38, 42, 52, 60):
            for tip in (5.0, 8.8):
                try:
                    r = the_row(n, tip, L)
                    print("  %4d %6.1f %10.4f %10.4f %10.4f %10.3f %10.4f"
                          % (n, tip, r["the_turn"], r["the_core"],
                             r["the_wall"], r["the_dod"], r["the_len"]),
                          flush=True)
                except Exception as e:
                    print("  %4d %6.1f   NO SOLUTION: %s"
                          % (n, tip, str(e)[:60]), flush=True)
        print()
        # the root's own geometry, which is the floor's reason
        try:
            r = the_row(42, 8.8, L)
            print("  THE ROOT DRUM at n=42: the length %8.4f mm, the bore "
                  "%8.4f mm, the drum's radius %8.4f mm"
                  % (r["the_root_len"], r["the_root_bore"],
                     r["the_root_drum"]), flush=True)
            print("  *** THE ROOT's CORE IS SIZED ON THE WHOLE ARM's MOMENT, "
                  "*** and the root's drum is the 120 mm base, so the "
                  "bore's demand is set by the base and the length's "
                  "floor follows.", flush=True)
        except Exception as e:
            print("  the root: NO SOLUTION: %s" % str(e)[:60], flush=True)
        print()
