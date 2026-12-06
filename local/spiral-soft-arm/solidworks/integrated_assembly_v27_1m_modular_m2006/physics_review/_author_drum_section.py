"""ONE DRUM, IN FULL DETAIL. No more inference.

The measurements so far, which all have to be reconciled:
  * 24 drums, their lengths summing to EXACTLY the elastic axis's
    length (464.0821 mm);
  * adjacent drums' outer radii MATCH exactly at the joint (obj 13's
    root = obj 12's tip = 9.8764);
  * every drum's outer radius grows along its axis with a slope of
    0.043661 - the SAME slope as the elastic axis's cone;
  * but each drum ALSO has vertices at a much smaller radius (obj 24:
    1.8113 .. 6.1892), and the end planes carry only 2 vertices, at
    the outer radius, at 90 and 270 deg.

Those facts fit ONE shape: the drum is a CONE-SHAPED TUBE whose outer
surface is the arm's envelope, and whose inner surface is a bore. The
2 end-plane vertices at 90/270 deg are the two points where the
hexagonal cut's flats meet the outer cone.

This script prints, for one drum:
  1. the cross-section's vertices at several stations, in polar form;
  2. the triangles incident on the end-plane vertices, so the end
     face's topology (annulus or disc) is unambiguous;
  3. whether the cross-section is a polygon (few vertices) or a curve
     (many).

And for the elastic axis, the same cross-sections, so that the bore
and the axis can be compared directly.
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


def cross_section(vs, x, tol=1e-6):
    rows = []
    for i, v in enumerate(vs):
        if abs(v[0] - x) <= tol:
            rows.append((i, math.hypot(v[1], v[2]),
                         math.degrees(math.atan2(v[2], v[1])) % 360.0, v))
    rows.sort(key=lambda t: t[1])
    return rows


def section_report(vs, ts, x, title):
    rows = cross_section(vs, x)
    print("  %s  x = %.4f   (%d verts)" % (title, x, len(rows)))
    if not rows:
        return
    for i, r, a, v in rows:
        print("     v%-7d r %9.4f  angle %8.2f   y %9.4f z %9.4f"
              % (i, r, a, v[1], v[2]))


def incident(ts, vidx, vs):
    """The triangles that use a vertex."""
    out = []
    for k, (a, b, c) in enumerate(ts):
        if vidx in (a, b, c):
            out.append((k, (a, b, c)))
    return out


def main():
    objs = load()
    vs, ts = objs[24]
    lo = min(v[0] for v in vs)
    hi = max(v[0] for v in vs)
    print("=" * 74)
    print("OBJECT 24, THE TIP DRUM:  x %.4f .. %.4f  (L = %.4f)"
          % (lo, hi, hi - lo))
    print("=" * 74)
    print()
    print("the cross-sections:")
    for x in (lo, lo + 0.35 * (hi - lo), lo + 0.5 * (hi - lo),
              lo + 0.65 * (hi - lo), hi):
        section_report(vs, ts, x, "station")
        print()

    # the end plane's topology
    print("the TIP end plane's vertices and their incident triangles:")
    tip_rows = cross_section(vs, lo)
    for i, r, a, v in tip_rows:
        inc = incident(ts, i, vs)
        others = []
        for _k, (a2, b2, c2) in inc:
            for w in (a2, b2, c2):
                if w != i:
                    others.append((w, math.hypot(vs[w][1], vs[w][2]),
                                   math.degrees(math.atan2(vs[w][2], vs[w][1])) % 360.0,
                                   vs[w][0]))
        uniq = {}
        for w, rr, aa, xx in others:
            uniq[(round(rr, 4), round(aa, 2), round(xx, 4))] = w
        print("   v%d (r %.4f, ang %.2f): %d triangles, the neighbours:"
              % (i, r, a, len(inc)))
        for (rr, aa, xx), w in sorted(uniq.items()):
            print("       w%-7d r %9.4f  angle %8.2f  x %9.4f" % (w, rr, aa, xx))
    print()

    # the same for the elastic axis
    print("=" * 74)
    print("OBJECT 25, THE ELASTIC AXIS")
    print("=" * 74)
    av, at = objs[25]
    alo = min(v[0] for v in av)
    ahi = max(v[0] for v in av)
    for x in (alo, alo + 0.5 * (ahi - alo), ahi):
        section_report(av, at, x, "station")
        print()

    # the axis's radius at the drums' stations
    print("the axis's radius at each drum's tip plane, vs that drum's bore:")
    print("   (the drum's 'bore' is the minimum radius of its end face)")
    for oid in (24, 23, 12, 2):
        dvs, _dts = objs[oid]
        dlo = min(v[0] for v in dvs)
        dhi = max(v[0] for v in dvs)
        for name, x in (("tip", dlo), ("root", dhi)):
            rows = cross_section(dvs, x)
            if rows:
                print("   obj %-3d %-5s x %9.4f   the end plane's radii: %s"
                      % (oid, name, x,
                         sorted(set(round(r, 4) for _i, r, _a, _v in rows))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
