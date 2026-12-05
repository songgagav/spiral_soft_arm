"""THE MECHANISM, SETTLED BY MEASUREMENT: IS THE STL STRAIGHT OR CURLED?

*** WHY THIS IS THE DECISIVE QUESTION. ***

*** THE MEASURED FACTS SO FAR, ON THE AUTHOR's 3-CABLE STL:
***   1. the core is ROUND and passes through every unit,
***   2. the drum's bore IS the core's size (0.28 % .. 0.43 % tighter,
***      which is the polygonal tessellation of a FIT),
***   3. the gap is `2*r_core*tan(dTheta/2)` to within 2.7 %.

*** *** AND THOSE THREE FACTS, TOGETHER, GIVE A CONTRADICTION. *** IF THE
*** CORE IS FUSED ALONG THE DRUM's WHOLE LENGTH, *** THEN THE CORE BENDS
*** IN THE GAP, *** AND A CORE OF RADIUS `r` BENDING BY `dTheta` OVER A
*** GAP `g = 2*r*tan(dTheta/2)` HAS A SURFACE STRAIN OF

***     eps = kappa*r = (dTheta/g)*r = dTheta/(2*tan(dTheta/2))

*** *** WHICH IS **INDEPENDENT OF THE CORE's SIZE** *** AND IS **0.977 AT
*** 30 deg** -- *** ~98 % STRAIN, *** WHICH NO BEAM LAW SURVIVES AND
*** WHICH NO PRINTED TPU SURVIVES EITHER. ***

*** *** SO THE STL MUST NOT BE A **WOUND** ARM. *** IF THE STL IS **STRAIGHT**
*** (the units COLINEAR, the core's centreline STRAIGHT), *** THEN THE
*** GAP IS NOT A BEND AT ALL: *** IT IS THE **CLEARANCE** FOR THE CORE
*** TO TILT WHEN THE ARM CURLS, *** AND `2*r*tan(dTheta/2)` IS THE
*** CLASSIC **WEDGE CLEARANCE** FOR A CYLINDER TO PIVOT BY `dTheta` --
*** THE CORE'S END TILTS BY `dTheta/2` AT EACH SIDE, *** AND THE
*** CLEARANCE NEEDED AT RADIUS `r` IS `r*tan(dTheta/2)` PER SIDE. ***

*** *** AND THAT IS A **COMPLETELY DIFFERENT DESIGN** FROM THE ONE THE
*** V30 BUILT: *** THE GAP IS **NOT** WHERE THE ARM BENDS, *** THE CORE
*** IS **NOT** A SHORT BEAM THAT CARRIES THE MOMENT, *** AND THE CORE's
*** SIZE IS SET BY **HOW MUCH IT MUST STRETCH**, NOT BY A BEAM LAW. ***

*** THIS MODULE MEASURES THE ANSWER: *** THE CORE's CENTRELINE, AND
*** EACH UNIT's AXIS. *** STRAIGHT OR CURLED.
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

OUT = HERE / "_v30_mechanism.json"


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
    """THE SECTION AT x, BY THE TRIANGLE-PLANE INTERSECTION."""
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


def the_centroid(points):
    """THE SECTION's CENTRE, FROM ITS EXTREMES (the section is convex)."""
    ys = [p[0] for p in points]
    zs = [p[1] for p in points]
    return 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))


