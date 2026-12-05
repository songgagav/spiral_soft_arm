"""THE LAST MEASUREMENT: how do the author's drums and elastic axis
actually meet?

Everything so far says:
  * the 24 drums' lengths sum to EXACTLY the elastic axis's length
    (464.0821 mm), so there is NO axial gap between the drums;
  * adjacent drums' outer radii MATCH exactly at the joint (obj 13's
    root radius = obj 12's tip radius = 9.8764), so the drums tile
    into a continuous cone;
  * the elastic axis is a separate cone, r = 4.8477 at the tip end and
    25.1100 at the root end, slope 0.043661;
  * each drum's end plane has only 2 vertices, at +-90 deg, at the
    drum's OUTER radius.

That last point is the key and it contradicts the "annular end face"
reading. If the end plane had 2 vertices at the outer radius and no
inner vertices, then the drum's end face is NOT a flat annulus. So
what is it?

A drum whose end is a single EDGE (from -90 to +90 at the outer
radius), where the mesh then continues to smaller radii at nearby x,
is a shape whose cross-section SHRINKS to a line segment at the ends
and bulges in the middle. In other words: the drum is a solid of
revolution whose radius is ZERO... no, whose radius is the outer
radius at the ends and the body is the region between the outer
surface and the BORE.

Hold on. The drum's radius range for obj 24 is 1.8113 .. 6.1892
and its outer radius at the end planes is 4.8477 / 5.0875. So there
IS material at r = 1.81 inside. The bore's radius must be about 1.81.

So: the drum's end face is a flat annulus between the bore (r ~1.81)
and the outer radius (4.85), and the mesh represents the annulus's
inner circle with vertices that are NOT at the exact end plane (they
are at x = -2.58, i.e. 0.166 mm inside). That is normal tessellation:
the inner circle's vertices are shared with the bore's wall, so they
sit slightly inside the end plane.

So the picture is:
  - each drum is a CONE-SHAPED TUBE: outer radius r_out(x) growing
    linearly at slope 0.043661, and an inner bore of radius r_bore(x);
  - the bore's radius at the tip end of the tip drum is ~1.81 and it
    grows at the same slope;
  - the elastic axis, r = 4.8477..25.11, is SLIGHTLY LARGER than the
    bore at the tip (1.81) - which means the axis is NOT inside the
    bore; the axis IS the bore's inner surface? No...

This script settles it by measuring the BORE's radius directly: the
minimum radius of the drum's vertices, as a function of x, and the
elastic axis's radius at the same stations. If the drum's inner
surface and the axis's outer surface are the SAME radius at the same
x, the axis is the drum's bore (a press/slip fit). If the axis is
smaller, the axis is a separate rod inside a larger bore.

It also measures the drum's outer radius at the joint stations and
checks the continuity claim numerically.
"""
from __future__ import annotations

import io
import json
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

OUT = Path(__file__).with_name("_author_bore_measured.json")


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


def r_of(v):
    return math.hypot(v[1], v[2])


def radial_profile(vs, nb=20):
    """The radius band (min, max) in nb axial bands."""
    lo = min(v[0] for v in vs)
    hi = max(v[0] for v in vs)
    L = hi - lo
    out = []
    for i in range(nb):
        x0 = lo + L * i / nb
        x1 = lo + L * (i + 1) / nb
        rr = [r_of(v) for v in vs if x0 <= v[0] < x1]
        if rr:
            out.append((x0, x1, min(rr), max(rr), len(rr)))
    return out


