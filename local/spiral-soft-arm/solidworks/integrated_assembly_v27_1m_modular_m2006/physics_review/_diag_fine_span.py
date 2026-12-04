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

b = math.log(base / tip) / ((n - 1) * math.radians(dth))


def the_span(pp, cc):
    sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
    aa = (tip / 2.0) / sh[0]["h_j"]
    return v29_arm._build(b, pp, aa, cc, cached, n, dth, 0.0)[1]


units = lay.units
radii = core_law([u.length for u in units], [u.cable_hole_r for u in units])
mids = [u.mid for u in units]
cc = (radii, mids)

print("THE SPAN's FINE STRUCTURE NEAR p = 0.392", flush=True)
print("=" * 100, flush=True)
print()
print("  %14s %16s %14s" % ("the p", "the span", "the step"), flush=True)
prev = None
for k in range(41):
    pp = 0.3910 + 0.0020 * k / 40.0
    s = the_span(pp, cc)
    st = "" if prev is None else "%.6f" % (s - prev)
    print("  %14.8f %16.6f %14s" % (pp, s, st), flush=True)
    prev = s

print()
print("  *** IS THE SPAN MONOTONE ON A FINE GRID? ***", flush=True)
bad = 0
prev = None
for k in range(401):
    pp = 0.3900 + 0.0040 * k / 400.0
    s = the_span(pp, cc)
    if prev is not None and s > prev + 1e-9:
        bad += 1
        if bad <= 5:
            print("    *** THE SPAN ROSE at the p %.8f: %.6f -> %.6f"
                  % (pp, prev, s), flush=True)
    prev = s
print("  the rises: %d of 400" % bad, flush=True)
