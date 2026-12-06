"""The AUTHOR's drum: its full radial profile along the axis.

The end face of object 12 has only FOUR vertices (r = 6.373 at 78/282
deg, r = 9.085 at 140/220 deg). That is neither a disc nor a
hexagonal annulus, so the end face must be a quadrilateral - which
would mean these objects are not what I assumed.

This dumps, for one object, every station's vertex radii and angles,
so the shape is read off the data rather than guessed.
"""
from __future__ import annotations

import io
import math
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
THREE_MF = "spi_rob_3dprinting.3mf"


def main():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    data = {}
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = [
            (float(v.get("x")), float(v.get("y")), float(v.get("z")))
            for v in mesh.find(NS + "vertices").findall(NS + "vertex")
        ]
        ts = [
            (int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
            for t in mesh.find(NS + "triangles").findall(NS + "triangle")
        ]
        data[int(o.get("id"))] = (vs, ts)

    for oid in (12, 1, 25):
        vs, ts = data[oid]
        ext = [(max(p[a] for p in vs) - min(p[a] for p in vs), a) for a in (0, 1, 2)]
        ext.sort(reverse=True)
        L, ax = ext[0]
        others = [a for a in (0, 1, 2) if a != ax]
        lo = min(p[ax] for p in vs)
        print()
        print("=== object %d: L=%.2f axis %s, %d verts %d tris"
              % (oid, L, "XYZ"[ax], len(vs), len(ts)))
        print("   all distinct radii (mm): %s"
              % ", ".join("%.3f" % r for r in sorted(
                  {round(math.hypot(p[others[0]], p[others[1]]), 3) for p in vs})))
        nb = 14
        for b in range(nb):
            a0 = lo + L * b / nb
            a1 = lo + L * (b + 1) / nb
            band = [p for p in vs if a0 <= p[ax] < a1]
            if not band:
                continue
            items = sorted(
                (math.hypot(p[others[0]], p[others[1]]),
                 math.degrees(math.atan2(p[others[1]], p[others[0]])) % 360.0)
                for p in band
            )
            groups = []
            for r, a in items:
                if groups and abs(r - groups[-1][0]) < 2e-3:
                    groups[-1][1].append(round(a))
                else:
                    groups.append([r, [round(a)]])
            print("   x %8.3f..%8.3f  n=%3d  " % (a0, a1, len(band))
                  + " | ".join("r=%.3f n=%d @%s"
                               % (r, len(ang), ",".join(str(x) for x in ang[:8]))
                               for r, ang in groups))
    return 0


if __name__ == "__main__":
    sys.exit(main())
