"""A SCRATCH EXPERIMENT: **THE CORE LAW ON THE **CELL** SPAN**, AND WHAT
IT DOES TO THE WHOLE SOLVE.

*** THE QUESTION: *** THE V30's CORE LAW SIZES THE RADIUS SO EVERY JOINT
*** TURNS EXACTLY **Θ**, *** OVER THE **ARC** SPAN (`R·Θ`) WITH THE
*** **ACCUMULATED** MOMENT. *** THE CELL LAW -- *** WHICH IS THE LAW THAT
*** FITS THE AUTHOR's OWN **WORKING** ARM *** (*** SEE
*** [[the-cell-law-is-the-law-that-fits-the-author]] ***) -- *** USES THE
*** **CELL** SPAN (`L_drum + L_gap`). *** WHAT HAPPENS IF THE CORE IS SIZED
*** ON THE **CELL** SPAN?
"""
import sys
import math
sys.path.insert(0, '.')
import v30_layout as vl
import v30_drum as vd
import v30_const as vc

lay = vl.the_layout()
n = lay.unit_count
T = vl.the_tensions(n, lay.dtheta_deg)
lengths = [u.length for u in lay.units]
gaps = [vl.the_span_gap(lay, j) for j in range(n)]
m_acc = vl.the_accumulated_moments(lay)
radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
E = vc.E
th = math.radians(lay.dtheta_deg)

print("=== THE STRESS SCALES AS: sigma ~ M^(1/4) / l_free^(3/4) ===")
print("  so the ratio of two laws is (M1/M2)^(1/4) * (l2/l1)^(3/4).")
print()
worst = 0.0
wj = -1
for j in range(n - 1):
    R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
    s = 4.0 * m_acc[j] / (math.pi * radii[j] ** 3)
    if s > worst:
        worst = s
        wj = j
l_arc = vd.the_unit_geometry(lengths[wj], gaps[wj], bonds[wj])[0] * th
l_cell = lengths[wj] + gaps[wj]
print("  the V30's law: %.4f MPa (the cell %d), the arc %.4f, the cell %.4f"
      % (worst, wj, l_arc, l_cell))
print("  the CELL span's factor: %.4f" % ((l_arc / l_cell) ** 0.75))
print("  the CELL-span stress: %.4f MPa, the margin %.4f"
      % (worst * (l_arc / l_cell) ** 0.75,
         vc.STRENGTH / (worst * (l_arc / l_cell) ** 0.75)))
print()

print("=== AND THE **STALL** vs THE **DUTY** ===")
print("  the tensions are the STALL profile, so the moment is the stall.")
print("  the stress goes as M^(1/4), so the duty's factor is %.4f"
      % (0.0302 ** 0.25))
print("  the CELL span at the STALL:  %.4f MPa, the margin %.4f"
      % (worst * (l_arc / l_cell) ** 0.75,
         vc.STRENGTH / (worst * (l_arc / l_cell) ** 0.75)))
print("  the CELL span at the DUTY:   %.4f MPa, the margin %.4f"
      % (worst * (l_arc / l_cell) ** 0.75 * 0.0302 ** 0.25,
         vc.STRENGTH / (worst * (l_arc / l_cell) ** 0.75 * 0.0302 ** 0.25)))
print()

print("=== AND THE **LOCAL** MOMENT (the V29's), ON THE CELL SPAN ===")
worst_l = 0.0
for j in range(n - 1):
    M = T[j] * lay.unit(j).cable_hole_r
    lf = lengths[j] + gaps[j]
    r = (4.0 * M * lf / (math.pi * E * th)) ** 0.25
    worst_l = max(worst_l, E * r * th / lf)
print("  the worst %.4f MPa, the margin %.4f" % (worst_l,
                                                  vc.STRENGTH / worst_l))
