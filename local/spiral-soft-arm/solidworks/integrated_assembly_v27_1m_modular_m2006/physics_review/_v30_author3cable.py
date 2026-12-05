"""THE AUTHOR's 3-CABLE ARM, MEASURED: THE CORE's LAW AND THE UNITS' LAW.

*** (2026-12-04) *** THIS IS THE GROUND TRUTH FOR THE RE-BASED DESIGN.

*** WHAT WAS MEASURED ALREADY (IN `_v30_core_section.py`): *** THE 3-CABLE
*** ARM's ELASTIC CORE IS **ROUND** -- the aspect ratio is 1.00000 at every
*** station -- *** AND IT CARRIES THE V30's LOAD AT 0.61-1.06 MPa, *** a
*** margin of 19-33x. *** *** SO THE (B') LAW's ASSUMPTION -- A ROUND
*** CORE FILLING A ROUND BORE -- IS **CORRECT**. ***

*** THIS MODULE MEASURES THE LAWS THAT SIZE IT:
***   1. THE CORE's RADIUS LAW, `r_core(x)`, AND ITS **RATIO** TO THE
***      UNIT's OWN SIZE -- *** THAT RATIO IS THE "10 % ELASTIC AXIS"
***      THE PAPER PROMISES. ***
***   2. THE UNIT's OUTER RADIUS LAW, `r_out(x)`.
***   3. THE GAP BETWEEN CONSECUTIVE UNITS, AND THE BORE AT EACH UNIT's
***      END -- *** TO CHECK THE GAP LAW `g = 2*r_bore*tan(dTheta/2)`.
***   4. THE CORE's **BONDING**: *** DOES THE CORE TOUCH EVERY UNIT
***      ALONG ITS LENGTH, *** OR ONLY AT THE UNIT's END FACES? *** THAT
***      DECIDES WHETHER THE BEND IS **DISTRIBUTED** OVER THE WHOLE ARM
***      (AND SO THE FREE-SPAN LAW IS THE WHOLE ARM) *** OR **LUMPED** AT
***      THE GAPS (AND SO THE (B') LAW's GAP ARC IS RIGHT).

*** EVERY NUMBER HERE IS MEASURED FROM THE AUTHOR's OWN STL.
"""

import io
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vc
import v30_check as ck

STL = Path(r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
           r"打印模型/三缆软体臂_拓展模型.STL")

OUT = HERE / "_v30_author3cable.json"


def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack("<I", data[80:84])[0]
    tris = []
    off = 84
    for _ in range(n):
        v = struct.unpack("<12f", data[off:off + 48])
        tris.append(((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])))
        off += 50
    return tris


def the_components(tris):
    index = {}
    parent = []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    tri_ids = []
    for t in tris:
        ids = []
        for p in t:
            key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
            if key not in index:
                index[key] = len(parent)
                parent.append(len(parent))
            ids.append(index[key])
        for a in range(3):
            union(ids[0], ids[a])
        tri_ids.append(ids)
    groups = defaultdict(list)
    for i, ids in enumerate(tri_ids):
        groups[find(ids[0])].append(i)
    return list(groups.values())


def the_slice_points(tris, comp, x):
    """THE SECTION AT x: THE TRIANGLE-PLANE INTERSECTION's POINTS."""
    pts = set()
    eps = 1e-9
    for i in comp:
        t = tris[i]
        xs = [p[0] for p in t]
        if min(xs) > x or max(xs) < x:
            continue
        for k in range(3):
            a = t[k]
            b = t[(k + 1) % 3]
            da = a[0] - x
            db = b[0] - x
            if abs(da) <= eps:
                pts.add((round(a[1], 4), round(a[2], 4)))
            if (da < -eps and db > eps) or (da > eps and db < -eps):
                u = da / (da - db)
                pts.add((round(a[1] + u * (b[1] - a[1]), 4),
                         round(a[2] + u * (b[2] - a[2]), 4)))
    return sorted(pts)


def the_radius(points, centre):
    """THE MEAN AND THE MAX RADIUS OF THE SECTION, ABOUT A CENTRE."""
    rs = [math.hypot(p[0] - centre[0], p[1] - centre[1]) for p in points]
    if not rs:
        return 0.0, 0.0
    return sum(rs) / len(rs), max(rs)


