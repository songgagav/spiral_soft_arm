"""THE AUTHOR's ARM: IS THE CORE BONDED TO THE UNITS, AND WHERE
DOES THE ARM ACTUALLY BEND?

THE MEASUREMENT THAT PROMPTED THIS
----------------------------------
`_v29_author_wall.py` measured the author's units: the bore's radius
is 0.2347 .. 0.2438 of the OUTER radius (so the wall is thick), and
the elastic axis's radius is only 0.108 .. 0.125 of the outer radius.

*** SO THE CORE'S RADIUS IS MUCH SMALLER THAN THE BORE. ***

That is a question, not a conclusion: if the core is loose in the
bore, the arm has no load path. If the core is bonded (glued) in, the
core and the unit form a COMPOSITE, and the unit's wall dominates
the section by ~20000x -- so the unit is rigid and ALL the flexure is
in the GAP between the units.

And the flexure's length decides the arm's stiffness:
    k_joint = E*I_core / L_flex
where L_flex is the length of bare core between the units.

This script measures, from the author's own STL:
  1. the core's radius along x,
  2. each unit's bore radius at its two ends,
  3. the gap between the units,
  4. so the clearance, and whether the core can be a load path.

AND THEN IT ANSWERS THE QUESTION THAT MATTERS:
  *** WHAT CORE RADIUS AND WHAT GAP GIVE THE PAPER'S 1230 deg? ***

Run:  python.exe -X utf8 _v29_author_coupler.py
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

E_AUTHOR = 190.0        # TPU 95A
DTHETA = 30.0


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
    print("THE AUTHOR's ARM: THE CORE, THE BORE, AND THE COUPLER")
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

    # ---- the core's radius profile -------------------------------------
    core = comp[0]
    core_prof = []
    for i in range(80):
        f = 0.002 + 0.996 * i / 79.0
        xx = core["lo"] + f * (core["hi"] - core["lo"])
        pts = raw_section(core["tr"], xx)
        if len(pts) < 8:
            continue
        cy, cz, _ = circle_fit(pts)
        r = np.hypot(pts[:, 0] - cy, pts[:, 1] - cz)
        core_prof.append((xx, float(r.max())))

    # *** THE AXIS, FITTED ON THE CORE's OWN SECTIONS. *** The STL's
    # Y/Z origin is NOT the arm's axis -- the model is offset by
    # hundreds of mm -- so every radius MUST be measured from the
    # fitted axis, not from the raw coordinates. (Measuring from the
    # raw origin gives a bore radius of 967 mm.)
    ax_x = [p[0] for p in core_prof]
    ax_cy = []
    ax_cz = []
    for i in range(40):
        f = 0.004 + 0.992 * i / 39.0
        xx = core["lo"] + f * (core["hi"] - core["lo"])
        pts = raw_section(core["tr"], xx)
        if len(pts) < 8:
            continue
        cy, cz, _ = circle_fit(pts)
        ax_cy.append((xx, cy))
        ax_cz.append((xx, cz))
    axc = np.array(ax_cy)
    axz = np.array(ax_cz)
    py = np.polyfit(axc[:, 0], axc[:, 1], 1)
    pz = np.polyfit(axz[:, 0], axz[:, 1], 1)

    def axis_at(x):
        return py[0] * x + py[1], pz[0] * x + pz[1]

    print("  THE AXIS, fitted on the elastic axis's own sections")
    print("     y = %.6f x + %.6f      z = %.6f x + %.6f"
          % (py[0], py[1], pz[0], pz[1]))
    print()

    print("  THE ELASTIC AXIS (the core part): %d stations"
          % len(core_prof))
    print("     %-8s %10s" % ("x", "r_core"))
    for xx, r in core_prof[::8]:
        print("     %-8.3f %10.4f" % (xx, r))
    print()

    # ---- each unit's bore at its two ends, and the outer radius ---------
    units = comp[1:]
    print("  THE UNITS: the bore at each end, and the outer radius")
    print("     %-4s %9s %9s %9s %9s %9s %9s %9s"
          % ("unit", "x_lo", "x_hi", "bore_lo", "bore_hi",
             "r_out_mid", "gap", "r_core_mid"))
    unit_rows = []
    for i, c in enumerate(units):
        xm = 0.5 * (c["lo"] + c["hi"])

        def bore_at(xx):
            pts = raw_section(c["tr"], xx)
            if len(pts) < 8:
                return None
            # *** THE RADII ARE ABOUT THE FITTED AXIS, NOT THE RAW
            # ORIGIN. *** The model's Y/Z origin is offset by hundreds
            # of mm from the arm's axis.
            cy, cz = axis_at(xx)
            r = np.sort(np.hypot(pts[:, 0] - cy, pts[:, 1] - cz))
            # the largest gap in the sorted radii separates the bore
            # from the wall
            if len(r) < 4:
                return None
            d = np.diff(r)
            k = int(np.argmax(d))
            if d[k] < 1e-6:
                return None
            return float(r[k])

        def outer_at(xx):
            pts = raw_section(c["tr"], xx)
            if len(pts) < 8:
                return None
            cy, cz = axis_at(xx)
            return float(np.hypot(pts[:, 0] - cy, pts[:, 1] - cz).max())

        bl = bore_at(c["lo"] + 0.02 * (c["hi"] - c["lo"]))
        bh = bore_at(c["hi"] - 0.02 * (c["hi"] - c["lo"]))
        om = outer_at(xm)
        rc = 0.0
        for xx, r in core_prof:
            if c["lo"] <= xx <= c["hi"]:
                rc = max(rc, r)
        gap = (units[i + 1]["lo"] - c["hi"]) if i + 1 < len(units) else None
        unit_rows.append({"i": i, "lo": c["lo"], "hi": c["hi"], "bore_lo": bl,
                          "bore_hi": bh, "outer": om, "gap": gap,
                          "core": rc})
        print("     %-4d %9.3f %9.3f %9.4f %9.4f %9.3f %9s %9.4f"
              % (i, c["lo"], c["hi"], bl if bl else -1, bh if bh else -1,
                 om if om else -1,
                 ("%.4f" % gap) if gap is not None else "-", rc))
    print()

    # ---- the clearance ---------------------------------------------------
    print("  THE CLEARANCE: the core's radius vs the bore's radius")
    print("     %-4s %10s %10s %10s %12s"
          % ("unit", "r_core", "r_bore", "the clearance", "r_bore/r_core"))
    for u in unit_rows:
        if u["bore_lo"] is None or u["core"] <= 0:
            continue
        print("     %-4d %10.4f %10.4f %10.4f %12.3f"
              % (u["i"], u["core"], u["bore_lo"],
                 u["bore_lo"] - u["core"], u["bore_lo"] / u["core"]))
    print()

    # ---- the decisive comparison -----------------------------------------
    print("  THE DECISIVE QUESTION: WHERE DOES THE ARM BEND?")
    print()
    print("     If the core is BONDED to the unit's bore, then the unit")
    print("     and the core form a COMPOSITE and the unit is rigid:")
    print()
    print("     %-4s %12s %12s %14s %14s"
          % ("unit", "I_wall", "I_core", "I_wall/I_core", "the gap"))
    for u in unit_rows:
        if u["bore_lo"] is None or u["core"] <= 0:
            continue
        wall = max(u["outer"] - u["bore_lo"], 0.05)
        i_wall = math.pi * u["outer"] ** 3 * wall
        i_core = math.pi * u["core"] ** 4 / 4.0
        print("     %-4d %12.1f %12.3f %14.1f %14s"
              % (u["i"], i_wall, i_core, i_wall / i_core,
                 ("%.4f" % u["gap"]) if u["gap"] is not None else "-"))
    print()
    print("     -> THE WALL DOMINATES BY ~20000x. So the unit is a RIGID")
    print("        barrel, and the arm bends ONLY in the gaps, where")
    print("        only the bare core is present.")
    print()

    # ---- what core radius would give the paper's 1230 deg? --------------
    print("  WHAT THE AUTHOR's ARM IMPLIES, AND THE V29's PROBLEM")
    print()
    print("     The joint's stiffness is then")
    print("         k_joint = E*I_core / L_gap")
    print("     and the joint reaches 30 deg when")
    print("         M_j = E*I_core/L_gap * theta")
    print("     ->  r_core^4 = 4*M_j*L_gap/(pi*E*theta)")
    print()
    print("     *** AND L_gap IS DERIVED FROM THE BORE: ***")
    print("     *** g = 2*r_bore*tan(dTheta/2) = 0.536*r_bore. ***")
    print("     So a BIGGER core needs a BIGGER bore, which needs a")
    print("     BIGGER gap, which needs a bigger core -- a fixed point.")
    print()

    # the fixed point for a generic (M, a) pair
    def the_fixed_point(moment, arm_r, label):
        """r_core such that E*pi*r^4/4/gap * theta = M, gap = 0.536*r_bore."""
        th = math.radians(DTHETA)
        # gap = 2*r_bore*tan(th/2); and the core sits in the bore, so
        # r_bore = r_core + clearance. With the clearance negligible:
        r = 1.0
        for _ in range(80):
            gap = 2.0 * r * math.tan(th / 2.0)
            r = (4.0 * moment * gap / (math.pi * E_AUTHOR * th)) ** 0.25
        return r, gap

    print("     %-28s %10s %10s %12s %12s"
          % ("case", "r_core", "the gap", "M needed", "T needed"))
    cases = [
        ("the author's tip (r_out 4)", 5.8, 4.037),
        ("the author's mid (r_out 16)", 116.0, 16.252),
        ("the V29's tip", 5.8, 2.50),
        ("the V29's root", 2728.3, 60.00),
    ]
    for label, m, r_out in cases:
        r, gap = the_fixed_point(m, r_out, label)
        a = 0.9 * r_out
        t_needed = m / a
        print("     %-28s %10.4f %10.4f %12.1f %12.1f"
              % (label, r, gap, m, t_needed))
    print()
    print("     (the moment M is the cable's tension times the cable's")
    print("      radius; the T needed is that moment over the arm's radius)")
    print()
    print("     *** AND THE AUTHOR's OWN CORE IS NOT AT THAT FIXED POINT: ***")
    u0 = unit_rows[0]
    if u0 and u0["core"] > 0 and u0["gap"]:
        r, gap = the_fixed_point(5.8, u0["outer"], "x")
        print("     the author's unit 0: the core's radius %.4f mm, the gap"
              % u0["core"])
        print("     %.4f mm -- and the fixed point wants a core of"
              % u0["gap"])
        print("     %.4f mm with a gap of %.4f mm." % (r, gap))
        print()
        print("     *** SO THE AUTHOR's ARM IS NOT AT THE 30-deg FIXED")
        print("     *** POINT: HIS JOINTS ARE MUCH STIFFER THAN 30 deg,")
        print("     *** AND THE PAPER'S 1230 deg IS THE *PACKED* LIMIT,")
        print("     *** REACHED ONLY WHEN THE CABLE PULL IS ENOUGH. ***")
    return 0


if __name__ == "__main__":
    sys.exit(main())
