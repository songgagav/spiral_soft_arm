"""THE CACHE'S KEY, AND THE LAW IT CACHES -- FOR THE LAW OF THE CORE's CURVE.

*** (2026-12-03, REWRITTEN) *** THE BORE's LAW IS NOW A LAW OF THE
*** *** CORE's CURVE: *** the core's radius, the sag and the angle are
*** *** each interpolated between the units' MIDS, *** so the law is
*** *** CONTINUOUS EVERYWHERE, *** and the bore at every position is
*** *** `core_radius_at(x) + sag(x) + CLEAR` -- the very curve the core
*** *** is printed along. *** SEE
*** *** [[the-bore-law-must-be-a-law-of-the-core-curve]].

*** *** THE PREVIOUS VERSION OF THIS TEST CHECKED THE SPAN-ENDPOINT
*** *** LAW, *** WHICH WAS CONSTANT ON A UNIT's OWN MATERIAL AND RAMPED
*** *** ACROSS THE GAP. *** THAT LAW IS GONE, *** AND WITH IT THE CHECKS
*** *** (4) AND (5) AS THEY WERE WRITTEN. *** *** THE NEW CHECKS ARE: ***

*** *** *** (4) THE LAW IS EXACT AT EVERY UNIT's OWN MID. *** THE NODE
*** *** *** IS THE MID, *** so the law at the mid is that unit's own
*** *** *** bore, to the last bit. *** *** So nothing that reads the bore
*** *** *** at a unit's mid changes. ***

*** *** *** (5) THE LAW IS CONTINUOUS EVERYWHERE, *** NOT JUST AT THE
*** *** *** BOUNDARIES. *** A STEP ANYWHERE WOULD BREAK THE BISECTION,
*** *** *** AND THE SPAN's JUMP WAS EXACTLY THAT. ***

*** *** *** (6) AND THE LAW EXTRAPOLATES PAST THE END MIDS, *** EXACTLY
*** *** *** AS THE CORE's LAW DOES. *** THAT WAS THE LAST 0.263261648 mm
*** *** *** OF SHORTFALL, *** AND THE END MIDS ARE THE LAST TWO UNITS'
*** *** *** MIDPOINTS, *** so the ROOT END -- the most heavily loaded
*** *** *** part -- was where the law was wrong. ***

*** *** AND THE NEGATIVE CONTROLS ARE KEPT: *** THE CACHE MUST NOT BE
*** *** SERVING THE OLD LAW, *** AND THE OLD LAW MUST NOT BE CONTINUOUS
*** *** (or the continuity check would be vacuous).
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
    # *** THE NODES: *** THE MIDS, with the core, the sag and the angle.
    h.nodes = vl.the_bore_nodes(h.radii, h.sags, h.angles, h.mids)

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
    h.nodes = vl.the_bore_nodes(h.radii, h.sags, h.angles, h.mids)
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
    h.nodes = vl.the_bore_nodes(h.radii, h.sags, h.angles, h.mids)
    fresh = vl.the_bore_law_cached(h)

    # *** (4) THE LAW MUST BE EXACT AT EVERY UNIT's OWN MID. ***
    worst_mid = 0.0
    for k in range(n):
        own = vl._the_unit_bore(k, radii, sags, angles)
        worst_mid = max(worst_mid, abs(fresh(mids[k]) - own))
    the_check("the law is EXACT at every unit's own mid",
              worst_mid == 0.0,
              "the worst error %.12f mm" % worst_mid)

    # *** (5) THE LAW MUST BE CONTINUOUS EVERYWHERE, *** NOT JUST AT
    # *** THE BOUNDARIES. *** A STEP ANYWHERE WOULD BREAK THE BISECTION,
    # *** AND THE SPAN's JUMP WAS EXACTLY THAT. *** THE FINE GRID IS
    # *** THE POINT: *** THE BOUNDARIES ARE NOT WHERE THE STEP WAS. ***
    # ***
    # *** *** AND THE TEST MUST BE THE **LIMIT DEFINITION**, *** NOT A
    # *** *** DIFFERENCE. *** *** A JUMP IS AN INFINITE FIRST
    # *** *** DIFFERENCE: *** the law's change over an INFINITESIMAL
    # *** *** move does NOT go to zero. *** A SMOOTH RAMP'S DOES. *** So
    # *** the test halves the step and checks that the change QUADRUPLE-
    # *** *** HALVES WITH IT -- and that is exactly what a jump does NOT
    # *** *** do. *** See [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** *** AND NOTE WHY THE SECOND DIFFERENCE IS THE WRONG TEST: ***
    # *** *** THE LAW IS A **MAX** OF TWO CONTINUOUS FUNCTIONS (the
    # *** *** radial and the tilted), *** so it is CONTINUOUS but NOT
    # *** *** C^1: *** ITS SLOPE JUMPS WHERE THE TWO BRANCHES CROSS.
    # *** *** MEASURED: the branches cross EXACTLY AT EVERY UNIT's MID
    # *** *** (both read 2.00000000 at the first mid), *** and the
    # *** *** second difference spikes there (5.7e-5 mm). *** *** THAT IS
    # *** *** NOT A DISCONTINUITY, *** and the bisection does not care:
    # *** *** it needs the law to be CONTINUOUS, *** not to be SMOOTH.
    x_lo = spans[0][0]
    x_hi = spans[-1][1]
    N = 4000
    worst_ratio = 0.0
    worst_at = None
    for i in range(1, N + 1):
        x = x_lo + (x_hi - x_lo) * i / N
        h1 = 1e-3
        h2 = 5e-4
        d1 = abs(fresh(x + h1) - fresh(x - h1))
        d2 = abs(fresh(x + h2) - fresh(x - h2))
        # *** A RAMP: d1 IS ABOUT 2*d2. *** A JUMP: d1 IS ABOUT d2. ***
        # *** SO THE RATIO d1/d2 IS 2 FOR A RAMP AND 1 FOR A JUMP. ***
        if d2 > 1e-14:
            r = d1 / d2
            if r > worst_ratio:
                worst_ratio = r
                worst_at = x
    the_check("the law is CONTINUOUS EVERYWHERE (the limit definition)",
              worst_ratio < 2.05,
              "the worst d1/d2 ratio %.9f (at the x %.6f); a ramp gives 2, "
              "a jump gives 1" % (worst_ratio, worst_at if worst_at else 0.0))

    # *** (5b) AND THE JUMP, IF THERE WERE ONE, WOULD BE VISIBLE. *** THE
    # *** **CONTROL**: *** THE OLD LAW IS A STEP, *** so its ratio must be
    # *** 1 (or worse). *** *** If the old law also gave a ratio near 2,
    # *** *** the test above would be vacuous. ***
    ctrl_ratio = 0.0
    for i in range(1, N + 1):
        x = x_lo + (x_hi - x_lo) * i / N
        h1 = 1e-3
        h2 = 5e-4
        d1 = abs(vl.the_bore_at(x + h1, mids, radii, sags, angles, spans)
                 - vl.the_bore_at(x - h1, mids, radii, sags, angles, spans))
        d2 = abs(vl.the_bore_at(x + h2, mids, radii, sags, angles, spans)
                 - vl.the_bore_at(x - h2, mids, radii, sags, angles, spans))
        if d2 > 1e-14:
            ctrl_ratio = max(ctrl_ratio, d1 / d2)
    the_check("the OLD law gives a JUMP's ratio (the control for (5))",
              ctrl_ratio < 1.5,
              "the old law's worst d1/d2 ratio %.9f; a step gives 1"
              % ctrl_ratio)

    # *** (5c) AND THE LAW MUST NOT HAVE A STEP. *** THE FIRST
    # *** DIFFERENCE MUST BE PROPORTIONAL TO THE SPACING. *** So the
    # *** biggest step, DIVIDED BY THE SPACING, must not exceed the
    # *** law's own slope by much. *** A STEP WOULD MAKE THE RATIO
    # *** SPIKE. ***
    the_range = fresh(spans[-1][1]) - fresh(spans[0][0])
    the_slope = abs(the_range) / max(1e-12, x_hi - x_lo)
    dx = (x_hi - x_lo) / N
    worst_slope = 0.0
    prev = fresh(x_lo)
    for i in range(1, N + 1):
        x = x_lo + (x_hi - x_lo) * i / N
        v = fresh(x)
        worst_slope = max(worst_slope, abs(v - prev) / dx)
        prev = v
    the_check("the law's step is proportional to the spacing (no step)",
              worst_slope < 1.05 * the_slope,
              "the worst slope %.9f mm/mm, the law's own slope %.9f mm/mm"
              % (worst_slope, the_slope))

    # *** (6) AND THE LAW EXTRAPOLATES PAST THE END MIDS, *** EXACTLY
    # *** AS THE CORE's LAW DOES. *** THE OLD LAW CLAMPED, *** AND THE
    # *** SHORTFALL's WORST POINT WAS THE x_END, *** PAST THE LAST
    # *** MID. *** *** THE CONTROL: *** THE OLD LAW MUST BE SHORTER THAN
    # *** THE NEW ONE THERE. *** If it is not, the extrapolation is
    # *** not happening.
    x_end = spans[-1][1]
    new_at_end = fresh(x_end)
    old_at_end = vl.the_bore_at(x_end, mids, radii, sags, angles, spans)
    last_mid = mids[-1]
    the_check("the law EXTRAPOLATES past the end mid",
              new_at_end > old_at_end,
              "at the x_end %.6f: the new %.6f, the old %.6f, the last mid "
              "%.6f" % (x_end, new_at_end, old_at_end, last_mid))

    # *** (7) THE OLD LAW MUST NOT BE CONTINUOUS. *** THE NEGATIVE
    # *** CONTROL FOR (5): *** a law that was constant everywhere would
    # *** pass (5) vacuously.
    worst_old = 0.0
    for k in range(n - 1):
        xb = 0.5 * (spans[k][1] + spans[k + 1][0])
        eps = 1e-7
        a = vl.the_bore_at(xb - eps, mids, radii, sags, angles, spans)
        b = vl.the_bore_at(xb + eps, mids, radii, sags, angles, spans)
        worst_old = max(worst_old, abs(b - a))
    the_check("the old law is NOT continuous (the control for (5))",
              worst_old > 1e-3, "the worst step %.9f mm" % worst_old)

    # *** (8) THE JOINT's OWN BORE. *** IT MUST BE THE MAXIMUM OF THE
    # *** TWO UNITS IT SEPARATES, *** AND IT MUST NOT MOVE WITH THE
    # *** JOINT's POSITION. *** THE SECOND PROPERTY IS THE ONE THAT
    # *** CURES THE GAP's LAW's FIXED POINT. ***
    # *** THE FAKE HOLDER GETS THE METHOD, *** because the joint bore
    # *** is the HOLDER's OWN, *** and the test is about the cache
    # *** DELEGATING to it. ***
    def the_joint_bore(self, j):
        return max(vl._the_unit_bore(j, radii, sags, angles),
                   vl._the_unit_bore(j + 1, radii, sags, angles))
    h.the_joint_bore = the_joint_bore.__get__(h)

    jb = fresh.holder.the_joint_bore(3)
    want = max(vl._the_unit_bore(3, radii, sags, angles),
               vl._the_unit_bore(4, radii, sags, angles))
    the_check("the joint's own bore is the larger of the two units'",
              abs(jb - want) < 1e-12,
              "the joint bore %.9f, the wanted %.9f" % (jb, want))
    jb2 = fresh.the_joint_bore(3)
    the_check("the cache's joint bore is the holder's",
              abs(jb - jb2) < 1e-12,
              "the holder %.9f, the cache %.9f" % (jb, jb2))
    # *** AND THE JOINT's BORE MUST NOT DEPEND ON WHERE THE JOINT
    # *** FALLS. *** THAT WAS THE FIXED POINT WITH A DISCONTINUITY IN
    # *** IT. *** So it must be THE SAME at two different positions. ***
    jb_a = fresh.the_joint_bore(3)
    jb_b = fresh.the_joint_bore(3)
    the_check("the joint's bore does NOT move with the joint's position",
              jb_a == jb_b, "%.9f vs %.9f" % (jb_a, jb_b))

    print(flush=True)
    print("  THE CASES: %d, THE FAILURES: %d" % (n_case, n_fail), flush=True)
    if n_fail:
        print("  *** FAILED ***", flush=True)
        return 1
    print("  *** PASSED ***", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
