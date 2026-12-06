"""EXACTLY what is one of the author's drum parts?

Measured from the author's own 3MF, one mid-arm drum (object 12) and
the elastic axis (object 25), vertex by vertex.

WHY THIS IS THE CRUX
--------------------
The rebuild has to know whether the author's drum is

  (A) a REVOLVED body of revolution about the arm's axis, in which
      case the 2D profile is (axial, radial) and there is a bore; or
  (B) a PRISM, in which case the cross-section is constant along the
      axis.

The previous measurement showed object 12's end plane has only FOUR
vertices at two radii (r = 6.373 at 78/282 deg and r = 9.085 at
140/220 deg). A revolved body's end plane is an annulus; an annulus
tessellated into a quad mesh would have many vertices. Four suggests a
quadrilateral cross-section, i.e. a PRISM.

But the radii 6.373 and 9.085 at angles 78/282 and 140/220 are NOT a
rectangle: they are two points at a small radius and two at a large
radius, at angles symmetric about the X axis and about Y. That is
consistent with the reference's "cut the revolved solid into a
hexagonal cross-section" step: the hexagonal cut leaves the drum's
cross-section as a HEXAGON, and a hexagon has 6 vertices, of which 4
are at the extremes of the radius and 2 are on the flats.

Wait - a hexagon about the axis: if the hexagon is inscribed so that
two of its flats are perpendicular to the axis... Let me just count
the vertices at each radius and their angles and see.

THE ANSWER DETERMINES THE WHOLE REBUILD
========================================
If the drum is a prism, its 2D profile is constant along the axis and
the "spiral" shape lives in the CROSS-SECTION's size changing from
unit to unit - but then the unit would be a plain cylinder, and the
arm would not taper... unless the profile is a truncated cone (a
frustum), which IS a solid of revolution.

So the drum must be a FRUSTUM with a hexagonal cross-section: a
truncated cone, cut to a hexagon, with a through bore.

This script measures the axial profile of the outer radius and the bore
radius, and the cross-section's polygon.
"""
from __future__ import annotations

import io
import math
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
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


def analyse(oid, vs, ts, label):
    print("=" * 70)
    print("object %d  (%s)" % (oid, label))
    print("=" * 70)
    # the axis is X for the drums (they are laid out along X on the
    # plate, and the plate's X is the arm's axis)
    ax = [v[0] for v in vs]
    lo, hi = min(ax), max(ax)
    L = hi - lo
    print("  the axial extent: %.4f .. %.4f  (L = %.4f)" % (lo, hi, L))

    # the radial coordinates
    rs = [math.hypot(v[1], v[2]) for v in vs]
    print("  the radius: %.4f .. %.4f" % (min(rs), max(rs)))

    # the radius as a function of x, in 10 bands
    nb = 10
    print()
    print("  the axial profile (the vertices in each band):")
    for i in range(nb):
        x0 = lo + L * i / nb
        x1 = lo + L * (i + 1) / nb
        band = [(v, r) for v, r in zip(vs, rs) if x0 <= v[0] < x1]
        if not band:
            print("    %2d  x %8.3f..%8.3f   (empty)" % (i, x0, x1))
            continue
        rr = sorted(set(round(r, 4) for _v, r in band))
        angs = sorted(set(round(math.degrees(math.atan2(v[2], v[1])) % 360.0, 2)
                          for v, _r in band))
        print("    %2d  x %8.3f..%8.3f   n=%5d  r %7.4f..%7.4f  %d distinct"
              "  the angles: %s"
              % (i, x0, x1, len(band), min(r for _v, r in band),
                 max(r for _v, r in band), len(rr),
                 angs if len(angs) <= 10 else angs[:10]))

    # the end planes, exactly
    print()
    for name, target in (("TIP", lo), ("ROOT", hi)):
        band = [(v, r) for v, r in zip(vs, rs) if abs(v[0] - target) < 1e-6]
        band.sort(key=lambda t: t[1])
        print("  the %s end plane exactly (%d verts):" % (name, len(band)))
        for v, r in band:
            ang = math.degrees(math.atan2(v[2], v[1])) % 360.0
            print("     r %9.4f  angle %8.2f  y %9.4f  z %9.4f"
                  % (r, ang, v[1], v[2]))

    # the cross-section at the mid station
    mid = [(v, r) for v, r in zip(vs, rs) if abs(v[0] - (lo + L / 2)) < 1e-6]
    print()
    if mid:
        mid.sort(key=lambda t: t[1])
        print("  the mid cross-section (%d verts):" % len(mid))
        for v, r in mid:
            ang = math.degrees(math.atan2(v[2], v[1])) % 360.0
            print("     r %9.4f  angle %8.2f" % (r, ang))
    print()
    return


def main():
    objs = load()
    for oid in (12, 24, 25):
        if oid in objs:
            vs, ts = objs[oid]
            lab = {12: "a mid-arm drum", 24: "the tip drum",
                   25: "the elastic axis"}[oid]
            analyse(oid, vs, ts, lab)
    return 0


if __name__ == "__main__":
    sys.exit(main())
