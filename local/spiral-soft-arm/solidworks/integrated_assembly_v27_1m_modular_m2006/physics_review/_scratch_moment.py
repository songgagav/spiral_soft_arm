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
# *** (2026-12-09) *** AND **THE **DEFECT **IN **THE **FIRST **VERSION **OF **THIS
# *** **SCRIPT**: *** **IT **COMPARED **THE **LOAD **LAW **AGAINST **THE **AUTHOR's
# *** **LAW **AT **SCALE **1.0**, *** **BUT **THE **SOLVER **SCALES **THE
# *** **AUTHOR's **LAW **BY **CORE_SCALE_AUTHOR **= 1.8** *** **-- **SO **THE
# *** **"10.43x" **WAS **AN **ARTEFACT **OF **THE **MISSING **SCALE**, *** **AND
# *** **THE **REAL **RATIO **IS **3.22x** *** *** *** *** ***.
# *** *** *** *** *** AND **THE **LESSON**: *** **A **COMPARISON **BETWEEN **TWO
# *** **LAWS **MUST **PUT **BOTH **ON **THE **SAME **SCALE **BEFORE **IT **IS
# *** **CALLED **A **DISCREPANCY** *** *** *** *** ***.
SCALE = vc.CORE_SCALE_AUTHOR

print("=== THE AUTHOR's CORE, AT THE SCALE THE SOLVER USES ===")
print("  the author's arm: 42 units / 1230 deg; the solver scales the")
print("  author's law by CORE_SCALE_AUTHOR = %.3f" % SCALE)
print()
print("=== THE MASS: THE TWO CORES, AT THE SAME SCALE ===")
v_load = sum(math.pi * radii[j] ** 2 * lengths[j] for j in range(n))
v_auth = 0.0
v_auth_raw = 0.0
for j in range(n):
    x_author = lay.unit(j).mid - L / 2.0
    r_raw = d3.K_CORE * x_author + d3.C_CORE
    v_auth_raw += math.pi * r_raw ** 2 * lengths[j]
    v_auth += math.pi * (SCALE * r_raw) ** 2 * lengths[j]
print("  the load law's core volume  %9.1f mm3  (%.1f g)"
      % (v_load, v_load * vc.TPU_DENSITY))
print("  the author's law at scale 1.0 %9.1f mm3  (%.1f g)"
      % (v_auth_raw, v_auth_raw * vc.TPU_DENSITY))
print("  the author's law at scale %.2f  %9.1f mm3  (%.1f g)"
      % (SCALE, v_auth, v_auth * vc.TPU_DENSITY))
print("  the ratio against the scaled law: %.4f" % (v_load / max(v_auth, 1e-9)))
print()
print("=== THE RATIO **POINT **BY **POINT**, *** **AT **THE **SAME **SCALE** ===")
for j in [0, 1, 2, 3, n // 2, n - 3, n - 2, n - 1]:
    x_author = lay.unit(j).mid - L / 2.0
    ra = SCALE * (d3.K_CORE * x_author + d3.C_CORE)
    print("  j %2d  r_load %8.4f  r_author %8.4f  the ratio %7.4f"
          % (j, radii[j], ra, radii[j] / max(ra, 1e-9)))
print()
print("  *** SO THE LOAD LAW's CORE IS **THICKER **THAN **THE **AUTHOR's")
print("  *** SCALED **LAW **AT **EVERY **STATION**, *** **AND **THE **GAP **IS")
print("  *** BIGGEST **AT **MID-SPAN** (*** **ABOUT **2.09x**). ***")
print("  *** THIS **IS **NOT **YET **A **FINDING**: *** **THE **LOAD **LAW **IS **A")
print("  *** STRESS **SIZING **AND **THE **AUTHOR's **IS **A **TAPER**, *** **AND **A")
print("  *** THICKER **CORE **IS **A **DEFENSIBLE **CHOICE **IF **THE **STRESS **LAW")
print("  *** NEEDS **IT. *** **WHAT **IS **OPEN **IS **WHETHER **THE **AUTHOR's")
print("  *** TAPER **WAS **INTENDED **AS **THE **CORE's **RULE **OR **ONLY **AS **ITS")
print("  *** PROPORTION**, *** **AND **THE **3.2x **MASS **IS **A **BUDGET **FACT** *** *** *** *** ***.")
