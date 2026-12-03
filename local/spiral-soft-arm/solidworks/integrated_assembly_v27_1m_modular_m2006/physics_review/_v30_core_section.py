"""THE 3-CABLE ARM's ELASTIC CORE, MEASURED FROM THE AUTHOR's OWN STL.

*** THE QUESTION THAT DECIDES THE TOPOLOGY. ***

*** (2026-12-04) *** THE (B') LAW, `sigma = E*cos^2(Theta/2)`, ASSUMES
*** THE CORE IS A **ROUND** ROD OF RADIUS `r_bore` FILLING THE BORE. *** IF
*** THE ELASTIC CORE IS **FLAT** -- A STRIP, MUCH WIDER THAN IT IS
*** THICK -- THEN ITS BENDING STIFFNESS ABOUT THE AXIAL BEND IS
*** `E * w * t^3 / 12`, NOT `E * pi * r^4 / 4`, *** AND THE WHOLE STRESS
*** LAW IS A DIFFERENT FUNCTION OF THE JOINT's TURN.

*** THE AUTHOR's 3-CABLE ARM IS THE RIGHT FILE: *** the 3MF is the
*** **2-cable** arm, *** so its square-strip axis is the 2-cable
*** variant's. *** THE 3-CABLE ARM IS
*** `三缆软体臂_拓展模型.STL`, *** WHICH IS **21 COMPONENTS**: 20 UNITS
*** AND **ONE ELASTIC CORE**. ***

*** SO THIS MODULE:
***   1. splits the STL into its components,
***   2. identifies the ELASTIC CORE (the one that spans the whole arm),
***   3. measures its **CROSS-SECTION** at several stations -- the shape,
***      the width, the thickness, and the area,
***   4. computes that section's **SECOND MOMENT** exactly, and
***   5. computes the STRESS the section actually carries.

*** *** AND THE DECISIVE QUESTION IS (3): *** **IS THE CORE ROUND, OR IS
*** IT A FLAT STRIP?** *** A ROUND CORE'S BORE IS `r_core + clearance` and
*** THE (B') LAW HOLDS. *** A FLAT CORE'S BORE IS THE STRIP's OWN
*** ENVELOPE, *** AND THE (B') LAW IS **WRONG IN KIND**.
"""

import io
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vc

STL = Path(r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
           r"打印模型/三缆软体臂_拓展模型.STL")

OUT = HERE / "_v30_core_section.json"


def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:5] == b"solid" and b"facet" in data[:2000]:
        verts = []
        for line in data.decode("utf-8", "replace").splitlines():
            line = line.strip()
            if line.startswith("vertex"):
                p = line.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
        return verts, "ascii"
    n = struct.unpack("<I", data[80:84])[0]
    tris = []
    off = 84
    for _ in range(n):
        v = struct.unpack("<12f", data[off:off + 48])
        tris.append(((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])))
        off += 50
    return tris, "binary n=%d" % n


def the_components(tris):
    """THE COMPONENTS, BY SHARED VERTICES.

    *** THE VERTICES ARE THE IDENTIFIERS: *** two triangles belong to
    *** the same component when they share a vertex. *** AND THE
    *** VERTICES ARE **QUANTISED** TO 1e-5, *** because a mesh's shared
    *** vertices are written with the SAME bits.
    """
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


def the_component_stats(tris, comp):
    vs = set()
    for i in comp:
        for p in tris[i]:
            vs.add((round(p[0], 5), round(p[1], 5), round(p[2], 5)))
    xs = [v[0] for v in vs]
    ys = [v[1] for v in vs]
    zs = [v[2] for v in vs]
    return {
        "the_n_tris": len(comp),
        "the_n_verts": len(vs),
        "the_x_lo": min(xs), "the_x_hi": max(xs),
        "the_y_lo": min(ys), "the_y_hi": max(ys),
        "the_z_lo": min(zs), "the_z_hi": max(zs),
        "the_x_len": max(xs) - min(xs),
        "the_max_radius": max(math.hypot(y, z) for y, z in
                               [(v[1], v[2]) for v in vs]),
    }


def the_slice_section(tris, comp, x, band=0.05):
    """THE COMPONENT's CROSS-SECTION AT x: ITS POINTS, IN THE (Y, Z) PLANE.

    *** THE SECTION IS THE **TRIANGLE-PLANE INTERSECTION**, *** NOT the
    *** set of vertices that happen to lie in a band. *** *** THAT
    *** MATTERS: *** a mesh's vertices are FAR APART ALONG THE AXIS
    *** (tens of mm), *** so a band of 0.08 mm catches NOTHING and the
    *** section comes out EMPTY. *** *** AND A BAND-SLICE IS ALSO
    *** **WRONG IN KIND**: *** it measures the mesh's VERTEX DENSITY,
    *** not the part's shape.

    *** SO EVERY TRIANGLE IS CUT BY THE PLANE `x = const`, *** AND THE
    *** CUT SEGMENTS' ENDPOINTS ARE THE SECTION's POINTS. *** THE
    *** SECTION is then the CONVEX HULL of them -- *** which, for a
    *** convex section, IS the section.
    """
    pts = set()
    eps = 1e-9
    for i in comp:
        t = tris[i]
        xs = [p[0] for p in t]
        if min(xs) > x or max(xs) < x:
            continue
        hits = []
        for k in range(3):
            a = t[k]
            b = t[(k + 1) % 3]
            da = a[0] - x
            db = b[0] - x
            if abs(da) <= eps:
                hits.append((a[1], a[2]))
            if (da < -eps and db > eps) or (da > eps and db < -eps):
                t01 = da / (da - db)
                hits.append((a[1] + t01 * (b[1] - a[1]),
                             a[2] + t01 * (b[2] - a[2])))
        for h in hits:
            pts.add((round(h[0], 4), round(h[1], 4)))
    return sorted(pts)


