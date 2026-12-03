"""THE UNIT's LOOKUP: THE BISECTION AGAINST THE SCAN IT REPLACED.

*** (2026-12-02) *** `v30_layout.the_unit_at` FOUND THE UNIT THAT OWNS
*** THE MATERIAL BY A LINEAR SCAN OVER THE SPANS. *** AND THE PROFILE
*** SAID IT WAS THE BOTTLENECK: *** 8.7 MILLION calls, each walking the
*** units, 15.5 s of a 37 s solve. *** THE SPANS ARE SORTED AND
*** OVERLAPPING-FREE, *** so the owner is the last unit whose `x_start`
*** is at or before `x` -- a BISECTION. ***

*** *** AND A CHANGE TO A LAW NEEDS A TEST THAT CAN FAIL. *** The old
*** scan is kept here VERBATIM, and the two are compared over a fine
*** grid of positions -- inside the units, inside the gaps, at the
*** boundaries, and outside the arm entirely. *** The gap's law ("a
*** position in a gap goes to the NEARER unit") is the subtle part, so
*** the grid includes every gap's midpoint and both of its ends. ***

*** SEE [[a-check-that-cannot-fail-is-not-a-check]] AND
*** [[a-check-must-measure-against-the-law-it-verifies]]. ***
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl


def the_old_scan(x, mids, spans):
    """THE SCAN, VERBATIM. The law the bisection replaces."""
    n = len(mids)
    if spans:
        for i in range(n):
            x0, x1 = spans[i]
            if x0 <= x <= x1:
                return i
        best = 0
        best_d = None
        for i in range(n):
            x0, x1 = spans[i]
            if x < x0:
                d = x0 - x
            elif x > x1:
                d = x - x1
            else:
                d = 0.0
            if best_d is None or d < best_d:
                best_d = d
                best = i
        return best
    if x <= mids[0]:
        return 0
    if x >= mids[-1]:
        return n - 1
    for i in range(1, n):
        if x <= mids[i]:
            return i
    return n - 1


def the_grid(mids, spans):
    """every position worth testing: the units, the gaps, the ends."""
    xs = set()
    for x0, x1 in spans:
        for k in range(21):
            xs.add(x0 + (x1 - x0) * k / 20.0)
        xs.add(x0)
        xs.add(x1)
        xs.add(x0 - 1e-9)
        xs.add(x1 + 1e-9)
    # the gaps, and their midpoints
    for i in range(len(spans) - 1):
        g0 = spans[i][1]
        g1 = spans[i + 1][0]
        for k in range(21):
            xs.add(g0 + (g1 - g0) * k / 20.0)
    # outside the arm
    xs.add(spans[0][0] - 100.0)
    xs.add(spans[-1][1] + 100.0)
    xs.add(-1e6)
    xs.add(1e6)
    return sorted(xs)


def the_run():
    print("THE UNIT's LOOKUP: THE BISECTION AGAINST THE SCAN", flush=True)
    print("=" * 88, flush=True)

    n_fail = 0
    n_case = 0

    # ---- THE REAL LAYOUTS ----
    # *** THE LAYOUTS ARE OPTIONAL AND THEY ARE SLOW. *** Each one is a
    # *** full fixed point -- about 40 s -- and the law does not need
    # *** them: *** it needs a SET OF SPANS. *** So the real layouts are
    # *** built only if the environment asks for them, and the law is
    # *** tested on the synthetic spans first -- which is where the
    # *** interesting cases are anyway, because the synthetic ones can
    # *** have gaps of every size and units of every length.
    if os.environ.get("THE_REAL_LAYOUTS"):
        for (n_units, tip, base, length) in ((24, 4.5, 55.0, 500.0),
                                             (30, 8.8, 120.0, 800.0),
                                             (42, 8.8, 120.0, 1000.0),
                                             (24, 3.5, 40.0, 600.0)):
            try:
                lay = vl.the_layout(n_units=n_units,
                                    dtheta_deg=1230.0 / (n_units - 1),
                                    tip_dia_mm=tip, length_mm=length,
                                    base_dia_mm=base, use_cache=False)
            except Exception as e:
                print("  n = %d, the tip %.1f, the base %.0f, the length "
                      "%.0f: NO LAYOUT (%s)"
                      % (n_units, tip, base, length, str(e)[:60]), flush=True)
                continue
            mids = [u.mid for u in lay.units]
            spans = [(u.x_start, u.x_end) for u in lay.units]
            xs = the_grid(mids, spans)
            bad = 0
            for x in xs:
                a = the_old_scan(x, mids, spans)
                b = vl.the_unit_at(x, mids, spans)
                n_case += 1
                if a != b:
                    bad += 1
                    if bad <= 5:
                        print("  *** x = %.9f: the scan says %d, the "
                              "bisection says %d ***" % (x, a, b), flush=True)
            n_fail += bad
            print("  n = %d, the tip %.1f, the base %.0f, the length %.0f: "
                  "%d positions, %d DIFFER"
                  % (n_units, tip, base, length, len(xs), bad), flush=True)
    else:
        print("  (the real layouts are skipped -- set THE_REAL_LAYOUTS to "
              "build them)", flush=True)

    # ---- A RANDOM LAYOUT, WITH THE SPANS PERTURBED ----
    # *** THE SPANS MUST BE SORTED AND NON-OVERLAPPING. *** If they are
    # not, the bisection is wrong and the law is undefined -- so this
    # case checks the bisection against the scan on a RANDOM but LEGAL
    # layout, where the units are not evenly spaced.
    import random
    random.seed(20261202)
    n_rand = 0
    for trial in range(400):
        nn = random.randint(1, 80)
        mids = []
        spans = []
        x = 0.0
        for k in range(nn):
            ln = random.uniform(0.01, 60.0)
            spans.append((x, x + ln))
            mids.append(x + ln / 2.0)
            # the gap: sometimes zero, sometimes large
            x += ln + random.choice([0.0, 0.0, random.uniform(0.0, 0.5),
                                     random.uniform(0.0, 30.0)])
        for xx in the_grid(mids, spans):
            a = the_old_scan(xx, mids, spans)
            b = vl.the_unit_at(xx, mids, spans)
            n_case += 1
            n_rand += 1
            if a != b:
                n_fail += 1
                if n_fail <= 8:
                    print("  *** the trial %d: x = %.9f, the scan %d, the "
                          "bisection %d ***" % (trial, xx, a, b), flush=True)
    print("  the random layouts: 400 trials, %d positions" % n_rand,
          flush=True)

    # ---- THE FALLBACK, WITH NO SPANS ----
    mids = [10.0, 30.0, 60.0, 100.0]
    bad = 0
    for k in range(-50, 151):
        x = float(k)
        a = the_old_scan(x, mids, None)
        b = vl.the_unit_at(x, mids, None)
        n_case += 1
        if a != b:
            bad += 1
    n_fail += bad
    print("  the fallback (no spans): 201 positions, %d DIFFER" % bad,
          flush=True)

    print()
    print("  THE CASES: %d, THE FAILURES: %d" % (n_case, n_fail), flush=True)
    print("  *** THE BISECTION IS THE LAW ***" if n_fail == 0
          else "  *** THE BISECTION CHANGED THE LAW ***", flush=True)


if __name__ == "__main__":
    the_run()
