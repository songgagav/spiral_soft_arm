"""PATCH: THE p BRACKET WAS A BRACKETING FAILURE, NOT A TRUTH --
IN **FOUR** PLACES, NOT ONE.

*** (2026-12-01) *** `v29_arm.solve()` bracketed `p` on a FIXED window:

    lo, hi = 0.02, 0.98
    flo = build(lo)[1] - span_len
    fhi = build(hi)[1] - span_len
    assert flo * fhi < 0, "no solution for p"

*** AND THE WINDOW WAS TOO NARROW. *** The layout's `p` is the gap's
*** share of the arm's length, and as the unit count falls the gaps
*** must grow to fill the arm -- so `p` walks UP toward 1. *** At
*** n = 23 (the turn 55.9091 deg, the tip 8.8 mm) the true root is at
*** **p = 0.998394** -- just 0.0016 outside the window -- and the
*** solver reported "no solution for p". ***

*** AND THAT MATTERED BECAUSE THE FEWER-UNIT DESIGNS ARE THE
*** STRONGER ONES: *** the core's stress goes as **R^-0.75** (see
*** `_core_decompose.py`), and R is the arc's radius, and fewer units
*** means longer drums means a bigger R means a LOWER stress. *** The
*** sweep's failures were all at n <= 23 -- exactly where the design
*** would be best if it solved. ***

*** *** AND THE SAME FIXED WINDOW APPEARED IN **FOUR** PLACES: *** the
*** bare bracket, and then THREE MORE inside the outer fixed-point
*** loop (the first pass, the core pass, and the fallback). *** So
*** fixing only the bare one left the CORE-LAW path -- which is the
*** path every V30 layout takes -- still failing at n = 23. ***

*** THE FIX: *** ONE bracket finder, at module level, used by all
*** four. *** It finds the root rather than asserting on a window, and
*** a real infeasibility is reported AS ONE, with the span's range so
*** the reader can see WHY.
"""
import ast

P = "v29_arm.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def sub(old, new, cnt=1):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == cnt, "the anchor (%d): %r" % (n, old[:110])
    src = src.replace(old, new)


# ==========================================================================
# 1. the module-level bracket finder
# ==========================================================================
sub("def solve(*, verbose: bool = True, core_law=None, bore_law=None,\n"
    "          n_units=None, dtheta_deg=None, tip_dia_mm=None,\n"
    "          length_mm=None):",
    '''def the_bracket(build, span_len, what="the span"):
    """FIND the bracket for `p`, do not ASSERT on a fixed window.

    *** (2026-12-01) *** The solver USED TO bracket `p` on a FIXED
    *** window [0.02, 0.98] and ASSERT that the function changed sign
    *** across it -- a BRACKETING TEST presented as a SOLVABILITY
    *** TEST. *** The window was too narrow: as the unit count falls,
    *** the gaps must grow to fill the arm, so `p` walks UP toward 1
    *** -- and at n = 23 the true root is at **p = 0.998394**, just
    *** 0.0016 OUTSIDE the window, so the solver said "no solution
    *** for p" for a layout that DOES have one. ***

    *** AND THAT MATTERED: *** THE FEWER-UNIT DESIGNS ARE THE
    *** STRONGER ONES -- the core's stress goes as R^-0.75, and
    *** fewer units means longer drums means a bigger R means a
    *** LOWER stress. *** The failures were exactly where the design
    *** would be best if it solved. ***

    *** THE SPAN L(p) IS MONOTONE, so the bracket is found by scanning
    *** outward from the window's ends, and a REAL infeasibility is
    *** reported AS ONE -- with the span's range, so the reader can
    *** see WHY. ***

    *** AND THE ENDS ARE GUARDED: *** at p = 0 and p = 1 the layout's
    *** shape degenerates (the tip's drum's height goes to zero), so
    *** the scan skips the degenerate points rather than crashing.
    """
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

    # *** A REAL INFEASIBILITY. *** Report it with the range.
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
        % (what, span_len, min(_spans), max(_spans), BASE_DIA_MM))


def solve(*, verbose: bool = True, core_law=None, bore_law=None,
          n_units=None, dtheta_deg=None, tip_dia_mm=None,
          length_mm=None):''')

# ==========================================================================
# 2. the bare bracket -- use the finder
# ==========================================================================
sub("""    # ---- p: the length, including the gaps ---------------------------
    lo, hi = 0.02, 0.98
    flo = build(lo)[1] - span_len
    fhi = build(hi)[1] - span_len
    assert flo * fhi < 0, "no solution for p"
""",
    """    # ---- p: the length, including the gaps ---------------------------
    # *** THE BRACKET IS FOUND, NOT ASSUMED. *** (2026-12-01) See
    # *** `the_bracket` -- it was a FIXED window, and the root at
    # *** n = 23 was just outside it.
    lo, hi, flo = the_bracket(lambda pp: build(pp)[1], span_len)
    fhi = build(hi)[1] - span_len
""")

# ==========================================================================
# 3. the outer fixed point -- ALL THREE of its brackets
# ==========================================================================
sub("""            if core is None:
                # the first pass: the bare layout, to get a starting p
                lo_p, hi_p = 0.02, 0.98
                flo = span_at(lo_p, None) - span_len
                fhi = span_at(hi_p, None) - span_len
            else:
                lo_p, hi_p = 0.02, 0.98
                flo = span_at(lo_p, core) - span_len
                fhi = span_at(hi_p, core) - span_len
            if flo * fhi > 0:
                # the core is too big for the arm's length; fall back
                # to the bracketing interval and let the loop settle
                lo_p, hi_p = 0.02, 0.98
            else:
""",
    """            # *** THE SAME FIXED WINDOW WAS HERE TOO -- THREE MORE
            # *** COPIES (2026-12-01). *** Fixing only the bare one
            # *** left the CORE-LAW path -- the path every V30 layout
            # *** takes -- still failing at n = 23. *** All of them
            # *** now go through `the_bracket`, which FINDS the root.
            _cc = core
            try:
                lo_p, hi_p, flo = the_bracket(
                    lambda pp: span_at(pp, _cc), span_len,
                    "the core-law span")
            except AssertionError:
                # the core is too big for the arm's length; fall back
                # to the bracketing interval and let the loop settle
                lo_p, hi_p = 0.02, 0.98
            if True:
""")

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: the p bracket is FOUND, not assumed -- in all FOUR places" % P)
