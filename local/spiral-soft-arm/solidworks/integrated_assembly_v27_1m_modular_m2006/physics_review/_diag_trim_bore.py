"""WHICH UNIT's BORE DOES THE TRIM ACTUALLY USE?

*** (2026-12-03) *** THE SPAN's FUNCTION HAS A 20.5 mm JUMP, *** AND THE
*** CAUSE IS THE BORE's LAW BEING PIECEWISE-CONSTANT PER UNIT. *** But
*** there is a SHARPER STATEMENT, and it is THE ONE THAT MATTERS: ***

*** *** `v29_arm._build` TRIMS EACH DRUM BY BISECTING ON THE POSITION
*** *** `bore_r(X[j] + mid)`, *** AND THE POSITIONS IT EVALUATES ARE ALL
*** *** IN THE **GAP** BEFORE THE UNIT -- *** because the cell's start
*** *** `X[j]` is AFTER the previous cell's material ends, and the
*** *** material the trim is CUTTING starts at `X[j] + ta`. ***

*** *** AND `the_unit_at` PUTS A POSITION IN A GAP TO THE **NEARER**
*** *** UNIT. *** So the trim of unit j evaluates the bore at positions
*** *** that belong to unit j-1, *** and it CUTS THE DRUM TO THE WRONG
*** *** UNIT's BORE. *** *** THAT IS THE DEFECT. ***

*** *** AND THE PROOF IS THE MEASUREMENT BELOW: *** the bore the trim
*** *** used, against the unit's OWN bore, *** for every unit. ***

*** SEE [[the-span-function-has-a-jump-discontinuity]] AND
*** [[v30-the-bore-must-follow-the-core]].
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
cached = vl.the_bore_law_cached(holder)

print("WHICH UNIT's BORE DOES THE TRIM USE?", flush=True)
print("=" * 118, flush=True)
print()
print("  %4s %14s %14s %14s %10s"
      % ("j", "the trim's x", "the bore used", "the unit's OWN", "the error"),
      flush=True)
print()

worst = 0.0
worst_j = None
for j in range(lay.unit_count):
    u = lay.unit(j)
    # *** THE TIP-WARD TRIM's POSITION: *** the cell's start, which is
    # *** the gap BEFORE the unit. ***
    x = u.x_start - 0.5 * (u.x_start - u.trim_a) if j > 0 else u.x_start
    used = cached(x)
    own = holder.the_bore(j)
    d = used - own
    if abs(d) > worst:
        worst = abs(d)
        worst_j = j
    if j < 8 or j > 32 or abs(d) > 1.0:
        print("  %4d %14.6f %14.6f %14.6f %10.4f%s"
              % (j, x, used, own, d, "   *** THE WRONG UNIT ***"
                 if abs(d) > 1e-6 else ""), flush=True)

print()
print("  the worst error: %.6f mm at the unit %d" % (worst, worst_j),
      flush=True)
print()

# *** THE NEGATIVE CONTROL: *** THE TRIM's POSITION MUST MAP TO A
# *** DIFFERENT UNIT THAN THE ONE BEING TRIMMED. *** IF IT DID NOT,
# *** THERE WOULD BE NO DEFECT AND THE WHOLE DIAGNOSIS WOULD BE WRONG.
print("  *** THE NEGATIVE CONTROL: *** THE UNIT THE TRIM's POSITION "
      "BELONGS TO", flush=True)
same = 0
for j in range(1, lay.unit_count):
    u = lay.unit(j)
    x = u.x_start - 0.5 * (u.x_start - u.trim_a)
    jj = vl.the_unit_at(x, holder.mids, holder.spans)
    if jj == j:
        same += 1
print("  the units whose trim position belongs to ITSELF: %d of %d"
      % (same, lay.unit_count - 1), flush=True)
print()
print("  *** AND THE UNIT it belongs to: ***", flush=True)
for j in range(lay.unit_count):
    u = lay.unit(j)
    x = u.x_start - 0.5 * (u.x_start - u.trim_a) if j > 0 else u.x_start
    jj = vl.the_unit_at(x, holder.mids, holder.spans)
    if jj != j:
        print("      the unit %2d's trim position maps to the unit %2d"
              % (j, jj), flush=True)
