"""THE CACHED BORE's LAW: AGAINST THE LAW ITSELF.

*** (2026-12-02) *** THE PROFILE SAID `bore_r` WAS CALLED 21.7 MILLION
*** TIMES IN ONE INNER SOLVE, *** and the position-keyed cache caught
*** almost none of them -- the trim solver asks for a slightly different
*** position every time. *** *** BUT THE LAW IS PIECEWISE-CONSTANT PER
*** UNIT, *** so the cache's key is the UNIT. *** THAT IS A CHANGE TO A
*** LAW'S SPEED, NOT TO ITS ANSWER, *** and it needs a test that can
*** fail: *** the cached law must answer EXACTLY as the uncached one,
*** at every position, over a fine grid AND over the real layouts. ***

*** *** AND THE CACHE MUST NOT GO STALE. *** The holder's version is
*** bumped on every update, so the cache is rebuilt when the law's
*** inputs move. *** THIS TEST MOVES THE LAW's INPUTS AND CHECKS THAT
*** THE ANSWER CHANGES WITH THEM -- *** because a cache that kept its
*** answer would be a stale answer, and the whole point of the version
*** is that it cannot. ***

*** SEE [[a-stale-cache-hides-the-fix-it-was-built-by]] AND
*** [[a-check-that-cannot-fail-is-not-a-check]]. ***
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl


def the_run():
    print("THE CACHED BORE's LAW: AGAINST THE LAW ITSELF", flush=True)
    print("=" * 88, flush=True)

    n_fail = 0
    n_case = 0

    # ---- A SYNTHETIC HOLDER ----
    class the_fake_lay:
        pass

    # *** THE HOLDER NEEDS A LAYOUT, *** and building one is slow, so
    # *** the law is exercised on a synthetic holder first: *** one with
    # *** the same SHAPE as the real one -- the mids, the radii, the
    # *** sags, the angles and the spans -- so the law's own code path
    # *** is the one under test.
    n = 12
    mids = [10.0 + 30.0 * k for k in range(n)]
    radii = [2.0 + 0.3 * k for k in range(n)]
    sags = [0.1 * k for k in range(n)]
    angles = [0.01 * k for k in range(n)]
    spans = [(mids[k] - 12.0, mids[k] + 12.0) for k in range(n)]

    class the_fake_holder:
        pass

    h = the_fake_holder()
    h.mids = mids
    h.radii = radii
    h.sags = sags
    h.angles = angles
    h.spans = spans
    h.the_version = 1

    cached = vl.the_bore_law_cached(h)
    xs = []
    for k in range(n):
        a, b = spans[k]
        for t in range(41):
            xs.append(a + (b - a) * t / 40.0)
        xs.append(a - 1e-9)
        xs.append(b + 1e-9)
    xs.append(-100.0)
    xs.append(1000.0)

    bad = 0
    for x in xs:
        a = vl.the_bore_at(x, mids, radii, sags, angles, spans)
        b = cached(x)
        n_case += 1
        if a != b:
            bad += 1
            if bad <= 5:
                print("  *** x = %.9f: the law %.12f, the cache %.12f ***"
                      % (x, a, b), flush=True)
    n_fail += bad
    print("  the synthetic holder: %d positions, %d DIFFER"
          % (len(xs), bad), flush=True)

    # ---- THE CACHE MUST GO STALE WHEN THE LAW MOVES ----
    # *** THIS IS THE TEST THAT MATTERS MOST: *** a cache that kept its
    # *** answer after the law's inputs moved would be a STALE answer,
    # *** and the version counter is what prevents it.
    stale = 0
    h.the_version += 1
    h.sags = [s + 5.0 for s in sags]
    for x in mids:
        a = vl.the_bore_at(x, mids, radii, h.sags, angles, spans)
        b = cached(x)
        n_case += 1
        if a != b:
            stale += 1
    n_fail += stale
    print("  the law's inputs moved: %d positions, %d STALE" % (len(mids),
                                                               stale),
          flush=True)

    # *** AND THE OTHER INPUTS MUST ALSO INVALIDATE IT. ***
    stale2 = 0
    h.the_version += 1
    h.radii = [r + 3.0 for r in radii]
    for x in mids:
        a = vl.the_bore_at(x, mids, h.radii, h.sags, angles, spans)
        b = cached(x)
        n_case += 1
        if a != b:
            stale2 += 1
    n_fail += stale2
    print("  the radii moved: %d positions, %d STALE" % (len(mids), stale2),
          flush=True)

    # ---- THE REAL LAYOUTS ----
    if os.environ.get("THE_REAL_LAYOUTS"):
        for (n_units, tip, base, length) in ((24, 4.5, 55.0, 500.0),
                                             (30, 8.8, 120.0, 800.0)):
            try:
                lay = vl.the_layout(n_units=n_units,
                                    dtheta_deg=1230.0 / (n_units - 1),
                                    tip_dia_mm=tip, length_mm=length,
                                    base_dia_mm=base, use_cache=False)
            except Exception as e:
                print("  n = %d: NO LAYOUT (%s)" % (n_units, str(e)[:60]),
                      flush=True)
                continue
            holder = vl.the_bore_law_holder(lay)
            ca = vl.the_bore_law_cached(holder)
            bad = 0
            npos = 0
            for u in lay.units:
                for t in range(41):
                    x = u.x_start + (u.x_end - u.x_start) * t / 40.0
                    a = vl.the_bore_at(x, holder.mids, holder.radii,
                                       holder.sags, holder.angles,
                                       holder.spans)
                    b = ca(x)
                    npos += 1
                    n_case += 1
                    if a != b:
                        bad += 1
            n_fail += bad
            print("  n = %d: %d positions, %d DIFFER" % (n_units, npos, bad),
                  flush=True)
    else:
        print("  (the real layouts are skipped -- set THE_REAL_LAYOUTS to "
              "build them)", flush=True)

    print()
    print("  THE CASES: %d, THE FAILURES: %d" % (n_case, n_fail), flush=True)
    print("  *** THE CACHE IS THE LAW ***" if n_fail == 0
          else "  *** THE CACHE CHANGED THE LAW ***", flush=True)


if __name__ == "__main__":
    the_run()
