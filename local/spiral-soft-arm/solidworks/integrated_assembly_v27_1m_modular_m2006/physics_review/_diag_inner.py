"""WHY DOES THE REGULA FALSI RUN ALL 60 STEPS?"""
import sys, math, time
sys.path.insert(0, '.')
import v29_arm, v30_layout as vl, v30_const as vc

n = 24
L = 2600.0
tip = 8.8
dth = vc.TOTAL_CURL / (n - 1)
b = math.log(v29_arm.BASE_DIA_MM / tip) / ((n - 1) * math.radians(dth))

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                    tip_dia_mm=tip, length_mm=L)
holder = vl.the_bore_law_holder(lay)
core_law = vl.the_accumulated_law(lay)

def span_at(pp, cc):
    sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
    aa = (tip / 2.0) / sh[0]["h_j"]
    return v29_arm._build(b, pp, aa, cc, holder, n, dth, 0.0)[1]

# the bracket, then the REAL inner loop, PRINTED
core = None
import v29_arm as _va
_real = _va._build
def cb(*a, **k):
    return _real(*a, **k)

lay2 = _va.solve(verbose=False, n_units=n, dtheta_deg=dth,
                 tip_dia_mm=tip, length_mm=L,
                 core_law=core_law, bore_law=holder)
print("  the solve with the core law: DONE, the span %.6f"
      % (lay2.units[-1].x_end - lay2.units[0].x_start), flush=True)