def main():
    objs = load()
    av, _ = objs[25]
    a_lo = min(v[0] for v in av)
    a_hi = max(v[0] for v in av)

    # the axis's radius law: fit r = m*x + c through its two end planes
    tip_r = max(r_of(v) for v in av if abs(v[0] - a_lo) < 1e-6)
    root_r = max(r_of(v) for v in av if abs(v[0] - a_hi) < 1e-6)
    m_axis = (root_r - tip_r) / (a_hi - a_lo)

    def axis_r(x):
        return tip_r + m_axis * (x - a_lo)

    print("the elastic axis: r = %.6f + %.6f * x" % (tip_r - m_axis * a_lo, m_axis))
    print("  the tip end x %.4f r %.4f ; the root end x %.4f r %.4f"
          % (a_lo, tip_r, a_hi, root_r))
    print()

    print("THE BORE, PER DRUM: the drum's minimum radius vs the axis's")
    print("radius at the same station. The drums are laid out on the")
    print("plate, so their X positions are their print positions, NOT")
    print("their assembled positions. The assembled position is found")
    print("by walking the drums from the tip, each one starting where")
    print("the previous ended.")
    print()

    # order the drums from the tip by their outer radius
    drums = []
    for oid, (vs, ts) in objs.items():
        if oid == 25:
            continue
        lo = min(v[0] for v in vs)
        hi = max(v[0] for v in vs)
        r_out_lo = max(r_of(v) for v in vs if abs(v[0] - lo) < 1e-6)
        r_out_hi = max(r_of(v) for v in vs if abs(v[0] - hi) < 1e-6)
        drums.append({"id": oid, "L": hi - lo, "lo": lo, "hi": hi,
                      "r_out_lo": r_out_lo, "r_out_hi": r_out_hi,
                      "r_min": min(r_of(v) for v in vs),
                      "r_max": max(r_of(v) for v in vs)})
    drums.sort(key=lambda d: d["r_out_lo"])

    # the assembled stations: from the tip of the axis, the drums are
    # stacked so that their lengths tile the axis
    print("   the assembly, from the tip:")
    print("    unit   obj      L       the station (from the tip)"
          "   the bore's r_min   the axis's r there   the clearance")
    pos = 0.0
    rows = []
    for i, d in enumerate(drums):
        # the drum occupies [pos, pos + L] measured from the axis's tip
        mid = pos + 0.5 * d["L"]
        x_global = a_lo + mid
        ar = axis_r(x_global)
        bore = d["r_min"]
        rows.append({
            "unit": i, "obj": d["id"], "L": d["L"],
            "station_from_tip": pos, "bore_r_min": bore,
            "axis_r": ar, "clearance": bore - ar,
            "r_out_lo": d["r_out_lo"], "r_out_hi": d["r_out_hi"],
        })
        print("    %4d  %3d %9.4f   %14.4f   %14.4f   %13.4f   %10.4f"
              % (i, d["id"], d["L"], pos, bore, ar, bore - ar))
        pos += d["L"]

    print()
    print("  the total: %.4f mm (the axis is %.4f mm)"
          % (pos, a_hi - a_lo))
    print()
    print("  the outer radius continuity at the joints:")
    worst = 0.0
    for i in range(1, len(rows)):
        # the drum i's root radius vs the drum i+1's tip radius
        a = rows[i - 1]
        b = rows[i]
        # a's root radius is a's r_out_hi; b's tip radius is b's r_out_lo
        diff = abs(a["r_out_hi"] - b["r_out_lo"])
        worst = max(worst, diff)
    print("     the worst mismatch between a drum's root radius and the"
          " next one's tip radius: %.6f mm" % worst)
    print("     (the radii scale with gamma, so a small mismatch is"
          " expected from the hexagonal cut)")

    print()
    print("  the radial profile of the tip drum, band by band:")
    for x0, x1, rmin, rmax, n in radial_profile(objs[24][0], 12):
        print("     x %8.4f..%8.4f   r %8.4f..%8.4f  (%d verts)"
              % (x0, x1, rmin, rmax, n))

    data = {
        "axis": {"x_tip": a_lo, "x_root": a_hi, "r_tip": tip_r,
                 "r_root": root_r, "slope": m_axis},
        "assembly": rows,
        "total_assembled_mm": pos,
        "outer_radius_joint_mismatch_max": worst,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
