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

# *** THE TAPER, THE SOLVER's OWN. ***
b = math.log(base / tip) / ((n - 1) * math.radians(dth))


def the_span(pp, cc):
    sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
    aa = (tip / 2.0) / sh[0]["h_j"]
    return v29_arm._build(b, pp, aa, cc, cached, n, dth, 0.0)[1]


units = lay.units
radii = core_law([u.length for u in units], [u.cable_hole_r for u in units])
mids = [u.mid for u in units]
cc = (radii, mids)

print("THE SPAN AT A FIXED p AND A FIXED core, REPEATED", flush=True)
for k in range(5):
    print("  %d: %r" % (k, the_span(0.391979460, cc)), flush=True)

print()
print("  AND WITH A PERTURBED core, THE SAME p:", flush=True)
for k in range(4):
    cc2 = ([cc[0][j] * (1.0 + 0.001 * k) for j in range(n)], cc[1])
    print("  the core x%.3f: the span %r"
          % (1.0 + 0.001 * k, the_span(0.391979460, cc2)), flush=True)

print()
print("  AND THE SPAN OVER p, WITH THIS core:", flush=True)
for i in range(0, 17):
    pp = 0.30 + 0.16 * i / 16.0
    print("  the p %.6f: the span %12.4f" % (pp, the_span(pp, cc)), flush=True)
