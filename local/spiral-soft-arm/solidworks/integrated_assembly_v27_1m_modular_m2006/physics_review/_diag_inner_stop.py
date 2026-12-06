"""THE INNER POINT's STOP: MEASURED ON THE REAL SOLVER.

*** (2026-12-02) *** THE FIRST MEASUREMENT OF THIS (`_diag_inner_stop.py`)
*** REIMPLEMENTED THE SOLVER BY HAND AND GOT IT WRONG *** -- it ran 60
*** rounds without converging and reported a `p` of 0.925 instead of
*** the solver's answer. *** A HAND-ROLLED COPY OF A SOLVER IS A
*** DIFFERENT SOLVER, *** and it is exactly how a measurement comes to
*** measure something other than the thing. ***

*** *** SO THIS MEASURES THE REAL SOLVER: *** the tolerance is a module
*** constant, `v29_arm.CORE_POINT_TOL`, and this sets it and calls
*** `v29_arm.solve` -- THE SAME CODE PATH THE V30 USES. *** And the
*** answer is compared against the TIGHTEST stop, on the quantities
*** every check in the chain is built on: *** the core's radii, the
*** lengths, the span, and the core's STRESS. ***

*** SEE [[a-check-must-measure-against-the-law-it-verifies]]. ***
"""
import sys
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc

N = 24
TIP = 4.5
BASE = 55.0
LENGTH = 500.0
DTHETA = vc.TOTAL_CURL / (N - 1)


def the_point(stop):
    """the REAL inner solve, at one tolerance."""
    _old = v29_arm.CORE_POINT_TOL
    v29_arm.CORE_POINT_TOL = stop
    try:
        n_build = [0]
        orig = v29_arm._build

        def counted(*a, **k):
            n_build[0] += 1
            return orig(*a, **k)
        v29_arm._build = counted
        try:
            t0 = time.time()
            lay0 = v29_arm.solve(verbose=False, n_units=N,
                                 dtheta_deg=DTHETA, tip_dia_mm=TIP,
                                 length_mm=LENGTH, base_dia_mm=BASE)
            holder = vl.the_bore_law_holder(lay0)
            law = vl.the_accumulated_law(lay0)
            st = ([u.core_r for u in lay0.units], [u.mid for u in lay0.units])
            t1 = time.time()
            lay1 = v29_arm.solve(verbose=False, core_law=law, bore_law=holder,
                                 n_units=N, dtheta_deg=DTHETA,
                                 tip_dia_mm=TIP, length_mm=LENGTH,
                                 base_dia_mm=BASE, core_start=st)
            t2 = time.time()
        finally:
            v29_arm._build = orig
        nn = lay1.unit_count
        L = [u.length for u in lay1.units]
        G = [vl.the_span_gap(lay1, j) for j in range(nn)]
        M = vl.the_accumulated_moments(lay1)
        R, _B = vl.the_core_radii(lay1, L, G, M)
        import math
        sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
        return {"the_radii": R, "the_lengths": L, "the_p": lay1.p,
                "the_span": lay1.units[-1].x_end - lay1.units[0].x_start,
                "the_sig": max(sig), "the_builds": n_build[0],
                "the_t": t2 - t1, "the_t_bare": t1 - t0}
    finally:
        v29_arm.CORE_POINT_TOL = _old


def the_run():
    print("THE INNER POINT's STOP: MEASURED ON THE REAL SOLVER",
          flush=True)
    print("=" * 96, flush=True)
    print("  n = %d, the tip %.1f, the base %.0f, the length %.0f"
          % (N, TIP, BASE, LENGTH), flush=True)
    print()

    rows = []
    for stop in (1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4):
        try:
            r = the_point(stop)
        except Exception as e:
            print("  the stop %.0e: FAILED (%s)" % (stop, str(e)[:70]),
                  flush=True)
            continue
        rows.append((stop, r))
        print("  the stop %.0e: %6d builds, %6.2f s, p = %.12f, "
              "the core %8.4f MPa"
              % (stop, r["the_builds"], r["the_t"], r["the_p"], r["the_sig"]),
              flush=True)

    if not rows:
        return
    ref = rows[0][1]
    print()
    print("  THE ANSWER's MOVEMENT, AGAINST THE 1e-9 STOP", flush=True)
    print("  %-8s %12s %12s %12s %12s %10s"
          % ("the stop", "the radii", "the lengths", "the span",
             "the stress", "the time"), flush=True)
    for stop, r in rows:
        dr = max(abs(a - b) for a, b in zip(ref["the_radii"], r["the_radii"]))
        dl = max(abs(a - b) for a, b in zip(ref["the_lengths"],
                                            r["the_lengths"]))
        ds = abs(ref["the_span"] - r["the_span"])
        dg = abs(ref["the_sig"] - r["the_sig"])
        print("  %-8.0e %12.3e %12.3e %12.3e %12.3e %10.2f"
              % (stop, dr, dl, ds, dg, r["the_t"]), flush=True)
    print()
    print("  *** THE STEP's PRECISION IS 1e-6 mm. ***", flush=True)
    print("  *** SO A MOVEMENT BELOW 1e-6 mm IS INVISIBLE IN THE "
          "ARTEFACT, ***", flush=True)
    print("  *** and a movement in the STRESS below 0.01 MPa is below "
          "the", flush=True)
    print("  *** strength's own 3-figure precision. ***", flush=True)


if __name__ == "__main__":
    the_run()
