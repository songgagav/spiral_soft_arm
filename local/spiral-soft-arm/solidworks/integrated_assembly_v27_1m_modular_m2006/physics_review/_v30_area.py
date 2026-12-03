"""THE SECTION's TRUE **BOUNDARY** -- THE ORDERED POLYGONS.

*** (2026-12-04) *** THE CAD's CROSS-SECTION, AND THE RADIAL PROFILE WAS
*** *** THE WRONG KIND OF THING. ***

*** *** THE PROJECT's OWN FINDING (*** "the section is a concave triangle,
*** *** not a hexagon" ***) SAYS THE SECTION IS **CONCAVE**, *** AND A
*** *** RADIAL PROFILE `r(theta)` CANNOT REPRESENT A CONCAVE SECTION: *** THE
*** *** SLOTS CUT **THROUGH** TO THE CORE, *** SO `r(theta)` IS **MULTI-
*** *** VALUED** THERE, *** AND THE **BIN** METHOD (*** TAKE THE OUTERMOST
*** *** SAMPLE PER ANGULAR BIN ***) **BRIDGES** THE SLOTS AND LOSES THEM.

*** *** SO THE CAD's SECTION MUST BE THE **TRUE ORDERED POLYGON**, *** AND IT
*** *** IS OBTAINED BY **CUTTING THE PLANE** AND **CHAINING THE SEGMENTS**
*** *** INTO **CLOSED LOOPS**: *** THE OUTER BOUNDARY, *** THE CORE's BORE,
*** *** AND THE **THREE CABLE HOLES**.

*** *** AND THE **NEGATIVE CONTROL** IS THE **VOLUME**: *** INTEGRATING THE
*** *** AREA ALONG A DRUM **MUST** GIVE THE STL's OWN VOLUME, *** WHICH IS
*** *** COMPUTED FROM THE STL's OWN TRIANGLES. *** *** THAT CONTROL IS THE
*** *** ONLY REASON THIS MODULE CAN BE TRUSTED.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
_KEEP = sec.sys.stdout

#: THE VERTEX's MATCHING TOLERANCE (*** mm ***). *** IT MUST BE MUCH SMALLER
#: THAN THE MESH's EDGE LENGTH (*** ~0.3 mm ***) AND MUCH LARGER THAN THE
#: FLOAT's NOISE (*** ~1e-9 mm ***).
TOL = 1e-6


def the_units(tris):
    """THE DRUM's COMPONENTS, IN THE **SAME** ORDER AS `_v30_section.py`.

    *** THE COMPONENT LIST MUST BE **SORTED BY x** AND THE **CORE** (*** THE
    *** LONGEST SPAN ***) MUST BE **REMOVED**, *** EXACTLY AS
    *** `_v30_section.py` DOES IT, *** OR THE **INDEXING** IS WRONG AND
    *** "UNIT 8" IS NOT THE **MEASURED** UNIT 8. ***
    """
    comps = sec.the_components(tris)
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    core = max(spans, key=lambda s: s[1] - s[0])
    return [s for s in spans if s is not core]


def the_slice_segments(tris, comp, x):
    """THE SLICE's SEGMENTS AT x: A LIST OF `(p, q)` POINT PAIRS."""
    segs = []
    for i in comp:
        a, b, c = tris[i]
        cross = []
        for p, q in ((a, b), (b, c), (c, a)):
            pa, pb = p[0] - x, q[0] - x
            if (pa <= 0.0 <= pb) or (pb <= 0.0 <= pa):
                if abs(pb - pa) < 1e-12:
                    continue
                t = pa / (pa - pb)
                cross.append((p[1] + t * (q[1] - p[1]),
                              p[2] + t * (q[2] - p[2])))
        if len(cross) == 2:
            p, q = cross
            if math.hypot(p[0] - q[0], p[1] - q[1]) > 1e-9:
                segs.append((p, q))
    return segs


def the_slice_loops(tris, comp, x):
    """THE SLICE's CLOSED LOOPS AT x.

    *** THE CHAINING USES A **SPATIAL HASH** ON THE VERTEX's ROUNDED
    *** POSITION, *** AND EACH SEGMENT IS USED **ONCE**. *** *** THE
    *** SEGMENT's TWO ENDS SHARE A VERTEX WITH THEIR NEIGHBOURS, *** AND
    *** THE NEIGHBOUR IS FOUND BY THE **HASH**, *** NOT BY A LINEAR SCAN.
    """
    segs = the_slice_segments(tris, comp, x)
    if not segs:
        return []

    # *** THE VERTEX's INDEX, BY A **GRID** OF SIZE TOL. ***
    def cell(p):
        return (int(math.floor(p[0] / TOL)), int(math.floor(p[1] / TOL)))

    grid = {}
    for idx, (p, q) in enumerate(segs):
        for pt in (p, q):
            c = cell(pt)
            grid.setdefault(c, []).append((idx, pt))

    def near(pt):
        c = cell(pt)
        out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                out.extend(grid.get((c[0] + dx, c[1] + dy), ()))
        return out

    used = [False] * len(segs)
    loops = []
    for start in range(len(segs)):
        if used[start]:
            continue
        p0, q0 = segs[start]
        used[start] = True
        loop = [p0]
        nxt = q0
        for _ in range(len(segs) + 10):
            loop.append(nxt)
            if math.hypot(nxt[0] - p0[0], nxt[1] - p0[1]) < TOL:
                break
            # *** THE NEAREST UNUSED SEGMENT's OTHER END *** MUST COINCIDE
            # *** WITH `nxt`. ***
            best = None
            best_d = 1e30
            for idx, pt in near(nxt):
                if used[idx]:
                    continue
                a, b = segs[idx]
                d = min(math.hypot(a[0] - nxt[0], a[1] - nxt[1]),
                        math.hypot(b[0] - nxt[0], b[1] - nxt[1]))
                if d < best_d:
                    best_d = d
                    best = idx
            if best is None or best_d > 10.0 * TOL:
                break
            used[best] = True
            a, b = segs[best]
            if math.hypot(a[0] - nxt[0], a[1] - nxt[1]) <= best_d:
                nxt = b
            else:
                nxt = a
        if len(loop) >= 4:
            loops.append(loop)
    return loops


