"""THE OUTER FIXED POINT: DOES IT CONVERGE, AND HOW MANY ROUNDS?"""
import sys, time
sys.path.insert(0, '.')
import v29_arm, v30_layout as vl, v30_const as vc

N = [0]
_b = v29_arm._build
def cb(*a, **k):
    N[0] += 1
    return _b(*a, **k)
v29_arm._build = cb

# *** THE OUTER LOOP, RUN BY HAND, WITH THE COUNT AND THE CHANGE. ***
n = 24
L = 2600.0
tip = 8.8
dth = vc.TOTAL_CURL / (n - 1)

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                    tip_dia_mm=tip, length_mm=L)
holder = vl.the_bore_law_holder(lay)
cs = None
ps = None
t0 = time.time()
for it in range(120):
    c0 = N[0]
    core_law = vl.the_accumulated_law(lay)
    lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                            bore_law=holder, n_units=n, dtheta_deg=dth,
                            tip_dia_mm=tip, length_mm=L,
                            core_start=None, p_start=None)
    s_new = holder.update(lay_new)
    a = core_law([u.length for u in lay.units], [u.cable_hole_r for u in lay.units])
    b = core_law([u.length for u in lay_new.units], [u.cable_hole_r for u in lay_new.units])
    d = max(abs(a[j] - b[j]) for j in range(len(a)))
    d = max(d, max(abs(s_new[j] - holder.sags[j]) for j in range(len(s_new))))
    lay = lay_new
    _new = ([u.core_r for u in lay.units], [u.mid for u in lay.units])
    if cs is None:
        cs = _new
    else:
        cs = ([cs[0][j] + 0.5 * (_new[0][j] - cs[0][j]) for j in range(n)],
              _new[1])
    ps = lay.p
    print("  it %3d: %6d builds, the change %.6e, the elapsed %.1f s"
          % (it, N[0] - c0, d, time.time() - t0), flush=True)
    if d < 1e-9:
        print("  CONVERGED at the iteration %d" % it, flush=True)
        break
else:
    print("  *** IT DID NOT CONVERGE IN 120 ROUNDS ***", flush=True)
print("  THE TOTAL: %d builds, %.1f s" % (N[0], time.time() - t0), flush=True)
