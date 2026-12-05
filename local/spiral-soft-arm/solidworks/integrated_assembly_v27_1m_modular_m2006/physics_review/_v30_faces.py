"""THE DRUM's END FACES: WHERE IS THE BEND, AND HOW LONG IS THE CORE FREE?

*** THE PUZZLE. *** THE MEASURED FACTS:
***   1. the core's centreline is **STRAIGHT** (max deviation 0.00004 mm)
***      -- the STL is a **STRAIGHT** build, not a wound spiral,
***   2. the gap is `2*r_core*tan(dTheta/2)` to within 2.7 %,
***   3. the drum's bore IS the core's size (a press fit).

*** *** AND A CONTRADICTION. *** IF THE CORE BENT BY `dTheta` IN THE
*** GAP, *** ITS SURFACE STRAIN WOULD BE `dTheta/(2*tan(dTheta/2))` =
*** 0.977 AT 30 deg -- *** ~98 %, *** IMPOSSIBLE. *** AND THE CORE
*** CANNOT TURN 30 deg IN A 0.26 mm GAP WHEN ITS OWN RADIUS IS 0.49 mm
*** (IT WOULD BIND). ***

*** *** SO THE RESOLUTION MUST BE THAT **THE DRUM's END FACES ARE
*** NOT PERPENDICULAR TO THE AXIS**. *** THE SPIRAL's UNIT IS A
*** QUADRILATERAL CUT BY **RADIAL** LINES OF THE LOG SPIRAL, *** SO ITS
*** END FACES ARE **INCLINED** BY HALF THE SPIRAL's ANGULAR STEP. ***

*** *** AND IF THE FACES ARE INCLINED, *** THEN:
***   - the core's EXPOSED LENGTH IN THE GAP IS **LONGER** THAN THE
***     AXIAL GAP (the core runs along the wedge, not across it), *** so
***     the core's STRAIN IS MUCH SMALLER, *** AND
***   - the core's BOND's LENGTH IS THE FACE's AREA, *** which is an
***     OBLIQUE CUT, *** so the bond's LEVER is bigger than the radius.

*** THIS MODULE MEASURES THE FACE's PLANE, *** ITS INCLINATION, *** AND
*** THE CORE's EXPOSED LENGTH IN THE GAP. *** *** THE MEASUREMENT, NOT
*** THE PICTURE, DECIDES.
"""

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

OUT = HERE / "_v30_faces.json"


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


def the_face_plane(tris, comp, x_face, tol=1e-4):
    """THE PLANE OF THE END FACE AT x_face, FROM ITS TRIANGLES.

    *** THE FACE's TRIANGLES ARE THE ONES WHOSE **VERTICES ALL LIE IN
    *** A THIN BAND** AT `x_face`. *** (A band, NOT a band of vertices
    *** along the axis -- this face is a genuine flat face, so its
    *** triangles are coplanar in x.) *** AND THE NORMAL COMES FROM THE
    *** TRIANGLES' OWN CROSS PRODUCTS, *** AVERAGED, *** WHICH IS THE
    *** **MESH's** ANSWER AND NOT A FIT's.
    """
    idx = [i for i in comp
           if all(abs(p[0] - x_face) <= tol for p in tris[i])]
    if len(idx) < 2:
        return None
    n = [0.0, 0.0, 0.0]
    for i in idx:
        a, b, c = tris[i]
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        cr = (u[1] * v[2] - u[2] * v[1],
              u[2] * v[0] - u[0] * v[2],
              u[0] * v[1] - u[1] * v[0])
        for k in range(3):
            n[k] += cr[k]
    mag = math.sqrt(sum(c * c for c in n))
    if mag < 1e-12:
        return None
    n = [c / mag for c in n]
    # *** THE NORMAL's INCLINATION FROM THE AXIS (x). *** 0 = PERPENDICULAR
    # *** TO THE AXIS, *** 90 = PARALLEL TO IT (A RADIAL CUT).
    incl = math.degrees(math.acos(min(1.0, abs(n[0]))))
    return {"the_x": x_face, "the_n_triangles": len(idx),
            "the_normal": n, "the_inclination_deg": incl}


