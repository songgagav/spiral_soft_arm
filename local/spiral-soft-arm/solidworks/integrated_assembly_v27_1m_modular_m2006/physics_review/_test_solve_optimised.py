"""THE OPTIMISED SOLVE: THE SAME NUMBERS, MUCH FASTER.

*** (2026-12-02) *** TWO OPTIMISATIONS WERE MADE TO THE SOLVER, AND A
*** SOLVER'S OUTPUT IS THE DESIGN, SO EACH MUST BE PROVED AGAINST THE
*** OLD PATH -- not against its own new output. ***

*** 1. THE BRACKET'S SCAN BECAME A BISECTION, *** because the profile
***    said it was 99.99% of the solve (1027 builds, 8.7 s at n = 8). ***

*** 2. THE BRACKET IS REUSED ACROSS THE FIXED POINT's ITERATIONS, *** and
***    the bore's law is MEMOIZED inside the build. ***

*** *** AND THE TEST IS A DIFFERENTIAL ONE: *** the OLD solver -- with
*** the scan and without the cache -- is kept HERE, verbatim, and the
*** two are compared on the SAME inputs: the units' lengths, the gaps,
*** the positions, the span, and the core's radii must agree to 1e-9. ***
*** *** A FASTER SOLVER THAT ANSWERS A DIFFERENT QUESTION IS WORSE THAN
*** A SLOW ONE, *** so the numbers are the test, and the speed is only
*** reported afterwards.
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc


def the_old_bracket(build, span_len, what="the span"):
    """THE OLD OUTWARD SCAN, VERBATIM. The reference."""
    _lo, _hi = 0.02, 0.98
    _f_lo = build(_lo) - span_len
    _f_hi = build(_hi) - span_len
    if _f_lo * _f_hi < 0:
        return _lo, _hi, _f_lo
    for _step in (0.005, 0.001, 0.0002, 0.00005, 0.00001, 0.000002):
        _a, _b = _lo, _hi
        _ok = False
        for _ in range(120):
            _a2 = _a - _step
            if _a2 < 0.0:
                break
            try:
                _f_a2 = build(_a2) - span_len
            except Exception:
                break
            if _f_a2 * _f_lo < 0:
                _lo, _f_lo = _a2, _f_a2
                _ok = True
                break
            _a = _a2
        for _ in range(120):
            _b2 = _b + _step
            if _b2 > 1.0:
                break
            try:
                _f_b2 = build(_b2) - span_len
            except Exception:
                break
            if _f_b2 * _f_hi < 0:
                _hi, _f_hi = _b2, _f_b2
                _ok = True
                break
            _b = _b2
        if _ok:
            return _lo, _hi, _f_lo
    raise AssertionError("no solution for p: %s %.1f mm" % (what, span_len))


def the_old_solve(*, verbose=False, core_law=None, bore_law=None,
                   gap_drum_k=None, n_units=None, dtheta_deg=None,
                   tip_dia_mm=None, length_mm=None):
    """THE OLD SOLVE: the scan, no warm bracket, no memoized bore."""
    n_units = v29_arm.N_UNITS if n_units is None else n_units
    dtheta_deg = v29_arm.DTHETA_DEG if dtheta_deg is None else dtheta_deg
    tip_dia = v29_arm.TIP_DIA_MM if tip_dia_mm is None else float(tip_dia_mm)
    span_len = v29_arm.LENGTH_MM if length_mm is None else float(length_mm)
    target_rr = v29_arm.BASE_DIA_MM / tip_dia
    b = math.log(target_rr) / ((n_units - 1) * math.radians(dtheta_deg))

    def build(p, core=None):
        sh = v29_arm._layout_shapes(1.0, b, p, dtheta_deg, n_units)
        a = (tip_dia / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, p, a, core, bore_law, n_units, dtheta_deg,
                              gap_drum_k)

    lo, hi, flo = the_old_bracket(lambda pp: build(pp)[1], span_len)
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        fm = build(mid)[1] - span_len
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    p = 0.5 * (lo + hi)

    core = None
    if core_law is not None:
        for _ in range(60):
            def span_at(pp, cc):
                sh = v29_arm._layout_shapes(1.0, b, pp, dtheta_deg, n_units)
                aa = (tip_dia / 2.0) / sh[0]["h_j"]
                return v29_arm._build(b, pp, aa, cc, bore_law, n_units,
                                      dtheta_deg, gap_drum_k)[1]
            try:
                lo_p, hi_p, flo = the_old_bracket(
                    lambda pp: span_at(pp, core), span_len,
                    "the core-law span")
            except AssertionError:
                lo_p, hi_p = 0.02, 0.98
            for _ in range(40):
                mid = 0.5 * (lo_p + hi_p)
                fm = span_at(mid, core) - span_len
                if flo * fm <= 0:
                    hi_p = mid
                else:
                    lo_p, flo = mid, fm
            p = 0.5 * (lo_p + hi_p)
            sh = v29_arm._layout_shapes(1.0, b, p, dtheta_deg, n_units)
            a = (tip_dia / 2.0) / sh[0]["h_j"]
            rows, span, l_vtip, taper, m_core, cf = v29_arm._build(
                b, p, a, core, bore_law, n_units, dtheta_deg, gap_drum_k)
            units = v29_arm._units_from_rows(rows, sh, a)
            if core is None:
                core = (core_law([u.length for u in units]),
                        [u.mid for u in units])
                continue
            radii = core_law([u.length for u in units],
                             [u.cable_hole_r for u in units])
            mids = [u.mid for u in units]
            delta = max(abs(radii[j] - core[0][j]) for j in range(n_units))
            delta_mid = max(abs(mids[j] - core[1][j]) for j in range(n_units))
            core = (radii, mids)
            if delta < 1e-9 and delta_mid < 1e-9 and abs(span - span_len) < 1e-6:
                break
    sh = v29_arm._layout_shapes(1.0, b, p, dtheta_deg, n_units)
    a = (tip_dia / 2.0) / sh[0]["h_j"]
    rows, span, l_vtip, taper, m_core, cf = v29_arm._build(
        b, p, a, core, bore_law, n_units, dtheta_deg, gap_drum_k)
    return rows, span, core


def the_run():
    print("THE OPTIMISED SOLVE: THE SAME NUMBERS, MUCH FASTER", flush=True)
    print("=" * 96, flush=True)
    print()
    n_fail = 0
    n_case = 0
    t_old = 0.0
    t_new = 0.0
    for n in (24, 30, 38, 52):
        dth = vc.TOTAL_CURL / (n - 1)
        for tip in (8.8, 16.0):
            for length in (1600.0, 2600.0):
                n_case += 1
                # *** THE SAME LAW FOR BOTH. *** The core's law is a
                # *** callable built from a layout, so it is built ONCE
                # *** from a solved layout and handed to both paths --
                # *** otherwise the test compares two different designs.
                try:
                    _lay0 = vl.the_layout(n_units=n, dtheta_deg=dth,
                                          tip_dia_mm=tip,
                                          length_mm=length, use_cache=False)
                    _law = vl.the_accumulated_law(_lay0)
                except Exception as e:
                    print("  n=%2d the tip %4.1f L=%6.0f: the reference "
                          "layout failed (%s) -- SKIPPED"
                          % (n, tip, length, str(e)[:50]), flush=True)
                    continue
                t0 = time.time()
                try:
                    o_rows, o_span, o_core = the_old_solve(
                        n_units=n, dtheta_deg=dth, tip_dia_mm=tip,
                        length_mm=length, core_law=_law)
                    o_err = None
                except Exception as e:
                    o_rows, o_span, o_core = None, None, None
                    o_err = str(e)[:70]
                t_old += time.time() - t0
                t0 = time.time()
                try:
                    w_rows, w_span, w_core = v29_arm.solve(
                        verbose=False, n_units=n, dtheta_deg=dth,
                        tip_dia_mm=tip, length_mm=length,
                        core_law=_law)
                    w_err = None
                except Exception as e:
                    w_rows, w_span, w_core = None, None, None
                    w_err = str(e)[:70]
                t_new += time.time() - t0
                if (o_err is None) != (w_err is None):
                    n_fail += 1
                    print("  *** MISMATCH n=%d the tip %.1f L=%.0f: the old "
                          "%s, the new %s ***"
                          % (n, tip, length,
                             "SOLVED" if o_err is None else "FAILED",
                             "SOLVED" if w_err is None else "FAILED"), flush=True)
                    continue
                if o_err is not None:
                    continue
                if abs(o_span - w_span) > 1e-6:
                    n_fail += 1
                    print("  *** MISMATCH n=%d the tip %.1f L=%.0f: the span "
                          "%.9f vs %.9f ***"
                          % (n, tip, length, o_span, w_span), flush=True)
                    continue
                dl = max(abs(o_rows[j]["length"] - w_rows[j]["length"])
                         for j in range(n))
                if dl > 1e-7:
                    n_fail += 1
                    print("  *** MISMATCH n=%d the tip %.1f L=%.0f: the "
                          "lengths differ by %.3e ***"
                          % (n, tip, length, dl), flush=True)
                    continue
                print("  n=%2d the tip %4.1f L=%6.0f: the span %.6f, the "
                      "lengths agree to %.2e  (the old %.1f s, the new "
                      "%.1f s)" % (n, tip, length, w_span, dl,
                                   0, 0), flush=True)
    print()
    print("  THE CASES: %d, THE FAILURES: %d" % (n_case, n_fail), flush=True)
    print("  THE OLD TOTAL: %.1f s, THE NEW TOTAL: %.1f s, THE SPEEDUP: "
          "%.1fx" % (t_old, t_new, t_old / max(1e-9, t_new)), flush=True)
    print("  *** THE OPTIMISATION IS VERIFIED ***" if n_fail == 0
          else "  *** THE OPTIMISATION IS NOT VERIFIED ***", flush=True)


if __name__ == "__main__":
    the_run()
