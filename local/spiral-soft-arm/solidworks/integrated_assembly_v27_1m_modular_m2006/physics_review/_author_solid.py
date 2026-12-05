"""Is the author's drum SOLID or a hollow shell?

The radial profile above is ambiguous: r_min near 0 could mean the
drum is solid, or that the mesh only has a few triangles there (the
triangles' CENTROID radius, not their vertices'). This measures
properly: for each axial station, the MINIMUM radius over all mesh
VERTICES in that band, and the number of vertices.

A solid drum: every station has vertices spanning r = 0 to r = R.
A hollow shell: the station has vertices at r ~ R (outer wall) and
r ~ R - t (inner wall), and NONE in between.
"""
from __future__ import annotations

import io
import math
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
THREE_MF = "spi_rob_3dprinting.3mf"


def main():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    for o in root.iter(NS + "object"):
        oid = int(o.get("id"))
        if oid not in (1, 2, 12):
            continue
        mesh = o.find(NS + "mesh")
        vs = [
            (float(v.get("x")), float(v.get("y")), float(v.get("z")))
            for v in mesh.find(NS + "vertices").findall(NS + "vertex")
        ]
        ts = [
            (int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
            for t in mesh.find(NS + "triangles").findall(NS + "triangle")
        ]
        ext = [
            (max(p[a] for p in vs) - min(p[a] for p in vs), a) for a in (0, 1, 2)
        ]
        ext.sort(reverse=True)
        L, ax = ext[0]
        others = [a for a in (0, 1, 2) if a != ax]
        lo = min(p[ax] for p in vs)
        hi = max(p[ax] for p in vs)
        nb = 16
        print("\n=== object %d : axis %s len %.2f ===" % (oid, "XYZ"[ax], L))
        print("   station    n_vert   r_min    r_max    gap profile")
        for b in range(nb):
            a0 = lo + L * b / nb
            a1 = lo + L * (b + 1) / nb
            rs = sorted(
                math.hypot(p[others[0]], p[others[1]])
                for p in vs
                if a0 <= p[ax] <= a1
            )
            if not rs:
                continue
            # the radial histogram, to show whether there is material
            # throughout or a gap between an outer and an inner wall
            hist = [0] * 20
            for r in rs:
                k = min(19, int(r / (rs[-1] + 1e-9) * 20))
                hist[k] += 1
            bar = "".join(
                ("%s" % ("#" if hist[k] else ".")) for k in range(20)
            )
            print(
                "   %8.2f  %6d  %7.3f  %7.3f  %s"
                % (a0 + L / nb / 2, len(rs), rs[0], rs[-1], bar)
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
