"""WHERE IS THE CORE, AND WHAT DOES THE CAD PRINT?

*** (2026-12-03) *** TWO OPEN QUESTIONS, ONE MEASUREMENT. ***

*** *** (1) THE 0.163 mm SHORTFALL. *** THE INTERPOLATED BORE LAW IS
*** *** SMOOTH (measured: the span's biggest jump fell to 0.014443 mm)
*** *** BUT IT SHORTFALLS THE CORE BY 0.163261648 mm SOMEWHERE. *** THE
*** *** SUSPECT IS THE **DAMPING**: *** `the_bore_law_holder` blends its
*** *** radii toward the new ones, *** so the law's radii are NOT the
*** *** core's radii, *** and the law interpolates its own damped copy
*** *** while `lay.core_radius_at(x)` interpolates the CORE's copy. ***

*** *** (2) THE `core_r` DISCREPANCY. *** `u.core_r` (the unit's stored
*** *** attribute) IS MEASURED TO BE 43% TO 76% SMALLER THAN THE CORE
*** *** LAW's RADIUS AT THE SAME MID. *** *** SO: *** WHAT IS `core_r`,
*** *** WHICH ONE DOES THE CAD PRINT, *** AND WHICH ONE DOES THE STRESS
*** *** CALCULATION USE? ***

*** THIS MODULE MEASURES BOTH, AND ANSWERS WITH NUMBERS.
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

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth, tip_dia_mm=TIP,
                    length_mm=1600.0, base_dia_mm=BASE)
holder = vl.the_bore_law_holder(lay)

print("THE CORE's CURVE vs THE LAYOUT's STORED NUMBERS", flush=True)
print("=" * 100, flush=True)
print()
print("  %3s %13s %13s %13s %13s %13s %9s"
      % ("j", "the mid", "u.core_r", "the law at the mid",
         "holder.radii", "the sag", "the ratio"), flush=True)
print()

worst = 0.0
worst_j = None
for j in range(lay.unit_count):
    u = lay.unit(j)
    law_at_mid = lay.core_radius_at(u.mid)
    ratio = u.core_r / law_at_mid if law_at_mid > 0 else 0.0
    print("  %3d %13.6f %13.6f %13.6f %13.6f %13.6f %9.4f"
          % (j, u.mid, u.core_r, law_at_mid, holder.radii[j],
             holder.sags[j], ratio), flush=True)
    d = abs(u.core_r - law_at_mid)
    if d > worst:
        worst = d
        worst_j = j
print()
print("  the worst disagreement between u.core_r and the law: %.9f mm"
      % worst, flush=True)

print()
print("*** AND THE HOLDER's DAMPING: ***", flush=True)
fresh = [lay.core_radius_at(lay.unit(j).mid) for j in range(lay.unit_count)]
worst_damp = 0.0
for j in range(lay.unit_count):
    d = abs(holder.radii[j] - fresh[j])
    worst_damp = max(worst_damp, d)
print("  the holder's radii vs the layout's own: the worst %.9f mm"
      % worst_damp, flush=True)
print("  the holder's version: %d (it bumps on every update)"
      % holder.the_version, flush=True)

print()
print("*** AND WHERE THE 0.163 mm SHORTFALL IS: ***", flush=True)
print("  (the interpolated law's core radius vs the layout's own)", flush=True)

# *** THE INTERPOLATED LAW, AS IN `_diag_interp`. ***
rows = []
for j in range(lay.unit_count):
    u = lay.unit(j)
    rows.append((u.mid, holder.radii[j], holder.sags[j], holder.angles[j]))
rows.sort()
xs = [r[0] for r in rows]
cores = [r[1] for r in rows]
sags = [r[2] for r in rows]
angs = [r[3] for r in rows]


def the_interp_core(x):
    nn = len(xs)
    if x <= xs[0]:
        i, t = 0, 0.0
    elif x >= xs[-1]:
        i, t = nn - 2, 1.0
    else:
        lo, hi = 0, nn - 1
        while lo < hi - 1:
            mid = (lo + hi) // 2
            if xs[mid] <= x:
                lo = mid
            else:
                hi = mid
        i = lo
        t = (x - xs[i]) / max(1e-12, xs[i + 1] - xs[i])
        t = min(1.0, max(0.0, t))
    return cores[i] + t * (cores[i + 1] - cores[i])


worst_sc = 0.0
worst_at = None
N = 4000
x0 = lay.units[0].x_start
x1 = lay.units[-1].x_end
for i in range(N + 1):
    x = x0 + (x1 - x0) * i / N
    d = the_interp_core(x) - lay.core_radius_at(x)
    if abs(d) > worst_sc:
        worst_sc = abs(d)
        worst_at = x
print("  the interpolated core vs the layout's own core: the worst "
      "%.9f mm at the x %.6f" % (worst_sc, worst_at), flush=True)
print("  the first mid %.6f, the last mid %.6f, the x_start %.6f, "
      "the x_end %.6f"
      % (xs[0], xs[-1], x0, x1), flush=True)
print("  *** IS THE SHORTFALL OUTSIDE THE MID's? ***", flush=True)
print("  (the law CLAMPS beyond the end mids; the core law EXTRAPOLATES)",
      flush=True)

print()
print("*** AND THE CAD's CORE: ***", flush=True)
print("  the core's radii the CAD was given (lay.core_r_tip/root): "
      "%.6f / %.6f" % (lay.core_r_tip, lay.core_r_root), flush=True)
print("  the law's radius at the tip and at the root: %.6f / %.6f"
      % (lay.core_radius_at(lay.units[0].mid),
         lay.core_radius_at(lay.units[-1].mid)), flush=True)
print("  the units' stored core_r, the first and the last: %.6f / %.6f"
      % (lay.units[0].core_r, lay.units[-1].core_r), flush=True)
