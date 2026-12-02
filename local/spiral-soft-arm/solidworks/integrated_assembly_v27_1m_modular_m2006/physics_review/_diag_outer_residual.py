"""THE OUTER FIXED POINT: DOES IT CONVERGE, AND IS THE TEST HONEST?

*** (2026-12-02) *** THE OUTER LOOP'S CONVERGENCE TEST HAS BEEN SUSPECTED
*** OF BEING A TAUTOLOGY. *** `the_bore_law_holder.update` BLENDS the sag
*** with `DAMP`, and the convergence test compares `s_new` (the sag the
*** NEW layout has) against `holder.sags` (the DAMPED blend). *** So the
*** test IS measuring a real difference -- but it is measuring the
*** DIFFERENCE BETWEEN TWO DIFFERENT DAMPED QUANTITIES, not the
*** fixed point's residual. *** And `the_accumulated_law` is applied to
*** the SAME layout in `a` and `b`, with only the LENGTHS differing.
***
*** THIS MEASURES, PER ITERATION: ***
***   - the sag's residual: |s_new - holder.sags| BEFORE the blend
***   - the core's residual: |a - b| (the law's radii, old vs new)
***   - the core's own change: |lay_new.core_r - lay.core_r|
***   - the span and p
*** and it reports whether the loop EXITS on the test or runs out of
*** iterations. *** A LOOP THAT EXITS ON A TEST IT CANNOT FAIL IS NOT A
*** CONVERGENCE TEST -- see [[a-check-that-cannot-fail-is-not-a-check]].
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vconst


def the_run(n_units=52, length=2600.0, tip=8.8, base=None, n_iter=40):
    dtheta = vconst.TOTAL_CURL / (n_units - 1)
    kw = {"n_units": n_units, "dtheta_deg": dtheta, "tip_dia_mm": tip,
          "length_mm": length, "use_cache": False}
    if base is not None:
        kw["base_dia_mm"] = base

    lay = v29_arm.solve(verbose=False, n_units=n_units, dtheta_deg=dtheta,
                        tip_dia_mm=tip, length_mm=length,
                        **({"base_dia_mm": base} if base is not None else {}))
    holder = vl.the_bore_law_holder(lay)
    _core_start = None
    _p_start = None

    print("THE OUTER FIXED POINT, PER ITERATION", flush=True)
    print("=" * 104, flush=True)
    print("  %4s %12s %12s %12s %12s %12s %10s"
          % ("it", "the sag's", "the core's", "the core's", "the span",
             "p", "the time"), flush=True)
    print("  %4s %12s %12s %12s %12s %12s %10s"
          % ("", "residual", "residual", "own change", "", "", "s"), flush=True)
    print()

    t0 = time.time()
    d = None
    for it in range(n_iter):
        core_law = vl.the_accumulated_law(lay)
        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=holder, n_units=n_units,
                                dtheta_deg=dtheta, tip_dia_mm=tip,
                                length_mm=length,
                                **({"base_dia_mm": base}
                                   if base is not None else {}),
                                core_start=_core_start, p_start=_p_start)
        # --- THE SAG's RESIDUAL, BEFORE THE BLEND ---
        s_new_raw = vl.the_sags(lay_new)
        sag_res = max(abs(s_new_raw[j] - holder.sags[j])
                       for j in range(len(s_new_raw)))
        # --- THE HOLDER's OWN UPDATE, AS THE CODE DOES IT ---
        s_new = holder.update(lay_new)
        # --- WHAT THE CODE'S TEST ACTUALLY COMPARES ---
        a = core_law([u.length for u in lay.units],
                     [u.cable_hole_r for u in lay.units])
        b = core_law([u.length for u in lay_new.units],
                     [u.cable_hole_r for u in lay_new.units])
        core_res = max(abs(a[j] - b[j]) for j in range(len(a)))
        # --- THE CODE'S ACTUAL TEST VALUE ---
        d_code = max(core_res, max(abs(s_new[j] - holder.sags[j])
                                   for j in range(len(s_new))))
        # --- THE CORE's OWN CHANGE, WHICH NOTHING TESTS ---
        own = max(abs(lay_new.unit(j).core_r - lay.unit(j).core_r)
                  for j in range(n_units))
        # --- THE SPAN ---
        sp_new = lay_new.units[-1].x_end - lay_new.units[0].x_start
        print("  %4d %12.6f %12.6f %12.6f %12.6f %12.9f %10.1f"
              % (it, sag_res, core_res, own, sp_new, lay_new.p,
                 time.time() - t0), flush=True)

        lay = lay_new
        _w = 0.5
        _new_core = ([lay.unit(j).core_r for j in range(n_units)],
                     [lay.unit(j).mid for j in range(n_units)])
        if _core_start is None:
            _core_start = _new_core
        else:
            _core_start = ([_core_start[0][j]
                            + _w * (_new_core[0][j] - _core_start[0][j])
                            for j in range(n_units)], _new_core[1])
        _p_start = lay.p
        if d_code < 1e-9:
            print()
            print("  *** THE CODE'S TEST FIRED AT ITERATION %d, "
                  "the value %.3e ***" % (it, d_code), flush=True)
            print("  *** THE CORE's OWN CHANGE WAS %.6f mm ***" % own,
                  flush=True)
            print("  *** --- so the test fired while the core was still "
                  "MOVING by %.3f mm, ---" % own, flush=True)
            print("  *** which is %.0fx the test's own tolerance. ***"
                  % (own / 1e-9), flush=True)
            return
        d = d_code

    print()
    print("  *** THE LOOP RAN OUT OF ITS %d ITERATIONS ***" % n_iter,
          flush=True)
    print("  *** the last test value %.3e, the core's own change %.6f mm ***"
          % (d, own), flush=True)


if __name__ == "__main__":
    the_run()
