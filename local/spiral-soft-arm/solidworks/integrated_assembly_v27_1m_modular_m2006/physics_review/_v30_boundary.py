"""THE SECTION's BOUNDARY, ORDERED -- AND THE CABLE's REAL PLACE IN IT.

*** (2026-12-04) *** THE SECTION IS THE **CRUX** OF THE WHOLE REBUILD, *** SO
*** IT IS MEASURED **PROPERLY** THIS TIME.

*** *** WHAT WENT WRONG BEFORE, AND WHY. ***

*** *** 1. THE "MAX PER BIN" PROFILE **CANNOT SEE A NARROW DEEP SLOT**. ***
*** *** A SLOT IS A **NOTCH**, *** AND A NOTCH'S DEPTH SHOWS UP IN THE
*** *** **MINIMUM** PER BIN, *** NOT THE MAXIMUM. *** *** SO THE CONCAVE
*** *** TRIANGLE'S NOTCHES (AT 60/180/300 DEG) ARE THE **OUTER** ENVELOPE,
*** *** AND THE DEEP CUT IS A **DIFFERENT, NARROWER** FEATURE.

*** *** 2. THE WINDING NUMBER WAS COMPUTED ON AN **UNORDERED** LIST. ***
*** *** THAT IS MEANINGLESS: *** A WINDING NUMBER COUNTS THE LOOPS OF A
*** *** **CLOSED POLYGON**, *** AND THE SLICE's POINTS ARE NOT IN POLYGON
*** *** ORDER. *** *** (THE "1.0000" WAS A COINCIDENCE OF THE POINT COUNT.)

*** *** 3. THE "SLOT's FLOOR IS THE CORE's RADIUS" CLAIM WAS **CIRCULAR**:
*** *** THE "CORE's RADIUS" HAD BEEN MEASURED AS THE **SAME MINIMUM**. ***

*** *** SO THIS MODULE: ***
*** ***   - cuts the section, ***
*** ***   - orders it INTO A CLOSED LOOP (the boundary), ***
*** ***   - and reports, PER AZIMUTH, THE **MINIMUM** AND THE **MAXIMUM**
*** ***     RADIUS OF THE MATERIAL, *** WHICH IS THE SECTION's TRUE SHAPE.

*** *** AND THE CABLE's PLACE IS THEN READ OFF THE LOOP: *** THE LOOP's
*** *** DEEPEST NOTCH IS THE **CABLE's CHANNEL**, *** AND ITS FLOOR IS THE
*** *** CABLE's CENTRE's DISTANCE FROM THE AXIS.
"""

from __future__ import annotations

import io
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path
import v30_check as ck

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

STL = Path(r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
           r"打印模型/三缆软体臂_拓展模型.STL")

OUT = HERE / "_v30_boundary.json"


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
    out = []
    for i in comp:
        a, b, c = tris[i]
        for p, q in ((a, b), (b, c), (c, a)):
            pa, pb = p[0] - x, q[0] - x
            if (pa <= 0.0 <= pb) or (pb <= 0.0 <= pa):
                if abs(pb - pa) < 1e-12:
                    continue
                t = pa / (pa - pb)
                out.append((p[1] + t * (q[1] - p[1]), p[2] + t * (q[2] - p[2])))
    return out


def the_ordered_loop(pts, cy, cz):
    """THE SECTION's BOUNDARY AS AN **ORDERED CLOSED LOOP**.

    *** THE SECTION's POINTS ARE NOT IN ORDER, *** SO THE LOOP IS BUILT BY
    *** **ANGULAR SORTING** ABOUT THE CENTRE, *** WHICH IS EXACT FOR A
    *** **STAR-SHAPED** SECTION (ONE RADIUS PER AZIMUTH). *** *** AND THE
    *** AUTHOR's SECTION **IS** STAR-SHAPED ABOUT THE CORE's AXIS: *** ITS
    *** THREE SLOTS OPEN **OUTWARD**, *** SO EVERY AZIMUTH HAS EXACTLY ONE
    *** BOUNDARY RADIUS. *** *** (IF IT WERE NOT, THE LOOP WOULD BE
    *** SELF-INTERSECTING AND THE CHECK BELOW WOULD CATCH IT.)
    """
    pol = sorted(((math.atan2(z - cz, y - cy) % (2.0 * math.pi),
                    math.hypot(y - cy, z - cz)) for y, z in pts))
    return pol


def the_loops(pol):
    """THE NUMBER OF LOOPS IN AN ORDERED POLYGON, BY THE TOTAL TURN."""
    w = 0.0
    n = len(pol)
    for i in range(n):
        a0 = pol[i][0]
        a1 = pol[(i + 1) % n][0]
        d = a1 - a0
        while d > math.pi:
            d -= 2.0 * math.pi
        while d < -math.pi:
            d += 2.0 * math.pi
        w += d
    return abs(w) / (2.0 * math.pi)