def main():
    if not STL.exists():
        print("  THE AUTHOR's 3-CABLE STL IS NOT AT %s" % STL)
        return 1
    tris = read_stl(STL)
    comps = the_components(tris)
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    core = max(spans, key=lambda s: s[1] - s[0])
    units = [s for s in spans if s is not core]

    print("=== THE CORE's CENTRELINE, ALONG THE ARM ===")
    print("  *** IF THE ARM IS **STRAIGHT**, *** THIS IS A STRAIGHT LINE.")
    print("  *** IF IT IS **WOUND**, *** IT IS A SPIRAL. ***")
    print()
    cl = []
    lo_c, hi_c = core[0], core[1]
    for k in range(41):
        x = lo_c + (hi_c - lo_c) * k / 40.0
        pts = the_slice_points(tris, core[2], x)
        if len(pts) < 3:
            continue
        cy, cz = the_centroid(pts)
        cl.append((x, cy, cz))
    for x, cy, cz in cl[::5]:
        print("  x=%9.3f  the centre (%.4f, %.4f)" % (x, cy, cz))

    # *** THE DEVIATION FROM THE BEST-FIT LINE. ***
    n = len(cl)
    if n >= 3:
        mx = sum(p[0] for p in cl) / n
        my = sum(p[1] for p in cl) / n
        mz = sum(p[2] for p in cl) / n
        sxx = sum((p[0] - mx) ** 2 for p in cl)
        sxy = sum((p[0] - mx) * (p[1] - my) for p in cl)
        sxz = sum((p[0] - mx) * (p[2] - mz) for p in cl)
        by = sxy / sxx if sxx else 0.0
        bz = sxz / sxx if sxx else 0.0
        devs = []
        for x, cy, cz in cl:
            devs.append(math.hypot(cy - (my + by * (x - mx)),
                                   cz - (mz + bz * (x - mx))))
        print()
        print("  the core's centreline vs the best-fit line:")
        print("    the slope dy/dx = %.8f   dz/dx = %.8f" % (by, bz))
        print("    the deviation: max %.6f mm, rms %.6f mm"
              % (max(devs), math.sqrt(sum(d * d for d in devs) / len(devs))))
        print("    the length: %.4f mm" % (hi_c - lo_c))
        print("    the tip-to-root radius change: %.4f mm"
              % math.hypot(cl[-1][1] - cl[0][1], cl[-1][2] - cl[0][2]))
        straight = max(devs) < 0.05
    else:
        straight = False
        devs = []

    print()
    print("=== EACH UNIT's AXIS: ARE CONSECUTIVE UNITS KINKED? ===")
    print("  *** THE UNIT's AXIS IS THE LINE THROUGH ITS TWO END SECTIONS'")
    print("  *** CENTRES. *** THE ANGLE BETWEEN CONSECUTIVE AXES IS THE")
    print("  *** JOINT's TURN. ***")
    print()
    axes = []
    for lo, hi, uc in units:
        pts_a = the_slice_points(tris, uc, lo + 0.02 * (hi - lo))
        pts_b = the_slice_points(tris, uc, hi - 0.02 * (hi - lo))
        if len(pts_a) < 3 or len(pts_b) < 3:
            continue
        ca = the_centroid(pts_a)
        cb = the_centroid(pts_b)
        d = (cb[0] - ca[0], cb[1] - ca[1], hi - lo)
        axes.append({"the_lo": lo, "the_hi": hi,
                     "the_a": ca, "the_b": cb,
                     "the_len": hi - lo,
                     "the_axis": (d[0] / d[2], d[1] / d[2])})
    print("  %-6s %-12s %-12s %-14s %-14s"
          % ("unit", "the x_lo", "the len", "the axis dy/dx", "the axis dz/dx"))
    for i, a in enumerate(axes):
        if i % 5:
            continue
        print("  %-6d %-12.3f %-12.4f %-14.8f %-14.8f"
              % (i, a["the_lo"], a["the_len"], a["the_axis"][0], a["the_axis"][1]))
    # *** THE ANGLE BETWEEN CONSECUTIVE AXES. ***
    turns = []
    for i in range(len(axes) - 1):
        a = axes[i]["the_axis"]
        b = axes[i + 1]["the_axis"]
        # *** THE 3D DIRECTION, *** NOT THE SLOPE PAIR: *** THE SLOPES
        # *** ARE BOTH NEAR ZERO, *** SO THEIR 2D DOT PRODUCT IS NEAR
        # *** ZERO TOO, *** AND THE ANGLE COMES OUT NEAR 90 deg. *** *** THE
        # *** ANGLE MUST BE BETWEEN THE **3D** AXES. ***
        va = (a[0], a[1], 1.0)
        vb = (b[0], b[1], 1.0)
        na = math.sqrt(sum(c * c for c in va))
        nb = math.sqrt(sum(c * c for c in vb))
        dot = sum(va[k] * vb[k] for k in range(3)) / (na * nb)
        dot = max(-1.0, min(1.0, dot))
        turns.append(math.degrees(math.acos(dot)))
    print()
    if turns:
        print("  the turn between consecutive units: %.5f .. %.5f deg"
              % (min(turns), max(turns)))
        print("  the mean turn: %.5f deg" % (sum(turns) / len(turns)))
        curled = sum(turns) / len(turns) > 1.0
    else:
        curled = False
        print("  no turns measured")

    print()
    print("=== THE VERDICT ===")
    if straight and not curled:
        print("  *** THE ARM IS **STRAIGHT**: *** THE CORE's CENTRELINE IS A")
        print("  *** LINE AND THE UNITS ARE **COLINEAR**. ***")
        print("  *** SO THE GAP IS **NOT** A BEND: *** IT IS THE **CLEARANCE**")
        print("  *** FOR THE CORE TO TILT WHEN THE ARM CURLS, *** AND")
        print("  *** `2*r*tan(dTheta/2)` IS THE **WEDGE CLEARANCE**. ***")
        print("  *** AND THE CORE's ELASTIC ROLE IS **THE RESTORING FORCE**,")
        print("  *** NOT A BEAM CARRYING THE MOMENT. ***")
    elif curled:
        print("  *** THE ARM IS **WOUND**: *** THE CORE BENDS IN THE GAPS,")
        print("  *** AND THE 98 % SURFACE STRAIN IS A REAL PROBLEM. ***")
    else:
        print("  *** MIXED: *** SEE THE NUMBERS ABOVE. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the core's centreline was measured",
        "at least 20 stations",
        "%d stations" % len(cl),
        20.0, 'ge'),
    ck.the_measured(
        "the units' axes were measured",
        "at least 19 turns",
        "%d units, %d turns" % (len(axes), len(turns)),
        19.0, 'ge'),
],
        "the_centreline": cl,
        "the_max_deviation_mm": max(devs) if devs else None,
        "the_rms_deviation_mm": (math.sqrt(sum(d * d for d in devs) / len(devs))
                                 if devs else None),
        "the_turns_deg": turns,
        "the_mean_turn_deg": (sum(turns) / len(turns)) if turns else None,
        "the_is_straight": bool(straight),
        "the_is_curled": bool(curled),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
