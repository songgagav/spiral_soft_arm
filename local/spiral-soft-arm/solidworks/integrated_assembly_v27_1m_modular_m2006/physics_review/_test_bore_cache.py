"""THE CACHE'S KEY, AND THE LAW IT CACHES -- FIXED FOR THE CONTINUOUS LAW.

*** (2026-12-03) *** THE CACHE NOW SERVES A **CONTINUOUS** LAW, *** so it
*** *** CANNOT BE KEYED ON THE UNIT: *** the law is a linear ramp across
*** *** the gap between two units, *** so it is NOT constant on a unit
*** *** any more, *** and a key of the unit would let the first position
*** *** to ask fix the value for every other position in it. *** SEE
*** *** [[the-span-function-has-a-jump-discontinuity]].

*** *** SO THE TEST COMPARES THE CACHE AGAINST **THE LAW THE CACHE
*** *** IMPLEMENTS**, *** and it ADDS THE CHECK THAT MATTERS MOST: *** the
*** *** cache must go stale when the law's inputs move. ***

*** *** AND THE NEGATIVE CONTROL: *** a cache that answers the OLD law
*** *** at every position would pass a comparison against the old law, ***
*** *** so the test also checks that the cache's answer DIFFERS from the
*** *** old law somewhere -- *** which is what proves the cache is
*** *** serving the new one. ***
"""

import sys
import os

sys.path.insert(0, '.')

import v30_layout as vl

n_case = 0
n_fail = 0


def the_check(name, ok, detail=""):
    global n_case, n_fail
    n_case += 1
    if not ok:
        n_fail += 1
    print("  [%s] %s%s" % ("PASS" if ok else "FAIL", name,
                           (" -- " + detail) if detail else ""), flush=True)


def the_run():
    print("THE CACHED BORE's LAW: AGAINST THE LAW ITSELF", flush=True)
    print("=" * 78, flush=True)
    print(flush=True)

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
    # *** THE NODES: *** the law's node list, *** which the holder owns.
    h.nodes = vl.the_bore_nodes(h.radii, h.sags, h.angles, h.spans)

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

    # *** (1) THE CACHE MUST ANSWER THE LAW IT SERVES. ***
    bad = 0
    for x in xs:
        a = vl.the_bore_at_continuous(x, h.nodes)
        b = cached(x)
        if a != b:
            bad += 1
            if bad <= 5:
                print("  *** x = %.9f: the law %.12f, the cache %.12f ***"
                      % (x, a, b), flush=True)
    the_check("the cache answers the law it serves",
              bad == 0, "%d positions, %d DIFFER" % (len(xs), bad))

    # *** (2) THE NEGATIVE CONTROL: *** THE CACHE MUST NOT BE SERVING
    # *** THE OLD LAW. *** A cache that answered the old law would pass
    # *** a comparison against the old law, *** so this is what proves
    # *** the comparison above is not vacuous.
    diff = 0
    for x in xs:
        a = vl.the_bore_at(x, mids, radii, sags, angles, spans)
        b = cached(x)
        if abs(a - b) > 1e-12:
            diff += 1
    the_check("the cache is NOT serving the old law", diff > 0,
              "%d positions differ from the old law" % diff)

    # *** (3) THE CACHE MUST GO STALE WHEN THE LAW MOVES. ***
    h.the_version += 1
    h.sags = [s + 5.0 for s in sags]
    h.nodes = vl.the_bore_nodes(h.radii, h.sags, h.angles, h.spans)
    stale = 0
    for x in mids:
        a = vl.the_bore_at_continuous(x, h.nodes)
        b = cached(x)
        if a != b:
            stale += 1
    the_check("the cache goes stale when the law's inputs move",
              stale == 0, "%d positions, %d STALE" % (len(mids), stale))

    h.the_version += 1
    h.sags = list(sags)
    h.nodes = vl.the_bore_nodes(h.radii, h.sags, h.angles, h.spans)
    fresh = vl.the_bore_law_cached(h)

    # *** (4) THE LAW MUST BE CONSTANT ON THE MATERIAL, *** AND MUST
    # *** RAMP IN THE GAP. *** *** THIS IS THE DESIGN: *** the value
    # *** on a unit own material is that unit own bore EXACTLY, *** so
    # *** nothing that reads the bore at a unit mid changes, *** and the
    # *** ramp happens where there is NO MATERIAL TO CUT. ***
    # *** *** AND THE OLD LAW WAS CONSTANT EVERYWHERE, *** so this check
    # *** is also the NEGATIVE CONTROL FOR THE CONTINUITY CHECK BELOW:
    # *** a law that was constant everywhere would pass (5) vacuously.
    on_material = 0
    in_gap = 0
    for k in range(n):
        a, b = spans[k]
        x0 = a + 0.25 * (b - a)
        x1 = a + 0.75 * (b - a)
        if abs(fresh(x0) - fresh(x1)) > 1e-12:
            on_material += 1
    for k in range(n - 1):
        xb = 0.5 * (spans[k][1] + spans[k + 1][0])
        xa = xb - 0.4 * (spans[k + 1][0] - spans[k][1])
        xc = xb + 0.4 * (spans[k + 1][0] - spans[k][1])
        if abs(fresh(xa) - fresh(xc)) > 1e-12:
            in_gap += 1
    the_check("the law is CONSTANT on a unit's own material",
              on_material == 0,
              "%d of %d units vary" % (on_material, n))
    the_check("the law RAMPS in the gap between two units",
              in_gap == n - 1,
              "%d of %d gaps ramp" % (in_gap, n - 1))

    # *** (5) THE LAW MUST BE CONTINUOUS AT EVERY BOUNDARY. ***
    worst = 0.0
    for k in range(n - 1):
        xb = 0.5 * (spans[k][1] + spans[k + 1][0])
        eps = 1e-7
        worst = max(worst, abs(fresh(xb + eps) - fresh(xb - eps)))
    the_check("the law is continuous at every boundary",
              worst < 1e-6, "the worst step %.9f mm" % worst)

    # *** (6) AND THE OLD LAW MUST NOT BE CONTINUOUS. *** THE
    # *** NEGATIVE CONTROL FOR (5): *** a law that was constant
    # *** everywhere would pass (5) vacuously.
    worst_old = 0.0
    for k in range(n - 1):
        xb = 0.5 * (spans[k][1] + spans[k + 1][0])
        eps = 1e-7
        a = vl.the_bore_at(xb - eps, mids, radii, sags, angles, spans)
        b = vl.the_bore_at(xb + eps, mids, radii, sags, angles, spans)
        worst_old = max(worst_old, abs(b - a))
    the_check("the old law is NOT continuous (the control for (5))",
              worst_old > 1e-3, "the worst step %.9f mm" % worst_old)

    print(flush=True)
    print("  THE CASES: %d, THE FAILURES: %d" % (n_case, n_fail), flush=True)
    if n_fail:
        print("  *** FAILED ***", flush=True)
        return 1
    print("  *** PASSED ***", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
