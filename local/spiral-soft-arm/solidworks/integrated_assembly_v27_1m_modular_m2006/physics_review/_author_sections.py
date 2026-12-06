"""THE AUTHOR'S DRUM, IN CROSS-SECTION. The last piece of the puzzle.

WHY
---
The measurements so far have established, for the author's 45 cm /
24-unit robot:

  * 24 separate drum parts + 1 separate object 25;
  * the drums' lengths sum to EXACTLY 464.0821 mm;
  * adjacent drums' outer radii MATCH EXACTLY at the joint;
  * the drums' outer radius DIPS IN the middle (obj 24: 4.8477 at the
    end planes, 3.41 at the middle) and the minimum radius is ~1.81;
  * object 25's radius at its ends equals the ENVELOPE's radius
    (4.8477 = the tip's radius, 25.11 = the root's radius) but its
    volume (40 866 mm^3) is 10x too small for a solid cone.

None of that has been reconciled. This script computes the TRUE cross
section of a drum - by intersecting the mesh with a plane and chaining
the intersection segments into a polygon - so the shape is read off
the geometry instead of inferred from vertex statistics.

And it does the same for object 25, whose 10 vertices make it a
sector/blade rather than a cone.

The output is the (y, z) polygon at each station. For a solid of
revolution about X, that polygon should be a circle or an annulus; for
a prism, a constant polygon; for a "wedge", a sector.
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


def section(vs, ts, c):
    """The intersection of the mesh with the plane x = c, as a set of
    segments in the (y, z) plane."""
    segs = []
    for (a, b, d) in ts:
        pts = []
        # the edge crossings
        edges = ((a, b), (b, d), (d, a))
        for (i, j) in edges:
            p0, p1 = vs[i], vs[j]
            if (p0[0] - c) * (p1[0] - c) < 0:
                t = (c - p0[0]) / (p1[0] - p0[0])
                pts.append((p0[1] + t * (p1[1] - p0[1]),
                            p0[2] + t * (p1[2] - p0[2])))
        if len(pts) == 2:
            segs.append((pts[0], pts[1]))
    return segs


def chain(segs, tol=1e-6):
    """Chain the segments into loops."""
    def key(p):
        return (round(p[0] / tol), round(p[1] / tol))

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
        # walk
        loop = [s[0]]
        cur, prev = k1, k0
        used.add((k0, k1))
        for _ in range(10000):
            nxt = None
            for cand in adj.get(cur, ()):
                if cand == prev:
                    continue
                nxt = cand
                break
            if nxt is None:
                break
            if (cur, nxt) in used:
                break
            used.add((cur, nxt))
            prev, cur = cur, nxt
            # find the actual point
            pt = None
            for ss in segs:
                if key(ss[0]) == cur or key(ss[1]) == cur:
                    pt = ss[0] if key(ss[0]) == cur else ss[1]
                    break
            if pt is None:
                break
            loop.append(pt)
        if len(loop) >= 3:
            loops.append(loop)
    return loops


def poly_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def describe(loop):
    rs = [math.hypot(y, z) for y, z in loop]
    angs = sorted(math.degrees(math.atan2(z, y)) % 360.0 for y, z in loop)
    return {
        "n": len(loop),
        "r_min": min(rs), "r_max": max(rs),
        "area": poly_area(loop),
        "angles": angs,
    }


def main():
    objs = load()

    for oid, xs in ((24, (None, 0.0, None)), (25, (None,))):
        vs, ts = objs[oid]
        lo = min(v[0] for v in vs)
        hi = max(v[0] for v in vs)
        print("=" * 74)
        print("OBJECT %d   x %.4f .. %.4f   (L = %.4f)   %d verts, %d tris"
              % (oid, lo, hi, hi - lo, len(vs), len(ts)))
        print("=" * 74)
        if oid == 24:
            stations = [lo + 0.02 * (hi - lo), 0.5 * (lo + hi),
                        lo + 0.98 * (hi - lo)]
        else:
            stations = [lo + 0.02 * (hi - lo), 0.5 * (lo + hi),
                        lo + 0.98 * (hi - lo)]
        for c in stations:
            segs = section(vs, ts, c)
            loops = chain(segs)
            print()
            print("  the section at x = %.4f: %d segments, %d loops"
                  % (c, len(segs), len(loops)))
            for lp in sorted(loops, key=poly_area, reverse=True):
                d = describe(lp)
                print("     a loop of %4d points: r %8.4f..%8.4f"
                      "  the area %10.4f mm^2"
                      % (d["n"], d["r_min"], d["r_max"], d["area"]))
                if d["n"] <= 24:
                    print("        the angles: %s"
                          % ", ".join("%.2f" % a for a in d["angles"]))
        print()

    # the volume of obj 25 against the candidate shapes
    vs, ts = objs[25]
    vol = 0.0
    for (a, b, c) in ts:
        p0, p1, p2 = vs[a], vs[b], vs[c]
        vol += (
            p0[0] * (p1[1] * p2[2] - p2[1] * p1[2])
            - p1[0] * (p0[1] * p2[2] - p2[1] * p0[2])
            + p2[0] * (p0[1] * p1[2] - p1[1] * p0[2])
        ) / 6.0
    print("object 25's volume: %.1f mm^3" % abs(vol))
    L = 464.0821
    r0, r1 = 4.8477, 25.1100
    print("  a solid cone frustum would be %.1f mm^3"
          % (math.pi * L / 3 * (r0 * r0 + r0 * r1 + r1 * r1)))
    print("  a cone of a 60 deg sector would be %.1f mm^3"
          % (math.pi * L / 3 * (r0 * r0 + r0 * r1 + r1 * r1) / 6.0))
    print("  -> the measured volume is %.4f of the full cone"
          % (abs(vol) / (math.pi * L / 3 * (r0 * r0 + r0 * r1 + r1 * r1))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
