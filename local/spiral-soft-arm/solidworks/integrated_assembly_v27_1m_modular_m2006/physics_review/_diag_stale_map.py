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
core_law = vl.the_accumulated_law(lay)

print("THE HOLDER's SPANS vs THE LAYOUT'S, AFTER THE LAYOUT MOVES",
      flush=True)
print("=" * 100, flush=True)
print()

# *** THE HOLDER's SPANS ARE FROZEN AT THE INITIAL LAYOUT. *** THE INNER
# *** SOLVE MOVES THE LAYOUT. *** SO THE POSITION->UNIT MAP IS STALE. ***

lay2 = v29_arm.solve(verbose=False, core_law=core_law, bore_law=cached,
                     n_units=n, dtheta_deg=dth, tip_dia_mm=tip,
                     length_mm=length, base_dia_mm=base)

print("  the holder's span max: %.4f, the layout's span max: %.4f"
      % (holder.spans[-1][1], lay2.units[-1].x_end), flush=True)
print()
bad = 0
worst = 0.0
for j in range(lay2.unit_count):
    u = lay2.unit(j)
    x = u.x_start + 0.5 * u.length
    jj = vl.the_unit_at(x, holder.mids, holder.spans)
    if jj != j:
        bad += 1
        d = abs(holder.spans[jj][0] - u.x_start)
        worst = max(worst, d)
print("  the units whose mid maps to the WRONG unit: %d of %d"
      % (bad, lay2.unit_count), flush=True)
print("  the worst mismatch: %.4f mm" % worst, flush=True)
print()
print("  *** AND THE BORE AT THE MOVED LAYOUT's MIDs, *** CACHED vs THE "
      "LAW", flush=True)
print("  *** ON THE UNIT's OWN SAG: ***", flush=True)
worst = 0.0
for j in range(lay2.unit_count):
    u = lay2.unit(j)
    x = u.x_start + 0.5 * u.length
    a = cached(x)
    # *** THE LAW, EVALUATED WITH THE LAYOUT's OWN SAG AND ANGLE. ***
    sag = vl.the_sags(lay2)[j]
    ang = vl.the_angles(lay2)[j]
    rc = lay2.core_radius_at(u.mid)
    b = max(rc + sag, rc / max(1e-6, math.cos(ang))) + vl.CLEAR
    worst = max(worst, abs(a - b))
print("  the worst difference: %.6f mm" % worst, flush=True)
