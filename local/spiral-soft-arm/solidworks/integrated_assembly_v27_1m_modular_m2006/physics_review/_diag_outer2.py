"""THE OUTER LOOP: WHAT ARE THE TWO p's, AND WHAT IS THE SPAN?"""
import sys, math, time
sys.path.insert(0, '.')
import v29_arm, v30_layout as vl, v30_const as vc

n = 24
L = 2600.0
tip = 8.8
dth = vc.TOTAL_CURL / (n - 1)

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                    tip_dia_mm=tip, length_mm=L)
holder = vl.the_bore_law_holder(lay)
print("  the bare layout: p=%.12f, the span %.6f"
      % (lay.p, lay.units[-1].x_end - lay.units[0].x_start), flush=True)
print("  the bare layout's core radii: %.4f .. %.4f"
      % (lay.units[0].core_r, lay.units[-1].core_r), flush=True)

for it in range(6):
    core_law = vl.the_accumulated_law(lay)
    lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                            bore_law=holder, n_units=n, dtheta_deg=dth,
                            tip_dia_mm=tip, length_mm=L)
    s_new = holder.update(lay_new)
    a = core_law([u.length for u in lay.units], [u.cable_hole_r for u in lay.units])
    b = core_law([u.length for u in lay_new.units], [u.cable_hole_r for u in lay_new.units])
    d = max(abs(a[j] - b[j]) for j in range(len(a)))
    print("  it %d: p=%.12f, the span %.6f, the change %.6e, "
          "the core %.4f..%.4f"
          % (it, lay_new.p, lay_new.units[-1].x_end - lay_new.units[0].x_start,
             d, lay_new.units[0].core_r, lay_new.units[-1].core_r), flush=True)
    lay = lay_new
