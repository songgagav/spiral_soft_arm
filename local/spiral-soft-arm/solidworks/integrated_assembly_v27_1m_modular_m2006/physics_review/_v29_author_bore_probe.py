"""THE AUTHOR's UNIT: WHAT IS THE BORE, AND IS THE CORE A PRESS FIT?

WHY THIS PROBE
--------------
Two numbers decide the V29's architecture, and both come from the
author's own STL:

1. **THE BORE's RADIUS.** The earlier memory says r_bore/r_out =
   0.2347 .. 0.2438 (from `_shape.py`). But the probe in
   `_v29_author_coupler.py` measured the bore at ~0.95 * r_core, which
   would be 0.119 of r_out. **THOSE TWO DISAGREE BY A FACTOR OF TWO**,
   and the bore's radius sets the gap (g = 0.536 * r_bore), which sets
   the joint's clearance -- so it has to be right.

   The likely cause: the section is a hexagon flattened on 3 sides, so
   the sorted radii have a cluster at the flats (0.475 r_max) and at
   the vertices (r_max), and the BORE may be missed by a
   "largest gap" search that lands between the bore and the flats.

2. **THE FIT.** Whether the core is a PRESS fit in the bore (and so
   CAN carry load) or has clearance (and so cannot) is the difference
   between an arm and a bag of loose barrels.

THE PROBE
---------
For each unit, at mid-span, print the sorted radii with the gaps
between them, so the bore's radius is READ OFF rather than guessed.

Run:  python.exe -X utf8 _v29_author_bore_probe.py
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

P = (r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
     r"打印模型/三缆软体臂_拓展模型.STL")


def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack("<I", data[80:84])[0]
    out = np.empty((n, 3, 3))
    off = 84
    for i in range(n):
        v = struct.unpack("<12f", data[off:off + 48])
        off += 50
        out[i] = ((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11]))
    return out


def circle_fit(pts):
    y = pts[:, 0]
    z = pts[:, 1]
    A = np.column_stack([2 * y, 2 * z, np.ones(len(y))])
    b = y ** 2 + z ** 2
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    cy, cz, c = sol
    return cy, cz, math.sqrt(c + cy ** 2 + cz ** 2)


def raw_section(tris, x0):
    out = []
    for t in tris:
        xs = t[:, 0]
        for i in range(3):
            j = (i + 1) % 3
            if (xs[i] - x0) * (xs[j] - x0) < 0:
                f = (x0 - xs[i]) / (xs[j] - xs[i])
                p = t[i] + f * (t[j] - t[i])
                out.append((p[1], p[2]))
    return np.array(out)


def main() -> int:
    print("=" * 78)
    print("THE AUTHOR's UNIT: THE BORE, READ OFF THE RADIUS PROFILE")
    print("=" * 78)
    print()

    T = read_stl(P)
    V = T.reshape(-1, 3)
    N = len(V)
    tree = cKDTree(V)
    pairs = tree.query_pairs(r=1e-4, output_type="ndarray")
    parent = np.arange(N)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i, j in pairs:
        union(i, j)
    vid = {}
    for idx, p in enumerate(V):
        vid[(round(p[0], 6), round(p[1], 6), round(p[2], 6))] = idx
    TRI = np.array([[vid[(round(q[0], 6), round(q[1], 6), round(q[2], 6))]
                     for q in t] for t in T])
    for t in TRI:
        union(find(t[0]), find(t[1]))
        union(find(t[1]), find(t[2]))
    roots = sorted(set(find(i) for i in range(N)))

    comp = []
    for r in roots:
        tmask = np.array([find(int(i)) == r for i in TRI[:, 0]])
        tr = T[tmask]
        vx = tr.reshape(-1, 3)[:, 0]
        comp.append({"lo": float(np.percentile(vx, 0.5)),
                     "hi": float(np.percentile(vx, 99.5)), "tr": tr})
    comp.sort(key=lambda z: z["lo"])

    core = comp[0]
    axc, axz = [], []
    for i in range(40):
        f = 0.004 + 0.992 * i / 39.0
        xx = core["lo"] + f * (core["hi"] - core["lo"])
        pts = raw_section(core["tr"], xx)
        if len(pts) < 8:
            continue
        cy, cz, _ = circle_fit(pts)
        axc.append((xx, cy))
        axz.append((xx, cz))
    a1 = np.array(axc)
    a2 = np.array(axz)
    py = np.polyfit(a1[:, 0], a1[:, 1], 1)
    pz = np.polyfit(a2[:, 0], a2[:, 1], 1)

    def axis_at(x):
        return py[0] * x + py[1], pz[0] * x + pz[1]

    # the core's radius
    core_r = []
    for i in range(60):
        f = 0.002 + 0.996 * i / 59.0
        xx = core["lo"] + f * (core["hi"] - core["lo"])
        pts = raw_section(core["tr"], xx)
        if len(pts) < 8:
            continue
        cy, cz, _ = circle_fit(pts)
        r = np.hypot(pts[:, 0] - cy, pts[:, 1] - cz)
        core_r.append((xx, float(r.max())))

    units = comp[1:]
    for ui in (0, 5, 10, 19):
        c = units[ui]
        xm = 0.5 * (c["lo"] + c["hi"])
        pts = raw_section(c["tr"], xm)
        cy, cz = axis_at(xm)
        r = np.sort(np.hypot(pts[:, 0] - cy, pts[:, 1] - cz))
        print("  UNIT %d, at its mid-span (x = %.3f)" % (ui, xm))
        print("     %d points on the section" % len(r))
        # the clusters: group the radii into runs separated by >0.05 mm
        clusters = []
        s = r[0]
        prev = r[0]
        for v in r[1:]:
            if v - prev > 0.05:
                clusters.append((s, prev))
                s = v
            prev = v
        clusters.append((s, prev))
        print("     %-8s %-10s %-10s %s"
              % ("cluster", "r_min", "r_max", "the count"))
        counts = []
        for lo, hi in clusters:
            c2 = int(((r >= lo) & (r <= hi)).sum())
            counts.append(c2)
            print("     %8.4f %10.4f %10.4f %d" % (0, lo, hi, c2))
        print("     -> the inner clusters are the BORE's boundary; the")
        print("        outer ones are the flats (0.475 r_max) and the")
        print("        vertices (r_max).")
        print("     -> the BORE's radius = the inner cluster's r_max.")
        print()

    # ---- the summary table ----------------------------------------------
    print("  THE SUMMARY: the bore, the core, and the fit")
    print("     %-5s %9s %9s %9s %9s %10s %11s"
          % ("unit", "r_bore", "r_core", "the fit", "r_out",
             "r_bore/r_out", "the gap"))
    for ui, c in enumerate(units):
        xm = 0.5 * (c["lo"] + c["hi"])
        pts = raw_section(c["tr"], xm)
        cy, cz = axis_at(xm)
        r = np.sort(np.hypot(pts[:, 0] - cy, pts[:, 1] - cz))
        d = np.diff(r)
        # the bore: the inner end of the LARGEST gap that starts below
        # 0.5 * r_max
        r_max = float(r[-1])
        lo = 0.5 * r_max
        cand = [k for k in range(len(d)) if r[k] < lo]
        if not cand:
            continue
        k = max(cand, key=lambda kk: d[kk])
        r_bore = float(r[k])
        r_out = r_max
        rc = 0.0
        for xx, rr in core_r:
            if c["lo"] <= xx <= c["hi"]:
                rc = max(rc, rr)
        gap = (units[ui + 1]["lo"] - c["hi"]) if ui + 1 < len(units) else None
        print("     %-5d %9.4f %9.4f %9.4f %9.3f %10.4f %11s"
              % (ui, r_bore, rc, r_bore - rc, r_out, r_bore / r_out,
                 ("%.4f" % gap) if gap is not None else "-"))
    print()
    print("     *** THE FIT: r_bore - r_core. NEGATIVE = A PRESS FIT, ***")
    print("     *** POSITIVE = CLEARANCE, AND THE CORE IS LOOSE.      ***")
    return 0


if __name__ == "__main__":
    sys.exit(main())
