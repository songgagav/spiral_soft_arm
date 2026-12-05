"""The author's OWN drum cross-section, measured from the published 3MF.

The 1 m robot's units are what the connector has to grip, so their
actual shape matters more than anything reasoned out in the abstract.

This measures, for one of the author's drums:
  * the radial profile along the arm axis (is it hollow? solid? how
    thick is the wall?);
  * the outer radius versus azimuth at mid-station (is the cross
    section circular, or shaved to a polygon with flats? where are the
    flats?).

The author's arms have their axis along the mesh's longest dimension.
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


def load():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    out = {}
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
        if vs and ts:
            out[int(o.get("id"))] = (vs, ts)
    return out


def axis_of(vs):
    ext = [
        (max(p[a] for p in vs) - min(p[a] for p in vs), a) for a in (0, 1, 2)
    ]
    ext.sort(reverse=True)
    return ext[0][1], ext[0][0]


def radial_profile(vs, ts, ax):
    """The radius (distance from the axis) as a function of the axial
    station, using the mesh's triangles."""
    others = [a for a in (0, 1, 2) if a != ax]
    lo = min(p[ax] for p in vs)
    hi = max(p[ax] for p in vs)
    nb = 20
    buckets = [[] for _ in range(nb)]
    for i1, i2, i3 in ts:
        p1, p2, p3 = vs[i1], vs[i2], vs[i3]
        # the triangle's centroid and its vertices
        cen = tuple((p1[a] + p2[a] + p3[a]) / 3.0 for a in range(3))
        b = int((cen[ax] - lo) / (hi - lo) * nb)
        if 0 <= b < nb:
            r = math.hypot(cen[others[0]], cen[others[1]])
            buckets[b].append(r)
    print("   station      r_min    r_max    r_mean   (n)")
    for b in range(nb):
        vals = buckets[b]
        if not vals:
            continue
        x = lo + (hi - lo) * (b + 0.5) / nb
        print(
            "   %8.2f  %7.3f  %7.3f  %7.3f   (%d)"
            % (x, min(vals), max(vals), sum(vals) / len(vals), len(vals))
        )


def radius_vs_azimuth(vs, ts, ax, x, step=10.0):
    """The outer radius versus azimuth, from the triangles near the
    given axial station."""
    others = [a for a in (0, 1, 2) if a != ax]
    lo = min(p[ax] for p in vs)
    hi = max(p[ax] for p in vs)
    band = (hi - lo) * 0.04
    best = {}
    for i1, i2, i3 in ts:
        p1, p2, p3 = vs[i1], vs[i2], vs[i3]
        cen = tuple((p1[a] + p2[a] + p3[a]) / 3.0 for a in range(3))
        if abs(cen[ax] - x) > band:
            continue
        r = math.hypot(cen[others[0]], cen[others[1]])
        az = math.degrees(math.atan2(cen[others[1]], cen[others[0]])) % 360.0
        k = int(az / step)
        if k not in best or r > best[k]:
            best[k] = r
    print("   azimuth -> outer radius")
    for k in sorted(best):
        print("     %4d   %7.3f  %s" % (k * step, best[k], "#" * int(best[k])))


def main():
    objs = load()
    for oid in (1, 2, 12, 24):
        if oid not in objs:
            continue
        vs, ts = objs[oid]
        ax, L = axis_of(vs)
        print("\n=== object %d : axis %s, length %.3f mm ==="
              % (oid, "XYZ"[ax], L))
        radial_profile(vs, ts, ax)
        lo = min(p[ax] for p in vs)
        hi = max(p[ax] for p in vs)
        radius_vs_azimuth(vs, ts, ax, (lo + hi) / 2.0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