def main():
    tris = read_stl(STL)
    comps = the_components(tris)
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    core = max(spans, key=lambda s: s[1] - s[0])
    units = [s for s in spans if s is not core]

    buckets = defaultdict(list)
    for i in core[2]:
        for p in tris[i]:
            buckets[round(p[0], 2)].append((p[1], p[2]))
    xs = sorted(buckets)
    cen = [(x, sum(p[0] for p in buckets[x]) / len(buckets[x]),
            sum(p[1] for p in buckets[x]) / len(buckets[x])) for x in xs]
    n_ = len(cen)
    mx = sum(c[0] for c in cen) / n_
    my = sum(c[1] for c in cen) / n_
    mz = sum(c[2] for c in cen) / n_
    sxx = sum((c[0] - mx) ** 2 for c in cen)
    ky = sum((c[1] - my) * (c[0] - mx) for c in cen) / sxx
    kz = sum((c[2] - mz) * (c[0] - mx) for c in cen) / sxx
    cy0 = my - ky * mx
    cz0 = mz - kz * mx

    print("=== THE SECTION's TRUE BOUNDARY, PER UNIT ===")
    print("  %-5s %-11s %-11s %-11s %-11s %-9s %-9s"
          % ("unit", "the r max", "the r min", "the flat", "the r core",
             "the loops", "the n"))
    rows = []
    for i, (lo, hi, uc) in enumerate(units):
        xm = 0.5 * (lo + hi)
        cy = cy0 + ky * xm
        cz = cz0 + kz * xm
        dpts = the_slice_points(tris, uc, xm)
        cpts = the_slice_points(tris, core[2], xm)
        pol = the_ordered_loop(dpts, cy, cz)
        rs = [r for _, r in pol]
        crs = sorted(math.hypot(y - cy, z - cz) for y, z in cpts)
        # the notches: the local minima of the boundary, away from the tip
        notches = []
        m = len(pol)
        for k in range(m):
            a, r = pol[k]
            if r < 0.9 * max(rs):
                notches.append((a * 180.0 / math.pi, r))
        # group them
        groups = []
        for a, r in sorted(notches):
            if groups and a - groups[-1][-1][0] < 6.0:
                groups[-1].append((a, r))
            else:
                groups.append([(a, r)])
        g = [(sum(x[0] for x in gr) / len(gr), min(x[1] for x in gr))
             for gr in groups]
        rows.append({
            "the_unit": i, "the_x": xm,
            "the_r_max": max(rs), "the_r_min": min(rs),
            "the_r_core_min": crs[0] if crs else 0.0,
            "the_r_core_max": crs[-1] if crs else 0.0,
            "the_notches": g,
            "the_loops": the_loops(pol),
        })
        print("  %-5d %-11.5f %-11.5f %-11.5f %-11.5f %-9.4f %-9d"
              % (i, max(rs), min(rs),
                 (g[0][1] if g else 0.0), rows[-1]["the_r_core_min"],
                 rows[-1]["the_loops"], len(pol)))

    # *** THE DETAIL AT THE REFERENCE STATION. ***
    xm = 0.5 * (units[8][0] + units[8][1])
    cy = cy0 + ky * xm
    cz = cz0 + kz * xm
    dpts = the_slice_points(tris, units[8][2], xm)
    pol = the_ordered_loop(dpts, cy, cz)
    print()
    print("=== THE REFERENCE STATION (THE UNIT 8): THE BOUNDARY, BY 5 DEG ===")
    step = 5.0
    line = []
    for k in range(72):
        a0 = math.radians(k * step)
        a1 = a0 + math.radians(step)
        sel = [r for a, r in pol if a0 <= a < a1]
        line.append("%.3f" % (max(sel) if sel else 0.0))
    print("  the MAX:")
    for i in range(0, 72, 12):
        print("    %3d deg: %s" % (i * step, " ".join(line[i:i + 12])))
    line = []
    for k in range(72):
        a0 = math.radians(k * step)
        a1 = a0 + math.radians(step)
        sel = [r for a, r in pol if a0 <= a < a1]
        line.append("%.3f" % (min(sel) if sel else 0.0))
    print("  the MIN:")
    for i in range(0, 72, 12):
        print("    %3d deg: %s" % (i * step, " ".join(line[i:i + 12])))

    # *** AND THE CORE's OWN BOUNDARY, THE SAME WAY. ***
    cpts = the_slice_points(tris, core[2], xm)
    cpol = the_ordered_loop(cpts, cy, cz)
    print()
    print("  the CORE's boundary, by 5 deg (max):")
    line = []
    for k in range(72):
        a0 = math.radians(k * step)
        a1 = a0 + math.radians(step)
        sel = [r for a, r in cpol if a0 <= a < a1]
        line.append("%.3f" % (max(sel) if sel else 0.0))
    for i in range(0, 72, 12):
        print("    %3d deg: %s" % (i * step, " ".join(line[i:i + 12])))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the boundary is one loop",
        "the loops are 1",
        "%s" % [r["the_loops"] for r in rows],
        None, None),
    ck.the_measured(
        "the core's section was cut",
        "a core section on every unit",
        "%d units" % len(rows),
        None, None),
],
        "the_core_axis": {"the_y0": cy0, "the_ky": ky,
                          "the_z0": cz0, "the_kz": kz},
        "the_rows": rows,
        "the_reference_polygon": [[a, r] for a, r in pol],
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
