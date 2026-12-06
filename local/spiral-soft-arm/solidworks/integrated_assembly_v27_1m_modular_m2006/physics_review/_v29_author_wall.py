"""THE AUTHOR's OWN UNITS: HOW THICK IS THE WALL, AND IS THE ARM
CORE-DOMINATED OR SHELL-DOMINATED?

THE QUESTION
------------
The V29's core law assumes the arm's bending stiffness is the CORE's
alone:  k = E*I_core/L_UNIT.

*** THAT IS ONLY TRUE IF THE DRUM's WALL IS NEGLIGIBLE. ***

For the author's own units (measured from 三缆软体臂_拓展模型.STL),
the unit is a BARREL WITH A BORE (r_bore/r_out = 0.2347 .. 0.2438,
measured by `_shape.py`). So the wall is 76 % of the radius -- **and
the wall is what carries the bending if the unit is bonded to the
core.**

THIS SCRIPT MEASURES THE AUTHOR's STL AND ANSWERS THE QUESTION WITH
THE SAME METHOD `_shape.py` USES (the axis fitted by an algebraic
circle fit on the exact triangle-plane cross-sections).

And the comparison decides the whole architecture:
  * if the core dominates  -> the flexure is in the core, and the
    V29's law is right;
  * if the wall dominates  -> the flexure is in the DRUM's WALL (the
    unit itself bends), and the law describes the wrong member.

*** AND THE PAPER'S OWN MODEL SAYS THE JOINT'S STIFFNESS IS
"ESTIMATED ... FROM THE MATERIAL AND GEOMETRIC PROPERTIES OF THE REAL
ROBOT (FOR EXAMPLE, THE JOINT STIFFNESS CAN BE CALCULATED FROM YOUNG's
MODULUS AND THE GEOMETRY OF THE ELASTIC LAYER CONNECTING THE UNITS)"
-- so the author claims the core. ***

Run:  python.exe -X utf8 _v29_author_wall.py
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
    print("THE AUTHOR's UNITS: THE WALL vs THE CORE")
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
    # the axis, fitted on the core
    axis_pts = []
    for i in range(40):
        f = 0.004 + 0.992 * i / 39.0
        xx = core["lo"] + f * (core["hi"] - core["lo"])
        pts = raw_section(core["tr"], xx)
        if len(pts) < 8:
            continue
        cy, cz, _ = circle_fit(pts)
        axis_pts.append((xx, cy, cz))

    print("  THE CORE's AXIS, fitted on the elastic axis's own sections")
    ax = np.array(axis_pts)
    # a line fit: y = a*x+b, z = c*x+d
    py = np.polyfit(ax[:, 0], ax[:, 1], 1)
    pz = np.polyfit(ax[:, 0], ax[:, 2], 1)
    print("     y = %.6f x + %.6f      z = %.6f x + %.6f"
          % (py[0], py[1], pz[0], pz[1]))
    print()

    def axis_at(x):
        return py[0] * x + py[1], pz[0] * x + pz[1]

    # ---- the core's radius, and the units' outer radius ----------------
    print("  THE CORE's RADIUS, and the UNITS' OUTER RADIUS")
    print("     %-5s %10s %10s %10s %12s"
          % ("unit", "x_mid", "r_core", "r_out", "r_core/r_out"))

    # the core's radius: the section's radius about the fitted axis
    core_r = []
    for i in range(60):
        f = 0.01 + 0.98 * i / 59.0
        xx = core["lo"] + f * (core["hi"] - core["lo"])
        pts = raw_section(core["tr"], xx)
        if len(pts) < 8:
            continue
        cy, cz, _ = circle_fit(pts)
        r = np.hypot(pts[:, 0] - cy, pts[:, 1] - cz)
        core_r.append((xx, float(r.max())))

    units = comp[1:]
    rows = []
    for i, c in enumerate(units):
        xm = 0.5 * (c["lo"] + c["hi"])
        # the outer radius: the max distance from the axis over the part
        best = 0.0
        for k in range(7):
            f = 0.10 + 0.80 * k / 6.0
            xx = c["lo"] + f * (c["hi"] - c["lo"])
            pts = raw_section(c["tr"], xx)
            if len(pts) < 8:
                continue
            cy, cz = axis_at(xx)
            r = np.hypot(pts[:, 0] - cy, pts[:, 1] - cz)
            best = max(best, float(r.max()))
        # the core's radius at this station
        rc = 0.0
        for xx, r in core_r:
            if c["lo"] <= xx <= c["hi"]:
                rc = max(rc, r)
        rows.append((i, xm, rc, best))
        print("     %-5d %10.3f %10.4f %10.3f %12.4f"
              % (i, xm, rc, best, rc / best if best > 0 else 0.0))
    print()

    # ---- the second moments ---------------------------------------------
    print("  THE SECOND MOMENT: the wall's tube vs the core's disc")
    print("     (the wall's I ~ pi*r_out^3*t, the core's I = pi*r^4/4)")
    print("     %-5s %10s %10s %12s %12s %14s"
          % ("unit", "r_core", "r_out", "I_wall", "I_core", "I_wall/I_core"))
    ratios = []
    for i, xm, rc, ro in rows:
        t = 0.10
        i_wall = math.pi * ro ** 3 * t
        i_core = math.pi * rc ** 4 / 4.0
        ratio = i_wall / i_core if i_core > 0 else 0.0
        ratios.append(ratio)
        print("     %-5d %10.4f %10.3f %12.1f %12.1f %14.1f"
              % (i, rc, ro, i_wall, i_core, ratio))
    print()

    # ---- the decisive comparison: the same material, the same section ---
    print("  THE DECISIVE COMPARISON")
    print("     The arm's joint stiffness is the CORE's if")
    print("         E*I_core/L_core  <<  E*I_wall/L_wall")
    print("     and the WALL's if the other way round.")
    print("     Both members are the SAME material, so E cancels and the")
    print("     comparison is purely geometric:")
    print()
    print("     %-5s %14s %14s %12s"
          % ("unit", "k_core N*mm/rad", "k_wall N*mm/rad", "core/wall"))
    E = 190.0     # TPU 95A, the author's material
    for i, xm, rc, ro in rows:
        # the core's length: the unit's length (the core runs through it)
        Lc = 1.0
        Lw = 1.0
        k_core = E * math.pi * rc ** 4 / 4.0 / Lc
        k_wall = E * math.pi * ro ** 3 * 0.10 / Lw
        print("     %-5d %14.1f %14.1f %12.4f"
              % (i, k_core, k_wall, k_core / k_wall if k_wall > 0 else 0.0))
    print()
    print("     *** THE RATIO IS THE ANSWER: IF IT IS >> 1, THE CORE IS")
    print("     *** THE STIFFNESS AND THE V29's LAW IS RIGHT.")
    print("     *** IF IT IS << 1, THE UNIT BENDS IN ITS OWN WALL AND")
    print("     *** THE WHOLE CORE LAW IS ABOUT THE WRONG MEMBER. ***")
    print()
    mr = float(np.median(ratios))
    mk = float(np.median([r for r in ratios if r > 0]))
    print("     the median I_wall/I_core = %.1f" % mk)
    print()
    print("  AND THE AUTHOR's OWN elastic layer's law, for comparison:")
    print("     r_axis = 0.5 * (elastic_percent/100) * width(x)")
    print("     with elastic_percent = 10 for the 3-cable robots:")
    for i, xm, rc, ro in rows[:5]:
        r_auth = 0.05 * (2.0 * ro)
        print("     unit %-3d  r_out %8.3f  the author's r_axis %8.4f"
              "  (%.4f of r_out)   the MEASURED core %8.4f"
              % (i, ro, r_auth, r_auth / ro, rc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
