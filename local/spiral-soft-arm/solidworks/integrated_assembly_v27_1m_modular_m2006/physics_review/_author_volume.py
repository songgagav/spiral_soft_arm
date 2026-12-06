"""The author's OWN 1 m arm, measured from the published 3MF.

The 3MF has 25 objects: 24 drum units plus one elastic axis. Summing
the mesh volumes gives the author's arm's actual material volume, and
hence its mass in TPU 95A (density ~1.2 g/cm3) - which decides
whether this project's arm needs HOLLOWING at all.

This is the ground truth for the question "should the drums be solid?"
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


def mesh_volume(vs, ts) -> float:
    """The signed volume of a closed triangle mesh (divergence theorem)."""
    total = 0.0
    for i1, i2, i3 in ts:
        ax, ay, az = vs[i1]
        bx, by, bz = vs[i2]
        cx, cy, cz = vs[i3]
        total += (
            ax * (by * cz - bz * cy)
            - ay * (bx * cz - bz * cx)
            + az * (bx * cy - by * cx)
        )
    return total / 6.0


def main():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    rows = []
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
        if not vs or not ts:
            continue
        vol = mesh_volume(vs, ts)
        xs = [p[0] for p in vs]
        ys = [p[1] for p in vs]
        zs = [p[2] for p in vs]
        rows.append(
            {
                "id": int(o.get("id")),
                "volume_mm3": vol,
                "bbox": (
                    min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
                ),
                "tris": len(ts),
            }
        )

    rows.sort(key=lambda r: -r["volume_mm3"])
    print("object   volume cm3   bbox (x,y,z)          tris")
    for r in rows:
        b = r["bbox"]
        print(
            "  %3d  %10.3f   x[%8.2f,%8.2f] y[%8.2f,%8.2f] z[%8.2f,%8.2f]  %6d"
            % (
                r["id"],
                r["volume_mm3"] / 1000.0,
                b[0], b[1], b[2], b[3], b[4], b[5],
                r["tris"],
            )
        )

    # the units are the ones with a large extent; the last one (id 25)
    # is the elastic axis rod
    units = [r for r in rows if r["id"] != 25]
    axis = [r for r in rows if r["id"] == 25]
    total = sum(r["volume_mm3"] for r in units)
    print()
    print("author's unit solids : %d objects, %.2f cm3" % (len(units), total / 1000.0))
    print("author's elastic axis: %.4f cm3" % (axis[0]["volume_mm3"] / 1000.0 if axis else 0.0))
    print(
        "author's arm material: %.2f cm3 -> %.0f g in TPU 95A (1.2 g/cm3)"
        % ((total + (axis[0]["volume_mm3"] if axis else 0)) / 1000.0,
           (total + (axis[0]["volume_mm3"] if axis else 0)) / 1000.0 * 1.2)
    )

    # the arm's length, from the axial extent of the units
    if units:
        # the arm axis is the longest common direction; find it from the
        # union of the bboxes
        lo = [min(r["bbox"][0] for r in units), min(r["bbox"][2] for r in units),
              min(r["bbox"][4] for r in units)]
        hi = [max(r["bbox"][1] for r in units), max(r["bbox"][3] for r in units),
              max(r["bbox"][5] for r in units)]
        print("union bbox: %.2f..%.2f  %.2f..%.2f  %.2f..%.2f"
              % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