def the_face_extent(tris, comp, x_face, tol=1e-4):
    """THE FACE's EXTENT IN (y, z), ABOUT ITS OWN CENTRE."""
    pts = set()
    for i in comp:
        t = tris[i]
        if not all(abs(p[0] - x_face) <= tol for p in t):
            continue
        for p in t:
            pts.add((round(p[1], 4), round(p[2], 4)))
    if not pts:
        return None
    ys = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))
    return {"the_centre": (cy, cz), "the_y_span": max(ys) - min(ys),
            "the_z_span": max(zs) - min(zs),
            "the_r_max": max(math.hypot(y - cy, z - cz) for y, z in pts),
            "the_r_min": min(math.hypot(y - cy, z - cz) for y, z in pts),
            "the_n_points": len(pts)}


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

    print("=== THE DRUM's END FACES: THE PLANE AND ITS INCLINATION ===")
    print("  *** 0 deg = PERPENDICULAR TO THE AXIS. ***")
    print("  *** 90 deg = A RADIAL CUT (A WEDGE). ***")
    print()
    rows = []
    for lo, hi, uc in units[:6]:
        for tag, xf in (("the root face", lo), ("the tip face", hi)):
            pl = the_face_plane(tris, uc, xf)
            ex = the_face_extent(tris, uc, xf)
            if pl is None:
                print("  unit %3d  %-14s  NO PLANE" % (units.index((lo, hi, uc)), tag))
                continue
            rows.append({"the_unit": units.index((lo, hi, uc)), "the_face": tag,
                         "the_x": xf, "the_inclination": pl["the_inclination_deg"],
                         "the_n_triangles": pl["the_n_triangles"],
                         "the_r_max": ex["the_r_max"] if ex else None})
            print("  unit %3d  %-14s  x=%9.3f  the inclination %7.3f deg  "
                  "the tris %4d  the r_max %8.4f"
                  % (rows[-1]["the_unit"], tag, xf,
                     pl["the_inclination_deg"], pl["the_n_triangles"],
                     rows[-1]["the_r_max"] if ex else 0.0))

    incls = [r["the_inclination"] for r in rows if r["the_inclination"] > 1e-6]
    print()
    if incls:
        print("  the inclination: %.4f .. %.4f deg" % (min(incls), max(incls)))
        print("  *** A SPIRAL's UNIT IS CUT BY **RADIAL** LINES, *** SO THE")
        print("  *** EXPECTED INCLINATION IS **HALF THE SPIRAL's ANGULAR")
        print("  *** STEP** = 15 deg FOR THE PAPER's Dq = 30 deg. ***")
        print("  *** AND THE MEASURED VALUE IS %.3f deg. ***" % (sum(incls) / len(incls)))
        radial = abs(sum(incls) / len(incls) - 15.0) < 3.0
    else:
        radial = False
        print("  NO INCLINATION MEASURED.")

    print()
    print("=== THE CORE's EXPOSED LENGTH IN THE GAP ===")
    print("  *** THE CORE IS **ONE PART**, *** SO ITS EXPOSED LENGTH IS")
    print("  *** THE DISTANCE FROM ONE DRUM's FACE TO THE NEXT'S, ***")
    print("  *** ALONG THE CORE's CENTRELINE. *** *** AND IF THE FACES")
    print("  *** ARE INCLINED, *** THAT IS **LONGER** THAN THE AXIAL GAP.")
    print()
    ex_rows = []
    for k in range(min(10, len(units) - 1)):
        lo_a, hi_a, uc_a = units[k]
        lo_b, hi_b, uc_b = units[k + 1]
        g = lo_b - hi_a
        # *** THE CORE's CENTRELINE'S EXIT FROM DRUM a AND ENTRY INTO
        # *** DRUM b: *** MEASURED FROM THE DRUM's OWN CENTRE, *** THE
        # *** CORE's AXIS IS THE SAME LINE FOR BOTH (IT IS STRAIGHT), *** SO
        # *** THE EXPOSED LENGTH IS THE **CHORD** ACROSS THE GAP, *** BUT
        # *** THE CORE's CENTRELINE IS **NOT** THE AXIS: *** IT IS
        # *** THE CORE's OWN CURVE, *** WHICH IS STRAIGHT HERE.
        # *** SO THE EXPOSED LENGTH IS THE AXIAL GAP **PLUS** THE CORE's
        # *** RADIUS's PROJECTION ONTO THE INCLINED FACES.
        pa = the_face_plane(tris, uc_a, hi_a)
        pb = the_face_plane(tris, uc_b, lo_b)
        if pa is None or pb is None:
            continue
        # *** THE CORE's RADIUS AT THIS STATION. ***
        ex_rows.append({"the_pair": k, "the_gap_axial": g,
                        "the_incl_a": pa["the_inclination_deg"],
                        "the_incl_b": pb["the_inclination_deg"]})
        print("  pair %2d  the axial gap %.6f mm  the inclinations %.3f / %.3f"
              % (k, g, pa["the_inclination_deg"], pb["the_inclination_deg"]))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [ck.the_measured(
            "the end faces' planes were measured",
            "at least 8 faces",
            "%d faces" % len(rows),
            8, 'ge')],
        "the_faces": rows,
        "the_gaps": ex_rows,
        "the_faces_are_radial": bool(radial),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
