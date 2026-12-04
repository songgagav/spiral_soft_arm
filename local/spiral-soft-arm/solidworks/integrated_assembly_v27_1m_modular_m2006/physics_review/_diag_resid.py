"""WHERE IS THE RESIDUAL 14.1, AND WHICH OF THE TWO `a`/`b` TERMS?"""
import sys, math
sys.path.insert(0, '.')
import v29_arm, v30_layout as vl, v30_const as vc

n = 24; L = 2600.0; tip = 8.8
dth = vc.TOTAL_CURL / (n - 1)
b = math.log(v29_arm.BASE_DIA_MM / tip) / ((n - 1) * math.radians(dth))

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                    tip_dia_mm=tip, length_mm=L)
holder = vl.the_bore_law_holder(lay)
core_law = vl.the_accumulated_law(lay)

def span(p):
    sh = v29_arm._layout_shapes(1.0, b, p, dth, n)
    a = (tip / 2.0) / sh[0]["h_j"]
    return v29_arm._build(b, p, a, None, holder, n, dth, 0.0)[1]

# the SOLVER's own p
p_sol = lay.p
print("  the solver's p = %.12f, the span %.6f" % (p_sol, span(p_sol)), flush=True)

# the law's radii at the solver's layout
radii = core_law([u.length for u in lay.units], [u.cable_hole_r for u in lay.units])
own = [u.core_r for u in lay.units]
print("  the law's radii vs the layout's own:", flush=True)
for j in (0, 1, 5, 12, 18, 23):
    print("    j=%2d: the law %10.5f  the layout %10.5f  the difference %+9.5f"
          % (j, radii[j], own[j], radii[j] - own[j]), flush=True)
print("  THE BIGGEST DIFFERENCE: %.5f"
      % max(abs(radii[j]-own[j]) for j in range(n)), flush=True)

# *** AND THE CACHED LAYOUT's p, for comparison ***
try:
    import json
    d = json.load(open("_v30_layout.json", encoding="utf-8"))
    print("  the CACHE's p = %.12f, the span %.6f"
          % (d.get("the_p"), d.get("the_span")), flush=True)
except Exception as e:
    print("  (the cache: %s)" % str(e)[:60], flush=True)
