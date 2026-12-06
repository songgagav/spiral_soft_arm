"""WHAT ARE THE AUTHOR'S PARTS, EXACTLY?

The previous measurements showed the end face of a drum has only FOUR
vertices, at two radii (object 12: r = 6.373 at 78/282 deg and
r = 9.085 at 140/220 deg). That is not what a surface of revolution
gives - a revolved solid's end face is an annulus, which tessellates
into many vertices.

Four vertices at two radii is a QUADRILATERAL cross-section. So the
question is: is each drum

  (A) a REVOLUTION about the arm's axis - the reference's
      `_build_unfold_polygons` trapezoid revolved, giving a bicone
      that pinches to r = 0 at the joint planes; or
  (B) a PRISM - a quadrilateral cross-section swept along the axis,
      giving a drum with flat, non-zero-radius end faces.

This decides the connector: under (A) there is nothing at the joint
plane to grip, so the connector must live inside a unit's barrel; under
(B) the connector can live at the unit boundary, which is far better
and is what the paper's "four parts assembled using dovetail
connectors" implies.

THE DECISIVE TESTS
------------------
1. THE RADIUS PROFILE ALONG THE AXIS. A prism has a constant cross
   section; a revolved bicone has the radius peaking mid-part and
   falling to ~0 at the ends.

2. THE NUMBER OF DISTINCT RADII AT A MID STATION. A prism's section
   has a handful of distinct radii (the polygon's corners); a
   revolution's section has vertices all at ONE radius.

3. THE CIRCULARITY TEST. For a revolution about X, every vertex's
   radius from the X axis is a function of x alone, and a mid
   station's vertices are evenly spread in angle. For a prism, the
   mid station's vertices are a rigid copy of the end ones.

4. THE VOLUME. Measured from the mesh, against the volume the two
   candidate solids would have.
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
    _cand = _base / "fabrication" / "example" / "spi_rob_3dprinting.3mf"
    if _cand.exists():
        THREE_MF = _cand
        break
if THREE_MF is None:
    raise SystemExit("the author's 3MF was not found")


def load():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    out = []
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = mesh.find(NS + "vertices").findall(NS + "vertex")
        ts = mesh.find(NS + "triangles").findall(NS + "triangle")
        verts = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
                 for v in vs]
        tris = [(int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
                for t in ts]
        out.append((int(o.get("id")), verts, tris))
    return out


def frame(verts):
    axes = list(zip(*verts))
    ext = [(max(a) - min(a), i) for i, a in enumerate(axes)]
    ext.sort(reverse=True)
    L, ai = ext[0]
    o1 = (ai + 1) % 3
    o2 = (ai + 2) % 3
    lo = min(a[ai] for a in axes)
    hi = max(a[ai] for a in axes)
    return L, ai, o1, o2, lo, hi


def main():
    objs = load()
    print("the author's 3MF: %s" % THREE_MF.name)
    print("the objects: %d" % len(objs))
    print()

    for oid, verts, tris in objs:
        if not verts:
            continue
        L, ai, o1, o2, lo, hi = frame(verts)
        ax = [v[ai] for v in verts]
        rs = [math.hypot(v[o1], v[o2]) for v in verts]

        # --- 1. the radius profile -------------------------------------
        nb = 12
        buckets = [[] for _ in range(nb)]
        for v, r in zip(verts, rs):
            f = (v[ai] - lo) / L if L > 0 else 0.0
            buckets[min(nb - 1, int(f * nb))].append(r)
        prof = []
        for b in buckets:
            if b:
                prof.append("%6.2f/%-6.2f" % (min(b), max(b)))
            else:
                prof.append("  ----      ")

        # --- 2. the distinct radii at the mid station --------------------
        band = [r for v, r in zip(verts, rs)
                if lo + 0.48 * L < v[ai] < lo + 0.52 * L]
        distinct = sorted(set(round(r, 4) for r in band))

        # --- 3. the mid station's vertices in polar ---------------------
        mid = []
        for v, r in zip(verts, rs):
            if lo + 0.48 * L < v[ai] < lo + 0.52 * L:
                mid.append((r, math.degrees(math.atan2(v[o2], v[o1])), v[ai]))
        mid.sort()

        # --- 4. the mesh volume ------------------------------------------
        vol = 0.0
        for (a, b, c) in tris:
            p0, p1, p2 = verts[a], verts[b], verts[c]
            vol += (
                p0[0] * (p1[1] * p2[2] - p2[1] * p1[2])
                - p1[0] * (p0[1] * p2[2] - p2[1] * p0[2])
                + p2[0] * (p0[1] * p1[2] - p1[1] * p0[2])
            ) / 6.0

        print("obj %-3d  L=%8.3f  the mesh volume = %10.3f mm^3" % (oid, L, vol))
        print("        the radius band by station (min/max):")
        for i in range(nb):
            print("          %2d  %s" % (i, prof[i]))
        print("        the mid station: %d verts, %d distinct radii: %s"
              % (len(mid), len(distinct),
                 ", ".join("%.4f" % d for d in distinct[:8])))
        for r, ang, x in mid[:12]:
            print("          r %9.4f  ang %8.2f  x %9.4f" % (r, ang, x))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
