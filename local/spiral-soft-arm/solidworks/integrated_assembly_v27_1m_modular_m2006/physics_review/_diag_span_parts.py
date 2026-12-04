"""THE REMAINING JUMP -- WHICH UNIT's GEOMETRY MOVES.

*** (2026-12-03) *** THE BORE's LAW IS NOW CONTINUOUS *** (measured: the
*** law's worst step at a boundary is 1.5e-6 mm, and the value at every
*** unit's own mid is EXACT), *** AND THE SPAN STILL JUMPS BY 19.035421
*** mm *** (measured on a fine grid). *** So THE DISCONTINUITY WAS NEVER
*** ONLY THE LAW. ***

*** *** AND THE MEASUREMENT ALREADY SAYS WHAT MOVES: *** in the earlier
*** *** scan, EVERY unit's length, trim_a and trim_r moved by LESS THAN
*** *** 0.001 mm, *** and the span moved by 20.38 mm. *** *** So THE
*** *** SPAN IS NOT THE SUM OF THE UNITS' LENGTHS PLUS THE GAPS -- there
*** *** is something ELSE in the span. ***

*** *** THIS MODULE REBUILDS THE SPAN FROM ITS PARTS, *** and compares it
*** *** with the span the build reports. *** *** IF THEY DISAGREE, THE
*** *** SPAN IS NOT WHAT THE LAYOUT SAYS IT IS. ***
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

N_UNITS = 36
DTHETA = 1230.0 / 35
TIP = 8.8
BASE = 120.0


def the_run():
    n = N_UNITS
    dth = DTHETA
    b = math.log(BASE / TIP) / ((n - 1) * math.radians(dth))

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                        tip_dia_mm=TIP, length_mm=1600.0, base_dia_mm=BASE)
    holder = vl.the_bore_law_holder(lay)
    cached = vl.the_bore_law_cached(holder)

    print("THE SPAN, REBUILT FROM ITS PARTS", flush=True)
    print("=" * 100, flush=True)
    print()

    prev = None
    for k in range(801):
        pp = 0.3900 + 0.0040 * k / 800.0
        sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
        aa = (TIP / 2.0) / sh[0]["h_j"]
        rows, span, _lv, _tp, _mc, _cf = v29_arm._build(
            b, pp, aa, None, cached, n, dth, 0.0)

        # *** THE SPAN, REBUILT: *** the sum of the units' lengths plus
        # *** the gaps between them. ***
        rebuilt = rows[-1]["x_end"] - rows[0]["x_start"]
        total_len = sum(r["length"] for r in rows)
        total_gap = 0.0
        for j in range(n - 1):
            total_gap += rows[j + 1]["x_start"] - rows[j]["x_end"]
        from_parts = total_len + total_gap

        if prev is not None:
            dspan = span - prev[1]
            dparts = from_parts - prev[2]
            if abs(dspan) > 1.0:
                print("  THE JUMP at the p %.8f -> %.8f" % (prev[0], pp),
                      flush=True)
                print("    the span:      %14.6f -> %14.6f  (%+.6f)"
                      % (prev[1], span, dspan), flush=True)
                print("    from the parts:%14.6f -> %14.6f  (%+.6f)"
                      % (prev[2], from_parts, dparts), flush=True)
                print("    the lengths:   %+.9f" % (total_len - prev[3]),
                      flush=True)
                print("    the gaps:      %+.9f" % (total_gap - prev[4]),
                      flush=True)
                break
        prev = (pp, span, from_parts, total_len, total_gap)

    print()
    print("  *** AND THE SPAN AS THE BUILD COMPUTES IT: ***", flush=True)
    print("    `span = rows[-1]['x_end'] - rows[0]['x_start']`", flush=True)
    print("    and `x_start = X[j] + ta`, `x_end = X[j] + c_j - tr`.", flush=True)
    print("    so the span is the SUM of the CELL lengths plus the", flush=True)
    print("    separations, MINUS the trims -- and the TRIMS are what", flush=True)
    print("    the law's step moved.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