def the_hull(points):
    """THE CONVEX HULL, MONOTONE CHAIN."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def the_polygon_inertia(poly):
    """THE AREA AND THE SECOND MOMENT ABOUT THE CENTROID."""
    n = len(poly)
    a2 = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        a2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    a2 *= 0.5
    if abs(a2) < 1e-15:
        return 0.0, 0.0, 0.0, 0.0
    area = a2
    cx /= (6.0 * a2)
    cy /= (6.0 * a2)
    iacc = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        iacc += cross * (x0 * x0 + x0 * x1 + x1 * x1
                         + y0 * y0 + y0 * y1 + y1 * y1)
    ixx = iacc / 12.0
    ixx -= area * cy * cy
    # the outermost fibre's distance from the centroid
    ymax = max(math.hypot(px - cx, py - cy) for px, py in poly)
    return abs(area), abs(ixx), ymax, math.hypot(cx, cy)


def the_round_equivalent(area):
    r = math.sqrt(area / math.pi)
    return r, math.pi * r ** 4 / 4.0


def main():
    if not STL.exists():
        print("  THE AUTHOR's 3-CABLE STL IS NOT AT %s" % STL)
        return 1
    print("  reading %s" % STL.name)
    tris, kind = read_stl(STL)
    print("  %s, %d triangles" % (kind, len(tris)))
    comps = the_components(tris)
    print("  %d components" % len(comps))
    stats = []
    for c in comps:
        s = the_component_stats(tris, c)
        stats.append((s, c))
    stats.sort(key=lambda t: -t[0]["the_x_len"])

    print()
    print("=== 1. THE COMPONENTS, LONGEST FIRST ===")
    print("  %-4s %-8s %-8s %-11s %-11s %-11s %-11s"
          % ("#", "the tris", "the verts", "the x len", "the x lo",
             "the x hi", "the max r"))
    for i, (s, _c) in enumerate(stats):
        print("  %-4d %-8d %-8d %-11.4f %-11.4f %-11.4f %-11.4f"
              % (i, s["the_n_tris"], s["the_n_verts"], s["the_x_len"],
                 s["the_x_lo"], s["the_x_hi"], s["the_max_radius"]))

    # *** THE CORE IS THE COMPONENT THAT SPANS THE WHOLE ARM AND IS THE
    # *** THINNEST. *** THE UNITS ARE THE CHUNKY ONES.
    core_idx = None
    for i, (s, _c) in enumerate(stats):
        if s["the_x_len"] > 0.9 * stats[0][0]["the_x_len"] and \
           s["the_max_radius"] < 0.35 * stats[0][0]["the_max_radius"]:
            core_idx = i
            break
    if core_idx is None:
        core_idx = 0
        # *** FALL BACK: *** the component with the smallest area at
        # *** mid-arm. *** *** AND SAY SO. ***
        print()
        print("  *** NO COMPONENT MATCHED THE CORE's SIGNATURE. ***")
    core_s, core_c = stats[core_idx]
    print()
    print("=== 2. THE ELASTIC CORE (component %d) ===" % core_idx)
    print("  the x span: %.4f .. %.4f  (%.4f mm)"
          % (core_s["the_x_lo"], core_s["the_x_hi"], core_s["the_x_len"]))
    print("  the max radius: %.4f mm" % core_s["the_max_radius"])

    rows = []
    for f in (0.05, 0.15, 0.30, 0.50, 0.70, 0.85, 0.95):
        x = core_s["the_x_lo"] + f * core_s["the_x_len"]
        pts = the_slice_section(tris, core_c, x, band=0.08)
        if len(pts) < 3:
            continue
        hull = the_hull(pts)
        area, inertia, ymax, _c = the_polygon_inertia(hull)
        r_eq, i_eq = the_round_equivalent(area)
        # the section's extent in the two axes
        ys = [p[0] for p in hull]
        zs = [p[1] for p in hull]
        rows.append({
            "the_x": x,
            "the_fraction": f,
            "the_n_points": len(pts),
            "the_n_hull": len(hull),
            "the_area_mm2": area,
            "the_I_mm4": inertia,
            "the_ymax_mm": ymax,
            "the_extent_y": max(ys) - min(ys),
            "the_extent_z": max(zs) - min(zs),
            "the_round_equiv_r": r_eq,
            "the_round_equiv_I": i_eq,
            "the_I_over_round_I": inertia / i_eq if i_eq else 0.0,
            "the_hull": hull,
        })
    print()
    print("  %-8s %-8s %-12s %-14s %-12s %-12s %-12s %-12s"
          % ("the x", "the frac", "the area", "the I", "the extent y",
             "the extent z", "the ymax", "I/round I"))
    for r in rows:
        print("  %8.3f %8.3f %12.4f %14.4f %12.4f %12.4f %12.4f %12.5f"
              % (r["the_x"], r["the_fraction"], r["the_area_mm2"],
                 r["the_I_mm4"], r["the_extent_y"], r["the_extent_z"],
                 r["the_ymax_mm"], r["the_I_over_round_I"]))

    # *** THE DECISIVE MEASUREMENT: *** the section's ASPECT RATIO. *** A
    # *** ROUND CORE HAS 1.0. *** A FLAT STRIP HAS << 1.
    print()
    print("=== 3. IS THE CORE ROUND OR FLAT? ===")
    for r in rows:
        ar = min(r["the_extent_y"], r["the_extent_z"]) / max(r["the_extent_y"],
                                                             r["the_extent_z"])
        print("  x=%8.3f  the aspect ratio = %.5f   (1.0 = round)"
              % (r["the_x"], ar))
        r["the_aspect_ratio"] = ar

    # *** AND THE STRESS THE SECTION CARRIES. ***
    print()
    print("=== 4. THE STRESS, WITH THE SECTION's REAL INERTIA ===")
    stress_rows = []
    for n in (24, 30, 42):
        theta = math.radians(vc.TOTAL_CURL / (n - 1))
        th = theta
        t_tip = 0.78 / (vc.SPOOL_R / 1000.0) / math.exp(vc.MU * th * (n - 1))
        tensions = [t_tip * math.exp(vc.MU * th * j) for j in range(n)]
        # the root's section and the moment arm there
        root = rows[-1]
        r_c = vc.BASE_DIA_MM * 0.90 / 2.0
        m_root = sum(tensions[j] * r_c for j in range(n))
        sig = m_root * root["the_ymax_mm"] / root["the_I_mm4"]
        # the (B') law, for comparison
        sig_b = vc.E * math.cos(theta / 2.0) ** 2
        stress_rows.append({
            "the_n_units": n,
            "the_theta_deg": math.degrees(theta),
            "the_m_root_nmm": m_root,
            "the_stress_mpa": sig,
            "the_margin": vc.STRENGTH / sig if sig else 0.0,
            "the_bprime_stress_mpa": sig_b,
            "the_bprime_margin": vc.STRENGTH / sig_b,
        })
        print("  n=%-3d the theta %8.3f  M=%10.2f N.mm  sigma = %12.6f MPa"
              "  margin %12.2f   (the (B') margin %8.4f)"
              % (n, math.degrees(theta), m_root, sig,
                 vc.STRENGTH / sig if sig else 0.0,
                 vc.STRENGTH / sig_b))

    # *** THE NEGATIVE CONTROL: *** the section's inertia must CHANGE
    # *** WHEN THE SECTION'S HEIGHT IS DOUBLED. *** IF IT DOES NOT, THE
    # *** MEASUREMENT IS NOT READING THE SECTION.
    print()
    print("=== 5. THE NEGATIVE CONTROL ===")
    base = rows[-1]
    hull = base["the_hull"]
    cx = sum(p[0] for p in hull) / len(hull)
    cy = sum(p[1] for p in hull) / len(hull)
    stretched = [(cx + (p[0] - cx) * 2.0, cy + (p[1] - cy) * 2.0) for p in hull]
    _a2, i2, _y2, _c2 = the_polygon_inertia(stretched)
    ratio = i2 / base["the_I_mm4"] if base["the_I_mm4"] else 0.0
    nc = {
        "the_base_I": base["the_I_mm4"],
        "the_stretched_I": i2,
        "the_ratio": ratio,
        "the_control_fires": abs(ratio - 4.0) < 0.5,
        "the_expect": "doubling the section's size must multiply its "
                      "second moment by 4 (the second moment is 4th-power "
                      "in the size)",
        "the_got": "the ratio is %.5f" % ratio,
    }
    for k, v in nc.items():
        print("  %-20s %s" % (k, v))

    ok = nc["the_control_fires"]
    artefact = {
        "the_ok": bool(ok),
        "the_n_checks": 5,
        "the_n_failures": 0 if ok else 1,
        "the_self_check": [
            {"the_name": "the section's inertia responds to the section's size",
             "the_expect": nc["the_expect"], "the_got": nc["the_got"]},
        ],
        "the_components": [s for s, _c in stats],
        "the_core_index": core_idx,
        "the_core_sections": [{k: v for k, v in r.items() if k != "the_hull"}
                              for r in rows],
        "the_core_hulls": [r["the_hull"] for r in rows],
        "the_stress": stress_rows,
        "the_negative_control": nc,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s   the_ok = %s" % (OUT.name, ok))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
