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


def the_build(pp, cc):
    sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
    aa = (tip / 2.0) / sh[0]["h_j"]
    return v29_arm._build(b, pp, aa, cc, cached, n, dth, 0.0)


units = lay.units
radii = core_law([u.length for u in units], [u.cable_hole_r for u in units])
mids = [u.mid for u in units]
cc = (radii, mids)

print("WHAT JUMPS AT p = 0.3920", flush=True)
print("=" * 100, flush=True)
print()

for pp in (0.39195, 0.39200):
    rows, span, _lv, _tp, _mc, _cf = the_build(pp, cc)
    print("  the p %.5f: the span %12.6f" % (pp, span), flush=True)
    print("    %4s %12s %12s %12s %12s"
          % ("j", "the length", "the trim a", "the trim r", "the bore"),
          flush=True)
    for j in (0, 1, 17, 18, 34, 35):
        r = rows[j]
        print("    %4d %12.6f %12.6f %12.6f %12.6f"
              % (j, r["length"], r["trim_a"], r["trim_r"], r["r_bore"]),
              flush=True)
    print()

print("  *** THE FULL COMPARISON, EVERY UNIT: ***", flush=True)
r1 = the_build(0.39195, cc)[0]
r2 = the_build(0.39200, cc)[0]
print("    %4s %14s %14s %14s" % ("j", "the length", "the trim a",
                                  "the trim r"), flush=True)
for j in range(n):
    dl = r2[j]["length"] - r1[j]["length"]
    da = r2[j]["trim_a"] - r1[j]["trim_a"]
    dr = r2[j]["trim_r"] - r1[j]["trim_r"]
    if abs(dl) > 1e-6 or abs(da) > 1e-6 or abs(dr) > 1e-6:
        print("    %4d %14.6f %14.6f %14.6f   *** IT MOVED ***"
              % (j, dl, da, dr), flush=True)
