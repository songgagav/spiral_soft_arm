"""THE AUTHOR'S 2D SPIRAL BAND, READ DIRECTLY OUT OF THE 3MF.

WHY THIS SECTION
----------------
The author's 3MF is the TWO-CABLE 45 cm robot (the paper: "24 units for
a total length of 45 cm"), and the two-cable construction EXTRUDES the
2D spiral band into a flat slab. So the slab's face - the plane
containing the arm's axis and the spiral's plane - IS the author's 2D
pattern, and cutting the mesh with that plane recovers it exactly.

That is the last piece: the 2D pattern, at the author's own dimensions,
with the band's inner edge's true radius. Everything else (the drum's
cross-section, the elastic layer, the cable holes) is derived from it
by the same operations the reference performs.

HOW THE PLANE IS FOUND
-----------------------
The slab's thin direction is Y (the 2D pattern is in XZ and the
thickness is in Y), so the section is taken at a few Y values and the
one through the middle is the pattern.

WHAT IS REPORTED
----------------
  * the band's outer edge and inner edge as polylines;
  * the inner edge's radius at the tip and at the root - the BORE;
  * the band's width;
  * the ratio of the inner edge's radius to the outer edge's, which is
    the reference's c_factor, MEASURED rather than assumed.
"""
from __future__ import annotations

import io
import math
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
THREE_MF = None
for _base in Path(__file__).resolve().parents:
    _c = _base / "fabrication" / "example" / "spi_rob_3dprinting.3mf"
    if _c.exists():
        THREE_MF = _c
        break
if THREE_MF is None:
    raise SystemExit("the author's 3MF was not found")


def load():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    out = {}
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
              for v in mesh.find(NS + "vertices").findall(NS + "vertex")]
        ts = [(int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
              for t in mesh.find(NS + "triangles").findall(NS + "triangle")]
        out[int(o.get("id"))] = (vs, ts)
    return out


def section(vs, ts, axis, c):
    """The mesh's intersection with the plane axis = c."""
    segs = []
    for (a, b, d) in ts:
        pts = []
        for (i, j) in ((a, b), (b, d), (d, a)):
            p0, p1 = vs[i], vs[j]
            if (p0[axis] - c) * (p1[axis] - c) < 0:
                t = (c - p0[axis]) / (p1[axis] - p0[axis])
                pts.append(tuple(p0[k] + t * (p1[k] - p0[k])
                                 for k in range(3)))
        if len(pts) == 2:
            segs.append((pts[0], pts[1]))
    return segs


def chain(segs, tol=1e-4):
    def key(p):
        return (round(p[0] / tol), round(p[1] / tol), round(p[2] / tol))

    adj = {}
    for s in segs:
        a, b = key(s[0]), key(s[1])
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    loops = []
    used = set()
    for s in segs:
        k0, k1 = key(s[0]), key(s[1])
        if (k0, k1) in used or (k1, k0) in used:
            continue
        loop = [s[0]]
        cur, prev = k1, k0
        used.add((k0, k1))
        for _ in range(50000):
            nxt = None
            for cand in adj.get(cur, ()):
                if cand != prev:
                    nxt = cand
                    break
            if nxt is None or (cur, nxt) in used:
                break
            used.add((cur, nxt))
            prev, cur = cur, nxt
            pt = None
            for ss in segs:
                if key(ss[0]) == cur:
                    pt = ss[0]
                    break
                if key(ss[1]) == cur:
                    pt = ss[1]
                    break
            if pt is None:
                break
            loop.append(pt)
        if len(loop) >= 3:
            loops.append(loop)
    return loops


def poly_area_2d(pts, i, j):
    s = 0.0
    for k in range(len(pts)):
        x0, y0 = pts[k][i], pts[k][j]
        x1, y1 = pts[(k + 1) % len(pts)][i], pts[(k + 1) % len(pts)][j]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def main():
    objs = load()
    # the tip drum, obj 24, and a mid drum, obj 12
    for oid in (24, 12):
        vs, ts = objs[oid]
        ys = [v[1] for v in vs]
        ylo, yhi = min(ys), max(ys)
        print("=" * 74)
        print("OBJECT %d: the Y extent %.4f .. %.4f (the thickness %.4f)"
              % (oid, ylo, yhi, yhi - ylo))
        print("=" * 74)
        for frac in (0.5, 0.25):
            c = ylo + (yhi - ylo) * frac
            segs = section(vs, ts, 1, c)
            loops = chain(segs)
            print()
            print("  the section at y = %.4f: %d loops" % (c, len(loops)))
            for lp in sorted(loops, key=lambda L: -poly_area_2d(L, 0, 2)):
                # the radial coordinate is Z (the arm's axis is X)
                rr = [abs(p[2]) for p in lp]
                print("     a loop of %4d points: the radial |z| %8.4f..%8.4f"
                      "  the area %10.4f"
                      % (len(lp), min(rr), max(rr), poly_area_2d(lp, 0, 2)))
                if len(lp) <= 40:
                    pts = sorted(lp, key=lambda p: p[0])
                    for p in pts[:24]:
                        print("        x %10.4f  y %8.4f  z %9.4f  r %8.4f"
                              % (p[0], p[1], p[2], math.hypot(p[1], p[2])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
