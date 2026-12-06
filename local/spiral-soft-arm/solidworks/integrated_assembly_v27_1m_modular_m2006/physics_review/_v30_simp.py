"""THE SECTION's POLYGON, **SIMPLIFIED** WITHOUT LOSING ITS AREA.

*** (2026-12-04) *** THE CAD's SECTION IS THE **TRUE BOUNDARY** (*** 460
*** *** POINTS ***), *** BUT A **LOFT** OF **25** STATIONS OF **460**-POINT
*** *** WIRES OVER **32** DRUMS IS **TOO SLOW** FOR OCCT, *** AND THE
*** *** SIMPLIFICATION MUST BE **VERIFIED**, *** NOT ASSUMED.

*** *** SO THE SIMPLIFICATION IS THE **DOUGLAS-PEUECKER** ALGORITHM (*** THE
*** *** LONGEST PERPENDICULAR SEGMENT IS **KEPT** ***), *** AND THE **CONTROL**
*** *** IS THE **AREA**: *** THE SIMPLIFIED POLYGON's AREA MUST MATCH THE
*** *** TRUE ONE TO **0.1 %**, *** AND THE **FINE** AREA IS THE **LOSS** OF
*** *** THE **CONVEX** BAYS, *** WHICH THE TRUE BOUNDARY HAS AND WHICH ARE
*** *** THE **SLOTS**.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_poly as po
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_simp.json"


def the_perp(px, py, ax, ay, bx, by):
    """THE PERPENDICULAR DISTANCE FROM (px, py) TO THE SEGMENT a-b."""
    dx = bx - ax
    dy = by - ay
    d2 = dx * dx + dy * dy
    if d2 < 1e-18:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / d2
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def the_douglas_peucker(pts, eps):
    """THE SIMPLIFIED POLYGON (*** THE CLOSING EDGE IS **KEPT** ***)."""
    n = len(pts)
    if n < 4:
        return list(pts)
    keep = [False] * n

    def rec(lo, hi):
        keep[lo] = True
        keep[hi] = True
        if hi <= lo + 1:
            return
        ax, ay = pts[lo]
        bx, by = pts[hi]
        worst = -1.0
        wi = -1
        for i in range(lo + 1, hi):
            d = the_perp(pts[i][0], pts[i][1], ax, ay, bx, by)
            if d > worst:
                worst = d
                wi = i
        if worst > eps and wi > 0:
            rec(lo, wi)
            rec(wi, hi)

    rec(0, n - 1)
    # *** THE **CLOSING** EDGE (*** FROM THE LAST POINT BACK TO THE FIRST
    # *** ***) MUST ALSO BE **SUBDIVIDED**, *** OR THE **SLOTS** (*** WHICH
    # *** STRADDLE THE **ANGLE 0** ***) ARE **BRIDGED** *** AND THE AREA IS
    # *** **WRONG** ***. *** *** AND THE ANGLE-0 SLOT IS EXACTLY WHERE THE
    # *** *** LOOP'S FIRST POINT IS.
    ax, ay = pts[-1]
    bx, by = pts[0]
    worst = -1.0
    wi = -1
    for i in range(n):
        d = the_perp(pts[i][0], pts[i][1], ax, ay, bx, by)
        if d > worst:
            worst = d
            wi = i
    if worst > eps and wi > 0:
        keep[wi] = True
    return [pts[i] for i in range(n) if keep[i]]


def the_simplify(pts, eps):
    """THE SIMPLIFIED POLYGON, WITH THE **CLOSING EDGE** HANDLED."""
    n = len(pts)
    # *** SPLIT THE POLYGON AT THE POINT **OPPOSITE** THE CLOSING EDGE, ***
    # *** SO THE CLOSING EDGE'S SUBDIVISION IS ORDINARY. ***
    # *** (THE SIMPLEST CORRECT WAY: *** RUN THE ALGORITHM ON THE **OPEN**
    # *** CHAIN *** AND THEN ADD THE **WORST** POINT ON THE CLOSING EDGE,
    # *** AND RE-RUN UNTIL IT STOPS MOVING.)
    keep = [False] * n

    def rec(lo, hi):
        keep[lo] = True
        keep[hi] = True
        if hi <= lo + 1:
            return
        ax, ay = pts[lo]
        bx, by = pts[hi]
        worst = -1.0
        wi = -1
        for i in range(lo + 1, hi):
            d = the_perp(pts[i][0], pts[i][1], ax, ay, bx, by)
            if d > worst:
                worst = d
                wi = i
        if worst > eps and wi > 0:
            rec(lo, wi)
            rec(wi, hi)

    rec(0, n - 1)
    for _ in range(8):
        ax, ay = pts[-1]
        bx, by = pts[0]
        worst = -1.0
        wi = -1
        for i in range(n):
            if keep[i]:
                continue
            d = the_perp(pts[i][0], pts[i][1], ax, ay, bx, by)
            if d > worst:
                worst = d
                wi = i
        if worst <= eps or wi < 0:
            break
        keep[wi] = True
    return [pts[i] for i in range(n) if keep[i]]


def main():
    with open(HERE / "_v30_selfsim.json", encoding="utf-8") as fh:
        d = json.load(fh)
    ref = d["the_reference"]
    ay, az = ref["the_axis"]
    outer = [(p[0] - ay, p[1] - az) for p in ref["the_outer"]]
    true_area = abs(po.the_polygon_area(outer))

    print("=== THE POLYGON's SIMPLIFICATION, AND THE AREA's CONTROL ===")
    print()
    print("  the true boundary: %d points, the area %.4f mm2"
          % (len(outer), true_area))
    print()
    print("  %-9s %-9s %-11s %-11s %-9s"
          % ("the eps", "the points", "the area", "the error", "the time"))
    best = None
    for eps in (0.01, 0.02, 0.05, 0.10, 0.20):
        simp = the_simplify(outer, eps)
        a = abs(po.the_polygon_area(simp))
        err = abs(a - true_area) / true_area
        print("  %-9.3f %-9d %-11.4f %-11.5f %-9s"
              % (eps, len(simp), a, err,
                 "OK" if err < 0.001 else "TOO BIG"))
        if err < 0.001 and (best is None or len(simp) < best[1]):
            best = (eps, len(simp), simp, a)
    print()

    if best is None:
        print("  *** NO EPSILON MEETS THE 0.1 % CONTROL. ***")
        return 1

    eps, n, simp, a = best
    print("  the chosen: the eps %.3f, %d points, the area %.4f "
          "(the error %.5f)" % (eps, n, a, abs(a - true_area) / true_area))
    print()
    print("  *** AND THE **HOLES** ARE SIMPLIFIED TOO. ***")

    # *** THE HOLES ***. *** THEY GET A **TIGHTER** EPSILON (*** 0.01 ***),
    # *** BECAUSE A HOLE'S AREA **IS** THE CABLE's CHANNEL, *** AND THE
    # *** 6-8 % LOSS AT THE OUTER's EPSILON WAS **NOT** ACCEPTABLE: *** THE
    # *** CABLE's CROSS-SECTION IS WHAT CARRIES THE LOAD.
    holes = []
    for h in ref["the_holes"]:
        hp = [(p[0] - ay, p[1] - az) for p in h]
        hs = the_simplify(hp, 0.01)
        holes.append({"the_pts": hs, "the_area": abs(po.the_polygon_area(hs)),
                      "the_true_area": abs(po.the_polygon_area(hp))})
        print("    the hole: %d -> %d points, the area %.4f -> %.4f "
              "(the error %.5f)"
              % (len(hp), len(hs), abs(po.the_polygon_area(hp)),
                 abs(po.the_polygon_area(hs)),
                 abs(abs(po.the_polygon_area(hs))
                     - abs(po.the_polygon_area(hp)))
                 / abs(po.the_polygon_area(hp))))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the simplified outer's area matches the true one",
        "within 0.1 %",
        "%.5f" % (abs(a - true_area) / true_area),
        None, None),
    ck.the_measured(
        "the simplification is worth it",
        "under 120 points",
        "%d points" % n,
        120.0, 'lt'),
],
        "the_eps": eps,
        "the_outer": [[p[0], p[1]] for p in simp],
        "the_holes": [{"the_pts": [[p[0], p[1]] for p in h["the_pts"]],
                       "the_area": h["the_area"]}
                      for h in holes],
        "the_r_out": ref["the_r_out"], "the_r_in": ref["the_r_in"],
        "the_axis": ref["the_axis"],
        "the_area": a, "the_true_area": true_area,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
