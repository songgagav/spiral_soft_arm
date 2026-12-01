"""THE CURE, IN THE REAL COUPLED LAYOUT.

*** (2026-12-01) *** `gap_drum_k` is the cure for the bore that does
*** not fit inside the drum. *** This module measures it in the V30's
*** OWN coupled layout -- the layout with the accumulated law's core,
*** the bore's law and the layout's own fixed point -- because a cure
*** measured on the bare `v29_arm` layout is not the same geometry.

*** THE FIVE CONSTRAINTS ARE ALL REPORTED, *** because the cure trades
*** one against another and a cure that fixes one and breaks another is
*** not a cure.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_drum as vd
import v30_const as vc
import v30_rope as rope
import v30_seat as seat


def the_row(n, tip, length, k):
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                        tip_dia_mm=tip, length_mm=length,
                        gap_drum_k=k, use_cache=False)
    nn = lay.unit_count
    Lg = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, Lg, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    th = math.radians(lay.dtheta_deg)

    walls = [lay.unit(j).r_out_max
             - (lay.bore_radius_at(lay.unit(j).mid)
                + vd.the_wall(lay.unit(j).r_out_max)) for j in range(nn)]
    wj = min(range(nn), key=lambda j: walls[j])

    s = math.sin(th / 2.0)
    dod = min(max(G[j] / (2.0 * s), G[j] / math.sin(th))
              for j in range(nn - 1)) / rope.CABLE_DIA

    return {
        "the_n": n, "the_tip": tip, "the_len": length, "the_k": k,
        "the_wall": walls[wj], "the_wall_unit": wj,
        "the_core": vc.STRENGTH / max(sig),
        "the_dod": dod,
        "the_tip_len": lay.unit(0).length,
        "the_root_len": lay.unit(nn - 1).length,
        "the_span": lay.length_mm,
    }


if __name__ == "__main__":
    ks = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
    cases = [(38, 8.8, 1800), (38, 8.8, 2400), (30, 8.8, 1800),
             (42, 8.8, 1800), (42, 8.8, 1200)]
    print("THE CURE, IN THE COUPLED LAYOUT")
    print("=" * 92)
    print()
    print("%6s %4s %6s %10s %10s %10s %10s %10s" %
          ("k", "n", "the len", "the wall", "the core", "the d/D",
           "the tip L", "the root L"))
    for k in ks:
        for (n, tip, L) in cases:
            try:
                r = the_row(n, tip, L, k)
                print("%6.2f %4d %6.0f %10.4f %10.4f %10.3f %10.4f %10.4f"
                      % (r["the_k"], r["the_n"], r["the_len"], r["the_wall"],
                         r["the_core"], r["the_dod"], r["the_tip_len"],
                         r["the_root_len"]), flush=True)
            except Exception as e:
                print("%6.2f %4d %6.0f   %s" % (k, n, L, str(e)[:44]),
                      flush=True)
        print(flush=True)