def the_loop_area(loop):
    """THE LOOP's SIGNED AREA (*** THE SIGN CARRIES THE HOLE ***)."""
    n = len(loop)
    s = 0.0
    for i in range(n):
        y1, z1 = loop[i]
        y2, z2 = loop[(i + 1) % n]
        s += y1 * z2 - y2 * z1
    return s / 2.0


def the_loop_stats(loop):
    n = len(loop)
    a = the_loop_area(loop)
    cy = sum(p[0] for p in loop) / n
    cz = sum(p[1] for p in loop) / n
    rr = [math.hypot(p[0] - cy, p[1] - cz) for p in loop]
    return {"the_area": abs(a), "the_cy": cy, "the_cz": cz,
            "the_r_min": min(rr), "the_r_max": max(rr),
            "the_n": n, "the_ccw": a > 0.0}


def the_section_area(tris, comp, x):
    """THE SECTION's NET AREA AT x (*** THE OUTER BOUNDARY **MINUS** THE
    *** HOLES ***)."""
    return abs(sum(the_loop_area(l)
                    for l in the_slice_loops(tris, comp, x)))


def the_volume(tris, comp):
    s = 0.0
    for i in comp:
        a, b, c = tris[i]
        s += (a[0] * (b[1] * c[2] - b[2] * c[1])
              - a[1] * (b[0] * c[2] - b[2] * c[0])
              + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return abs(s)


def the_bounds(tris, comp):
    xs = []
    for i in comp:
        for p in tris[i]:
            xs.append(p[0])
    return min(xs), max(xs)


def main():
    tris = sec.read_stl(sec.STL)
    units = the_units(tris)

    print("=== THE SECTION's AREA, AND THE VOLUME's NEGATIVE CONTROL ===")
    print()
    print("  *** THE CORE IS THE CONTROL'S OWN ANALOGUE: *** IT IS A **CONE**,")
    print("  *** AND ITS AREA IS `pi*r^2`, *** SO THE METHOD IS TESTED WHERE")
    print("  *** THE ANSWER IS KNOWN. ***")
    print()
    print("  %-6s %-9s %-11s %-11s %-9s"
          % ("comp", "the x", "the area's", "pi*r^2", "the ratio"))
    core = [c for c in sec.the_components(tris)]
    spans = []
    for c in core:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    corec = max(spans, key=lambda s: s[1] - s[0])[2]
    ok = True
    for k in range(5):
        lo, hi = the_bounds(tris, corec)
        x = lo + (hi - lo) * (0.15 + 0.17 * k)
        a = the_section_area(tris, corec, x)
        r = 0.005665737000656772 * x + 2.6743077014769407
        ex = math.pi * r * r
        print("  %-6s %-9.3f %-11.4f %-11.4f %-9.4f"
              % ("core", x, a, ex, a / ex))
        if abs(a / ex - 1.0) > 0.05:
            ok = False
    print()
    print("  the core's control %s" % ("PASSES" if ok else "FAILS"))
    print()
    print("=== AND THE DRUM's OWN VOLUME ===")
    print()
    print("  %-6s %-9s %-12s %-12s %-9s"
          % ("unit", "the L", "the area's", "the STL's", "the ratio"))
    for ui in (0, 4, 8, 12, 17):
        comp = units[ui][2]
        lo, hi = the_bounds(tris, comp)
        L = hi - lo
        n = 40
        areas = []
        for k in range(n + 1):
            f = 0.02 + 0.96 * k / n
            areas.append(the_section_area(tris, comp, lo + f * L))
        # *** THE **INTEGRAL**, NOT THE MEAN TIMES L: *** THE AREA IS **NOT**
        # *** CONSTANT ALONG THE DRUM (*** THE BARREL TAPERS ***), *** AND
        # *** THE MEAN TIMES L OVER-ESTIMATES THE AREA UNDER A CONCAVE
        # *** PROFILE. *** *** (THIS WAS A **3 %** ERROR AT THE ROOT AND A
        # *** **20 %** ERROR AT THE TIP.)
        tot = 0.0
        for k in range(n):
            tot += 0.5 * (areas[k] + areas[k + 1]) * (L / n)
        v = the_volume(tris, comp)
        r = tot / v
        if abs(r - 1.0) > 0.10:
            ok = False
        print("  %-6d %-9.4f %-12.2f %-12.2f %-9.4f"
              % (ui, L, tot, v, r))
    print()
    print("  the control %s" % ("PASSES" if ok else "FAILS"))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
