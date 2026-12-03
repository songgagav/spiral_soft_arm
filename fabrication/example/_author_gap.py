"""Measure the AUTHOR's real unit geometry from the 3MF.

Three questions, all of which decide the connector design:

  1. ARE THE DRUMS TILED ALONG THE ARM, AND WHAT IS THE GAP? The
     paper calls the gap a first-class parameter ("SR- and SR+ are
     variants ... obtained by decreasing/increasing the gaps by 10
     degrees"), and the user has no printed data for it, so it has to
     come from the author's own file.

  2. DOES A DRUM HAVE MATERIAL AT ITS END FACES? The reference code's
     2D unit has its inner vertices at y = 0, so revolving it gives a
     drum that pinches to r = 0 at the joint plane - nothing for a
     connector to grip. If the author's real drums are annular instead
     (an inner hole of radius r = a*e^(b*theta)), the connector can
     live at the unit boundary.

  3. WHAT IS THE CROSS-SECTION AT THE END FACE? Vertices, radii and
     angles, so the connector's flat can be placed on real material.

Run from the fabrication/example directory.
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


def load():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    out = []
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = [
            (float(v.get("x")), float(v.get("y")), float(v.get("z")))
            for v in mesh.find(NS + "vertices").findall(NS + "vertex")
        ]
        out.append((int(o.get("id")), vs))
    return out


def main():
    objs = load()
    print("=== 1. the objects' place along the arm ===")
    rows = []
    for oid, vs in objs:
        ext = [(max(p[a] for p in vs) - min(p[a] for p in vs), a) for a in (0, 1, 2)]
        ext.sort(reverse=True)
        L, ax = ext[0]
        others = [a for a in (0, 1, 2) if a != ax]
        lo = min(p[ax] for p in vs)
        hi = max(p[ax] for p in vs)
        rmax = max(math.hypot(p[others[0]], p[others[1]]) for p in vs)
        rows.append((oid, L, ax, lo, hi, rmax, others))
    # the longest is the elastic axis
    axis = max(rows, key=lambda r: r[1])
    print("   the elastic axis: object %d, axis %s, x %.3f..%.3f"
          % (axis[0], "XYZ"[axis[2]], axis[3], axis[4]))
    drums = [r for r in rows if r[0] != axis[0]]
    drums.sort(key=lambda r: -r[4])   # root-most first
    print()
    print("   obj      L      x_lo     x_hi    r_max   gap_to_next")
    prev_hi = None
    for (oid, L, ax, lo, hi, rmax, others) in drums:
        gap = "" if prev_hi is None else "%.3f" % (prev_hi - lo)
        print("   %3d %7.2f %9.3f %9.3f %8.3f   %s"
              % (oid, L, lo, hi, rmax, gap))
        prev_hi = hi

    print()
    print("=== 2/3. the end face of a mid-arm drum (object 12) ===")
    target = [r for r in drums if r[0] == 12][0]
    oid, L, ax, lo, hi, rmax, others = target
    vs = dict(objs)[oid]
    for label, station in (("TIP ", lo), ("ROOT", hi)):
        tol = max(0.05, L * 0.01)
        band = [p for p in vs if abs(p[ax] - station) <= tol]
        print("  %s station %.3f  (band +-%.3f, %d verts)"
              % (label, station, tol, len(band)))
        items = []
        for p in band:
            u = p[others[0]]
            v = p[others[1]]
            items.append((math.hypot(u, v), math.degrees(math.atan2(v, u)) % 360.0))
        items.sort()
        # group by radius
        groups = []
        for r, a in items:
            if groups and abs(r - groups[-1][0]) < 1e-3:
                groups[-1][1].append(a)
            else:
                groups.append([r, [a]])
        for r, angs in groups:
            angs = sorted(angs)
            print("      r=%8.3f  n=%3d  angles %s"
                  % (r, len(angs),
                     " ".join("%.0f" % a for a in angs[:12])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
