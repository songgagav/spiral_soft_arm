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

print("THE CACHED LAW vs THE UNCACHED LAW, ON THE HOLDER's OWN LAYOUT",
      flush=True)
print("=" * 100, flush=True)
print()
worst = 0.0
worst_x = None
for j in range(lay.unit_count):
    u = lay.unit(j)
    for f in (0.05, 0.25, 0.5, 0.75, 0.95):
        x = u.x_start + f * u.length
        a = cached(x)
        b = vl.the_bore_at(x, holder.mids, holder.radii, holder.sags,
                           holder.angles, holder.spans)
        d = abs(a - b)
        if d > worst:
            worst = d
            worst_x = (j, f, x)
print("  the worst difference: %.9f mm at %s" % (worst, worst_x), flush=True)
print()
print("  *** AND THE KEY QUESTION: *** IS THE POSITION MAPPED TO THE", flush=True)
print("  *** RIGHT UNIT? *** THE HOLDER's SPANS vs THE LAYOUT's SPANS:",
      flush=True)
bad = 0
for j in range(lay.unit_count):
    u = lay.unit(j)
    hs = holder.spans[j]
    if abs(hs[0] - u.x_start) > 1e-9 or abs(hs[1] - u.x_end) > 1e-9:
        bad += 1
print("  the units whose holder span differs from the layout's: %d of %d"
      % (bad, lay.unit_count), flush=True)

print()
print("  *** AND A POSITION INSIDE A UNIT, MAPPED BY THE HOLDER: ***",
      flush=True)
for j in (0, 1, 2, 18, 34, 35):
    u = lay.unit(j)
    x = u.x_start + 0.5 * u.length
    jj = vl.the_unit_at(x, holder.mids, holder.spans)
    print("  the unit %2d's mid at %10.4f maps to the unit %2d  %s"
          % (j, x, jj, "OK" if jj == j else "*** THE WRONG UNIT ***"),
          flush=True)
