"""THE TRIM's BISECTION, AND THE RAMP IT CROSSES.

*** (2026-12-03) *** THE JUMP IS IN THE **TRIM**, NOT THE LAW. *** THE
*** *** MEASUREMENT: *** at p = 0.392215 -> 0.392220 the span falls by
*** *** 19.035421 mm, *** the gaps do not move at all, *** and the only
*** *** things that move are: *** the unit 34's `trim_r` goes from
*** *** 3.346970 to 17.639508, *** and the unit 35's `trim_a` goes from
*** *** 1.421683 to 6.150418. *** *** AND `r_bore` DOES NOT MOVE. ***

*** *** SO THE TRIM's BISECTION IS LANDING ON A DIFFERENT ROOT. *** THE
*** *** TRIM CUTS THE DRUM DOWN TO `bore_r(x) + END_WALL`, *** AND
*** *** `bore_r` RAMPS DOWN BY 31.67 mm ACROSS THE 4.29 mm GAP BETWEEN
*** *** THE UNITS 34 AND 35 -- *** so the function the bisection is
*** *** inverting HAS A STEEP RAMP IN IT, *** and the bisection's
*** *** bracketing (lo = 0, hi = the cell's edge) can straddle the ramp
*** *** and land on either side. ***

*** *** AND THAT IS THE POINT: *** A BISECTION ON A FUNCTION WITH A STEEP
*** *** RAMP IS FINE, *** but a bisection on a function with a **STEP** IS
*** *** NOT, *** and the ramp becomes a step when the bisection's
*** *** 44 STEPS CANNOT RESOLVE IT. *** *** 44 STEPS OVER THE CELL's
*** *** 124 mm IS 7e-12 mm, *** so the ramp IS resolved -- *** and yet
*** *** the answer jumped. *** SO SOMETHING ELSE IS AT PLAY. ***

*** THIS MODULE MEASURES THE TRIM's FUNCTION DIRECTLY, AT THE TWO `p`
*** VALUES, AND FINDS WHERE IT IS DISCONTINUOUS.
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
    for j in (34, 35):
        u = rows[j]
        print("  the unit %2d: the X %12.6f the c_j %12.6f the trim_a "
              "%10.6f the trim_r %10.6f"
              % (j, u["X"], u["c_j"], u["trim_a"], u["trim_r"]), flush=True)
        print("     the x_start %12.6f the x_end %12.6f the length "
              "%12.6f" % (u["x_start"], u["x_end"], u["length"]), flush=True)

print()
print("THE TRIM's FUNCTION FOR THE UNIT 34, AT THE TWO p's", flush=True)
print("  (the profile minus the bore, against the trim's position)",
      flush=True)
for pp in (0.39221500, 0.39222000):
    sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
    aa = (TIP / 2.0) / sh[0]["h_j"]
    rows, _span, _lv, _tp, _mc, _cf = v29_arm._build(
        b, pp, aa, None, cached, n, dth, 0.0)
    r = rows[34]
    X = r["X"]
    print()
    print("  THE p %.8f, the unit 34's X = %.6f" % (pp, X), flush=True)
    prev = None
    for k in range(41):
        mid = r["c_j"] * k / 40.0
        # *** THE TRIM's BISECTION EVALUATES THE PROFILE AT
        # *** `X + c_j - mid` FOR THE ROOT-WARD TRIM. ***
        x = X + r["c_j"] - mid
        prof = v29_arm._cell_profile(sh, x - X)
        bore = cached(x)
        gap = prof - bore
        if prev is not None and abs(gap - prev[1]) > 0.5:
            print("    *** THE TRIM's FUNCTION STEPS: %.6f -> %.6f at the "
                  "x %.6f (the bore %.6f) ***"
                  % (prev[1], gap, x, bore), flush=True)
        prev = (x, gap)
    # *** AND THE ANSWER: ***
    print("    the trim_r %.6f" % r["trim_r"], flush=True)
