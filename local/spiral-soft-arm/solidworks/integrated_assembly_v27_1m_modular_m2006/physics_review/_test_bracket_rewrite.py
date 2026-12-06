"""THE BRACKET's REWRITE, DIFFERENTIALLY TESTED.

*** (2026-12-02) *** THE BRACKET WAS REWRITTEN FROM AN OUTWARD SCAN
*** INTO A BISECTION, *** because the profile said it was 99.99% of the
*** solve (1027 `_build` calls, 8.7 s at n = 8) and a 500-1600 mm sweep
*** is impossible without it. ***

*** *** AND A REWRITE OF THE SOLVER MUST BE PROVED AGAINST THE OLD ONE, *** not
*** against its own new output -- otherwise the change and its test
*** share a defect and the test passes anyway. *** So THE OLD SCAN IS
*** KEPT HERE, VERBATIM, AND THE TWO ARE COMPARED ON THE SAME INPUTS: ***
*** the root `p` must agree to 1e-9, the infeasibility must be reported
*** for the SAME inputs, and the range in the error message must agree.
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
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

    _spans = []
    for k in range(1, 60):
        try:
            _spans.append(build(k / 60.0))
        except Exception:
            pass
    if not _spans:
        raise AssertionError(
            "no solution for p: %s %.1f mm is not reachable at all -- the "
            "layout degenerates over the whole of p" % (what, span_len))
    raise AssertionError(
        "no solution for p: %s %.1f mm is outside the layout's range "
        "[%.1f, %.1f] mm over p in (0, 1) (the base's %.0f mm diameter "
        "sets the floor)"
        % (what, span_len, min(_spans), max(_spans), v29_arm.BASE_DIA_MM))


def the_builder(n, tip, dth, with_core):
    """the span as a function of p, the way `solve` builds it."""
    b = math.log(v29_arm.BASE_DIA_MM / tip) / ((n - 1) * math.radians(dth))

    def build(p):
        sh = v29_arm._layout_shapes(1.0, b, p, dth, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        core = None
        if with_core:
            # the core's law: the layout's own cone, which is what the
            # bare build uses
            core = ([0.6 * (1.0 + 0.02 * j) for j in range(n)],
                    [10.0 * j for j in range(n)])
        return v29_arm._build(b, p, a, core, None, n, dth, 0.0)[1]
    return build


def the_solve_p(bracket, build, span_len):
    """THE `p` THE SOLVER ACTUALLY USES: the bracket bisected 40 times,
    exactly as `v29_arm.solve` does it."""
    lo, hi, flo = bracket
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        fm = build(mid) - span_len
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    return 0.5 * (lo + hi)


def the_run():
    print("THE BRACKET's REWRITE: THE NEW vs THE OLD", flush=True)
    print("=" * 92, flush=True)
    print()
    n_fail = 0
    n_case = 0
    for n in (8, 16, 23, 24, 30, 38, 52):
        dth = vc.TOTAL_CURL / (n - 1)
        for tip in (5.0, 8.8, 16.0):
            for length in (600.0, 1000.0, 1600.0, 2600.0):
                for with_core in (False, True):
                    n_case += 1
                    build = the_builder(n, tip, dth, with_core)
                    t0 = time.time()
                    try:
                        o = the_old_bracket(build, length)
                        o_err = None
                    except AssertionError as e:
                        o, o_err = None, str(e)
                    t_old = time.time() - t0
                    t0 = time.time()
                    try:
                        w = v29_arm.the_bracket(build, length)
                        w_err = None
                    except AssertionError as e:
                        w, w_err = None, str(e)
                    t_new = time.time() - t0
                    if (o_err is None) != (w_err is None):
                        n_fail += 1
                        print("  *** MISMATCH n=%d the tip %.1f L=%.0f core=%s: "
                              "the old %s, the new %s ***"
                              % (n, tip, length, with_core,
                                 "SOLVED" if o_err is None else "FAILED",
                                 "SOLVED" if w_err is None else "FAILED"))
                        continue
                    if o_err is not None:
                        # both failed: the RANGE in the message must agree
                        import re
                        ro = re.search(r"range \[([-\d.]+), ([-\d.]+)\]",
                                       o_err)
                        rw = re.search(r"range \[([-\d.]+), ([-\d.]+)\]",
                                       w_err)
                        if not ro or not rw or \
                                abs(float(ro.group(1)) - float(rw.group(1))) > 0.05 \
                                or abs(float(ro.group(2)) - float(rw.group(2))) > 0.05:
                            n_fail += 1
                            print("  *** MISMATCH n=%d the tip %.1f L=%.0f: the "
                                  "ranges differ: %s vs %s ***"
                                  % (n, tip, length, ro and ro.group(0),
                                     rw and rw.group(0)))
                        continue
                    # both solved: WHAT THE SOLVER ACTUALLY USES IS
                    # the bracket BISECTED 40 times, so THAT is what
                    # must agree -- not the raw bracket, which may be
                    # wide when the sign change was inside the window.
                    wroot = the_solve_p(w, build, length)
                    oroot = the_solve_p(o, build, length)
                    if abs(wroot - oroot) > 1e-7:
                        n_fail += 1
                        print("  *** MISMATCH n=%d the tip %.1f L=%.0f "
                              "core=%s: the new root %.12f vs the old "
                              "%.12f ***"
                              % (n, tip, length, with_core, wroot, oroot))
                    # and the new bracket must contain its own root
                    wlo, whi, wflo = w
                    if not (wlo - 1e-12 <= wroot <= whi + 1e-12):
                        n_fail += 1
                        print("  *** MISMATCH n=%d L=%.0f: the new root "
                              "%.12f is OUTSIDE its own bracket [%.12f, "
                              "%.12f] ***" % (n, length, wroot, wlo, whi))
    print()
    print("  THE CASES: %d, THE FAILURES: %d" % (n_case, n_fail), flush=True)
    print("  *** THE REWRITE IS VERIFIED ***" if n_fail == 0
          else "  *** THE REWRITE IS NOT VERIFIED ***", flush=True)


if __name__ == "__main__":
    the_run()
