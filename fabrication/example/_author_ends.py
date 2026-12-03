"""Does the AUTHOR's drum have material at its end faces?

This is the question that decides where a connector can go.

The reference code's 2D unit has its two inner vertices at y = 0, and
revolving that gives a drum that PINCHES TO r = 0 at both end planes.
If the author's real printed drums pinch the same way, then there is
nothing at the joint plane for a connector to grip, and the connector
has to live INSIDE a unit's barrel, on the polygon's flat.

If instead the author's drums are full-diameter discs at their ends,
the connector can live at the unit boundary, which is much better.

This measures it from the author's own 3MF: for each object, the
vertex ring at the extreme axial station, and its radius distribution.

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


def main():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))

    for o in root.iter(NS + "object"):
        oid = int(o.get("id"))
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = [
            (float(v.get("x")), float(v.get("y")), float(v.get("z")))
            for v in mesh.find(NS + "vertices").findall(NS + "vertex")
        ]
        if not vs:
            continue
        ext = [(max(p[a] for p in vs) - min(p[a] for p in vs), a) for a in (0, 1, 2)]
        ext.sort(reverse=True)
        L, ax = ext[0]
        others = [a for a in (0, 1, 2) if a != ax]
        lo = min(p[ax] for p in vs)
        hi = max(p[ax] for p in vs)

        # the extreme stations, with a tolerance
        tol = max(0.02, L * 2e-4)
        ends = []
        for label, target in (("TIP ", lo), ("ROOT", hi)):
            band = [p for p in vs if abs(p[ax] - target) <= tol]
            rs = sorted(math.hypot(p[others[0]], p[others[1]]) for p in band)
            if not rs:
                ends.append((label, None))
                continue
            ends.append(
                (
                    label,
                    {
                        "n": len(rs),
                        "r_min": rs[0],
                        "r_max": rs[-1],
                        "r_mid": rs[len(rs) // 2],
                        "L": L,
                    },
                )
            )

        # is this a drum (long, roughly cylindrical) or the elastic part?
        rmax = max(math.hypot(p[others[0]], p[others[1]]) for p in vs)
        print(
            "obj %2d  L=%8.2f  r_max=%8.3f  L/2rmax=%5.2f  | "
            % (oid, L, rmax, L / (2 * rmax) if rmax else 0)
            + "  ".join(
                "%s n=%5s r=[%.3f..%.3f] mid=%.3f"
                % (lab, d["n"], d["r_min"], d["r_max"], d["r_mid"])
                if d
                else "%s  (none)" % lab
                for lab, d in ends
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