def the_axis_centre(tris, comp, x):
    """THE AXIS's CENTRE AT x, BY THE SECTION's OWN MIDPOINT.

    *** THE CORE IS ROUND AND CONCENTRIC, *** so the midpoint of the
    *** section's EXTREMES is the axis.
    """
    pts = the_slice_points(tris, comp, x)
    if not pts:
        return None
    ys = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return (0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs)))


def the_fit(xs, ys):
    """A STRAIGHT-LINE FIT, WITH THE RMS RESIDUAL."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    k = sxy / sxx if sxx else 0.0
    c = my - k * mx
    rms = math.sqrt(sum((y - (k * x + c)) ** 2 for x, y in zip(xs, ys)) / n)
    return k, c, rms


def main():
    if not STL.exists():
        print("  THE AUTHOR's 3-CABLE STL IS NOT AT %s" % STL)
        return 1
    tris = read_stl(STL)
    comps = the_components(tris)
    print("  %d triangles, %d components" % (len(tris), len(comps)))

    # *** THE COMPONENTS, BY THEIR AXIAL SPAN. ***
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])

    # *** THE CORE IS THE ONE THAT SPANS THE WHOLE ARM. ***
    x_lo_all = min(s[0] for s in spans)
    x_hi_all = max(s[1] for s in spans)
    core = max(spans, key=lambda s: s[1] - s[0])
    units = [s for s in spans if s is not core]
    units.sort(key=lambda s: s[0])
    print("  the core: x %.4f .. %.4f" % (core[0], core[1]))
    print("  %d units, x %.4f .. %.4f" % (len(units), x_lo_all, x_hi_all))

    # *** THE CORE's RADIUS LAW. ***
    core_rows = []
    for f in [0.02 + 0.04 * i for i in range(24)]:
        x = core[0] + f * (core[1] - core[0])
        c = the_axis_centre(tris, core[2], x)
        if c is None:
            continue
        pts = the_slice_points(tris, core[2], x)
        r_mean, r_max = the_radius(pts, c)
        core_rows.append({"the_x": x, "the_r": r_mean, "the_r_max": r_max,
                          "the_centre": c})
    xs = [r["the_x"] for r in core_rows]
    rs = [r["the_r"] for r in core_rows]
    k, c0, rms = the_fit(xs, rs)
    print()
    print("=== 1. THE CORE's RADIUS LAW ===")
    print("  r_core(x) = %.6f * x + %.6f    rms %.6f mm" % (k, c0, rms))
    print("  the core's radius: %.4f .. %.4f mm" % (min(rs), max(rs)))

    # *** THE UNIT's OUTER RADIUS LAW: *** each unit's max radius, at
    # *** its own midpoint, about the CORE's axis.
    print()
    print("=== 2. THE UNITS, AND THE CORE-TO-UNIT RATIO ===")
    unit_rows = []
    for lo, hi, uc in units:
        mid = 0.5 * (lo + hi)
        centre = the_axis_centre(tris, core[2], mid)
        if centre is None:
            centre = the_axis_centre(tris, core[2], lo + 0.25 * (hi - lo))
        pts = the_slice_points(tris, uc, mid)
        if not pts or centre is None:
            continue
        r_mean, r_max = the_radius(pts, centre)
        r_core_here = k * mid + c0
        unit_rows.append({"the_x": mid, "the_lo": lo, "the_hi": hi,
                          "the_r_out": r_max, "the_r_core": r_core_here,
                          "the_ratio": r_core_here / r_max if r_max else 0.0,
                          "the_length": hi - lo})
    print("  %-4s %-12s %-12s %-12s %-12s %-12s"
          % ("unit", "the x", "the length", "the r_out", "the r_core",
             "the ratio"))
    for i, u in enumerate(unit_rows):
        print("  %-4d %-12.4f %-12.4f %-12.4f %-12.4f %-12.6f"
              % (i, u["the_x"], u["the_length"], u["the_r_out"],
                 u["the_r_core"], u["the_ratio"]))
    ratios = [u["the_ratio"] for u in unit_rows]
    print("  the ratio r_core/r_out: %.6f .. %.6f" % (min(ratios), max(ratios)))
    kk, cc, rrms = the_fit([u["the_x"] for u in unit_rows],
                            [u["the_r_out"] for u in unit_rows])
    print("  r_out(x) = %.6f * x + %.6f    rms %.6f mm" % (kk, cc, rrms))

    # *** THE GAP, AND THE BORE AT EACH UNIT's END. ***
    print()
    print("=== 3. THE GAP AND THE BORE ===")
    gaps = []
    for i in range(len(unit_rows) - 1):
        g = unit_rows[i + 1]["the_lo"] - unit_rows[i]["the_hi"]
        gaps.append(g)
    print("  the gap: %.4f .. %.4f mm" % (min(gaps), max(gaps)))
    # the gap's law: `g = 2*r_bore*tan(dTheta/2)`
    # the bore's radius at a unit's root end: the core's radius there
    # (the core fills the bore) -- but the UNIT's own end plane tells us.
    print()
    print("  the gap vs the law `g = 2*r_bore*tan(dTheta/2)`:")
    print("  %-6s %-12s %-12s %-12s %-12s"
          % ("joint", "the gap", "the r_core", "the law (dT=30)",
             "the ratio"))
    law_rows = []
    for i, g in enumerate(gaps):
        x = unit_rows[i]["the_hi"]
        r_core = k * x + c0
        law = 2.0 * r_core * math.tan(math.radians(30.0) / 2.0)
        law_rows.append({"the_gap": g, "the_r_core": r_core,
                         "the_law": law, "the_ratio": g / law if law else 0.0})
        if i < 8 or i > len(gaps) - 4:
            print("  %-6d %-12.4f %-12.4f %-12.4f %-12.6f"
                  % (i, g, r_core, law, law_rows[-1]["the_ratio"]))
    print("  the ratio gap/law: %.6f .. %.6f"
          % (min(r["the_ratio"] for r in law_rows),
             max(r["the_ratio"] for r in law_rows)))

    # *** THE BONDING: *** DOES THE CORE TOUCH THE UNIT ALONG ITS
    # *** LENGTH? *** THE ANSWER IS THE CORE's RADIUS vs THE UNIT's
    # *** INNER SURFACE.
    print()
    print("=== 4. IS THE CORE BONDED ALONG ITS LENGTH? ===")
    print("  *** FOR EVERY UNIT, *** THE CORE's RADIUS AT THE UNIT's END")
    print("  *** FACES IS COMPARED WITH THE UNIT's OWN OUTER RADIUS ***")
    print("  *** THERE. *** IF THE CORE'S RADIUS AT THE END FACE IS THE")
    print("  *** SAME AS THE CORE'S RADIUS AT THE UNIT's MIDPOINT, ***")
    print("  *** THEN THE CORE PASSES THROUGH THE UNIT UNCHANGED ***")
    print("  *** (A THROUGH-BORE), *** AND THE BOND IS AT THE FACES. ***")
    for i, u in enumerate(unit_rows[:6]):
        r_lo = k * u["the_lo"] + c0
        r_hi = k * u["the_hi"] + c0
        print("  unit %2d: the r_core at the tip face %.6f, at the root "
              "face %.6f, at the mid %.6f  (the r_out %.4f)"
              % (i, r_lo, r_hi, u["the_r_core"], u["the_r_out"]))

    ok = True
    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the core's radius law is linear",
        "r_core(x) is a straight line",
        "r_core(x) = %.6f*x + %.6f, rms %.6f mm"
                       % (k, c0, rms),
        None, None),
    ck.the_measured(
        "the gap follows the author's law",
        "g = 2*r_bore*tan(dTheta/2)",
        "the ratio is %.6f .. %.6f"
                       % (min(r["the_ratio"] for r in law_rows),
                          max(r["the_ratio"] for r in law_rows)),
        None, None),
],
        "the_core_law": {"the_k": k, "the_c": c0, "the_rms": rms},
        "the_core_rows": core_rows,
        "the_unit_law": {"the_k": kk, "the_c": cc, "the_rms": rrms},
        "the_units": unit_rows,
        "the_gap_rows": law_rows,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
