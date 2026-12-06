import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

n = 36
dth = 1230.0 / 35
tip, base, length = 8.8, 120.0, 1600.0

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth, tip_dia_mm=tip,
                    length_mm=length, base_dia_mm=base)
holder = vl.the_bore_law_holder(lay)
cached = vl.the_bore_law_cached(holder)

print("THE BORE LAW's OWN STEPS, SAMPLED DENSELY", flush=True)
print("=" * 100, flush=True)
print()

x0 = lay.units[0].x_start
x1 = lay.units[-1].x_end
N = 200000
prev = None
steps = []
for i in range(N + 1):
    x = x0 + (x1 - x0) * i / N
    v = cached(x)
    if prev is not None:
        d = v - prev[1]
        if abs(d) > 1e-9:
            steps.append((prev[0], x, d, prev[1], v))
    prev = (x, v)

print("  the steps above 1e-9 mm: %d" % len(steps), flush=True)
print()
if steps:
    print("  %14s %14s %14s %14s" % ("the x before", "the x after",
                                     "the step", "the bore"), flush=True)
    for a, b, d, va, vb in steps[:40]:
        print("  %14.6f %14.6f %14.6f %10.4f -> %10.4f"
              % (a, b, d, va, vb), flush=True)

print()
print("  *** AND THE UNITS' OWN SPANS, so the steps can be placed: ***",
      flush=True)
print("  %4s %14s %14s %14s" % ("j", "the x start", "the x end",
                                "the bore"), flush=True)
for j in range(n):
    u = lay.unit(j)
    print("  %4d %14.6f %14.6f %14.6f"
          % (j, u.x_start, u.x_end, holder.the_bore(j)), flush=True)
