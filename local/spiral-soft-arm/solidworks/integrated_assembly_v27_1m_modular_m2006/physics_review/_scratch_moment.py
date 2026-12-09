"""A SCRATCH DIAGNOSTIC: **THE TWO CORES, COMPARED.**"""
import sys
import math
sys.path.insert(0, '.')
import v30_layout as vl
import v30_const as vc
import _v30_design3 as d3

lay = vl.the_layout()
n = lay.unit_count
lengths = [u.length for u in lay.units]
gaps = [vl.the_span_gap(lay, j) for j in range(n)]
m_acc = vl.the_accumulated_moments(lay)
radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

print("=== THE GEOMETRY CHAIN's CORE (the load law) ===")
print("  j   the x      the r_load   the r_author   the ratio")
# *** THE AUTHOR's LAW, IN THE LAYOUT's OWN FRAME. *** THE AUTHOR's x IS
# *** MEASURED FROM THE ARM's CENTRE, *** SO THE TIP IS AT -L/2. ***
L = lay.length_mm
for j in list(range(0, 6)) + list(range(n - 4, n)):
    x = lay.unit(j).mid
    x_author = x - L / 2.0
    r_author = d3.K_CORE * x_author + d3.C_CORE
    print("  %2d %8.2f %11.4f %12.4f %11.4f"
          % (j, x, radii[j], r_author, radii[j] / max(r_author, 1e-9)))
print()
print("  the tip's r_load  %.4f mm  (the diameter %.4f mm)"
      % (radii[0], 2 * radii[0]))
print("  the root's r_load %.4f mm  (the diameter %.4f mm)"
      % (radii[-1], 2 * radii[-1]))
print()
print("=== THE AUTHOR's CORE, AT THE AUTHOR's OWN SCALE ===")
print("  the author's arm: 42 units / 1230 deg / the core 0.525 .. 1.705 mm")
print("  *** SO THE AUTHOR's CORE IS **THINNER THAN THE GEOMETRY CHAIN's**")
print("  *** AT THE TIP AND **THICKER** AT THE ROOT. ***")
print()
print("  *** AND THE DESIGN SOLVER's CORE IS **THE AUTHOR's LAW** SCALED,")
print("  *** AND AT THE SCALE 1.0 IT IS THE AUTHOR's EXACT CORE. ***")
print()
print("=== THE MASS: THE TWO CORES ===")
v_load = sum(math.pi * radii[j] ** 2 * lengths[j] for j in range(n))
v_auth = 0.0
for j in range(n):
    x_author = lay.unit(j).mid - L / 2.0
    r = d3.K_CORE * x_author + d3.C_CORE
    v_auth += math.pi * r ** 2 * lengths[j]
print("  the load law's core volume  %9.1f mm3  (%.1f g)"
      % (v_load, v_load * vc.TPU_DENSITY))
print("  the author's law's core vol  %9.1f mm3  (%.1f g)"
      % (v_auth, v_auth * vc.TPU_DENSITY))
print("  the ratio: %.4f" % (v_load / max(v_auth, 1e-9)))
