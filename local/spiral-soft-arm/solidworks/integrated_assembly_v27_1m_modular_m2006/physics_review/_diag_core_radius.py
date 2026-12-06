"""THE CORE's RADIUS: THE LAYOUT's OWN, THE LAW's, AND THE RECOMPUTED ONE.

*** (2026-12-03) *** WHILE MEASURING THE TRIM's BORE, *** SOMETHING
*** ELSE LOOKED WRONG: *** the root drum's bore was 7.115964 mm, *** but
*** the core's radius at the root drum, from `the_core_radii`, *** was
*** 12.3100 mm. *** A BORE OF 7.12 mm WITH A CORE OF 12.31 mm IN IT IS
*** NOT A CLEARANCE, *** IT IS A COLLISION. ***

*** *** SO THIS MODULE CHECKS THE THREE NUMBERS THAT SHOULD AGREE: ***
***  (1) THE LAYOUT's OWN `core_r` AT EACH UNIT;
***  (2) THE LAW's RADIUS, EVALUATED AT THE LAYOUT's LENGTHS;
***  (3) `the_core_radii`'s R, WHICH RE-DERIVES THE LAW FROM THE
***      ACCUMULATED MOMENTS.
***
*** *** AND THE CORE's STRESS GOES AS `M / r^3`, *** so a core that is
*** *** THINNER THAN THE LAW SAYS IS A CORE THAT IS OVERSTRESSED BY A
*** *** LARGE FACTOR -- *** and that would explain the band sweep's core
*** *** margins of 0.66, which are far below the 1.5 the design needs. ***

*** SEE [[the-core-law-must-use-the-accumulated-moment]] AND
*** [[v30-the-core-law-from-the-load]].
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

n = 36
dth = 1230.0 / 35
tip, base = 8.8, 120.0

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth, tip_dia_mm=tip,
                    length_mm=1600.0, base_dia_mm=base)
holder = vl.the_bore_law_holder(lay)
core_law = vl.the_accumulated_law(lay)

L = [u.length for u in lay.units]
G = [vl.the_span_gap(lay, j) for j in range(n)]
M = vl.the_accumulated_moments(lay)
R, B = vl.the_core_radii(lay, L, G, M)

radii_law = core_law(L, [u.cable_hole_r for u in lay.units])

print("THE CORE's RADIUS, THREE WAYS", flush=True)
print("=" * 122, flush=True)
print()
print("  %4s %12s %12s %12s %12s %12s %12s"
      % ("j", "the layout", "the law", "the recomputed",
         "the layout vs", "the law vs", "the bore"),
      flush=True)
print("  %4s %12s %12s %12s %12s %12s %12s"
      % ("", "core_r", "at lengths", "R", "the law", "the recomputed",
         "at the drum"), flush=True)
print()
worst = 0.0
worst_j = None
for j in range(n):
    u = lay.unit(j)
    a = u.core_r
    b = radii_law[j]
    c = R[j]
    rel = abs(b - c) / max(c, 1e-9)
    if rel > worst:
        worst = rel
        worst_j = j
    if j < 6 or j > 31 or rel > 0.01:
        print("  %4d %12.5f %12.5f %12.5f %12.2f%% %12.2f%% %12.5f"
              % (j, a, b, c, 100.0 * abs(a - b) / max(b, 1e-9),
                 100.0 * rel, holder.the_bore(j)), flush=True)

print()
print("  the worst the law vs the recomputed: %.4f %% at the unit %d"
      % (100.0 * worst, worst_j), flush=True)
print()
print("  *** AND THE BORE vs THE CORE: *** IS THE CORE EVER BIGGER "
      "THAN THE", flush=True)
print("  *** HOLE IT SITS IN? ***", flush=True)
bad = 0
for j in range(n):
    u = lay.unit(j)
    if holder.the_bore(j) < u.core_r:
        bad += 1
print("  the units whose bore is SMALLER than their core: %d of %d"
      % (bad, n), flush=True)
print()
for j in range(n):
    u = lay.unit(j)
    if holder.the_bore(j) < u.core_r:
        print("    the unit %2d: the core %10.5f, the bore %10.5f  *** "
              "THE CORE DOES NOT FIT ***" % (j, u.core_r, holder.the_bore(j)),
              flush=True)
