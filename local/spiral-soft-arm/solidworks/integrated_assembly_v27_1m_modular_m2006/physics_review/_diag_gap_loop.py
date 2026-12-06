"""THE GAP's LAW, AND THE SECOND FIXED POINT IT MAKES.

*** (2026-12-03) *** AT p = 0.392215 -> 0.392220, *** THE UNIT 35's `X`
*** *** MOVED BACKWARDS BY 19.03 mm *** (1490.092519 -> 1471.058190),
*** *** AND THE UNIT 34's `trim_r` WENT FROM 3.346970 TO 17.639508. ***

*** *** SO THE TWO ARE COUPLED: *** the gap between the units 34 and 35
*** *** is `g = the_gap_law(dth, cell_len, bore_r(x_joint), k_drum)`, *** and
*** *** `x_joint = X[34] + c_j[34]`, *** and the separation is
*** *** `g - trim_r[34] - trim_a[35]`. ***

*** *** *** AND THE GAP's LAW IS NON-LINEAR IN THE BORE: *** the bore at
*** *** the joint is the RAMPED value in the gap, *** so the law sees a
*** *** value that DEPENDS ON WHERE IN THE RAMP THE JOINT FALLS. ***

*** *** *** AND THE JOINT's POSITION IS `X[34] + c_j[34]`, *** WHICH IS
*** *** THE END OF THE UNIT's CELL -- *** AND THAT IS EXACTLY WHERE THE
*** *** RAMP BEGINS. *** So the joint sits ON THE RAMP, *** and the
*** *** ramp's shape makes the joint's bore a sensitive function of
*** *** `p`. *** *** THE FIXED POINT IS: *** gap -> separation -> X ->
*** *** joint's position -> bore at the joint -> gap. ***

*** THIS MODULE MEASURES THE LOOP: THE JOINT's POSITION, THE BORE
*** THERE, THE GAP, AND THE SEPARATION, AT THE TWO p's.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

n = 36
dth = 1230.0 / 35
TIP = 8.8
BASE = 120.0

b = math.log(BASE / TIP) / ((n - 1) * math.radians(dth))

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth, tip_dia_mm=TIP,
                    length_mm=1600.0, base_dia_mm=BASE)
holder = vl.the_bore_law_holder(lay)
cached = vl.the_bore_law_cached(holder)

for pp in (0.39221500, 0.39222000):
    sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
    aa = (TIP / 2.0) / sh[0]["h_j"]
    rows, span, _lv, _tp, _mc, _cf = v29_arm._build(
        b, pp, aa, None, cached, n, dth, 0.0)
    print()
    print("THE p %.8f: the span %12.6f" % (pp, span), flush=True)
    for j in (33, 34, 35):
        r = rows[j]
        print("  the unit %2d: the X %12.6f the c_j %12.6f the trim_a "
              "%10.6f the trim_r %10.6f the r_bore %12.6f"
              % (j, r["X"], r["c_j"], r["trim_a"], r["trim_r"], r["r_bore"]),
              flush=True)
    # *** THE JOINT BETWEEN 34 AND 35. ***
    xj = rows[34]["X"] + rows[34]["c_j"]
    sep = rows[35]["X"] - (rows[34]["X"] + rows[34]["c_j"])
    g = v29_arm.the_gap_law(dth, rows[34]["c_j"], cached(xj), 0.0)
    print("  THE JOINT 34/35: the position %14.6f  the bore %14.6f  "
          "the law's gap %12.6f  the separation %12.6f"
          % (xj, cached(xj), g, sep), flush=True)
    print("     the trim_r + the trim_a = %.6f + %.6f = %.6f"
          % (rows[34]["trim_r"], rows[35]["trim_a"],
             rows[34]["trim_r"] + rows[35]["trim_a"]), flush=True)
    print("     the separation should be the gap MINUS that", flush=True)

print()
print("*** AND THE JOINT's POSITION AGAINST THE RAMP: ***", flush=True)
for pp in (0.39221500, 0.39222000):
    sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
    aa = (TIP / 2.0) / sh[0]["h_j"]
    rows, _span, _lv, _tp, _mc, _cf = v29_arm._build(
        b, pp, aa, None, cached, n, dth, 0.0)
    xj = rows[34]["X"] + rows[34]["c_j"]
    print("  the p %.8f: the joint at %14.6f, the bore %14.6f, the "
          "unit 34's own bore %14.6f"
          % (pp, xj, cached(xj), holder.the_bore(34)), flush=True)
