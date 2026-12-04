"""THE TOP PLATE's MATERIAL around a shaft: the exact bands.

The free-space maps are ambiguous about where the plate's material
actually is. This computes the MATERIAL bands directly: intersect the
top plate with a slab about the shaft's axis and report the radial
intervals that are solid.

This decides the plug's footprint: the plug has to overlap real plate
material to seal against it.
"""
from __future__ import annotations
import json, math, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "diag_assembly.pkl"
OUT = HERE / "_v29_plate_material.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
R_MAX = 60.0


def main() -> int:
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    plate = comp["fixed_top_plate"]
    for tag, (x, y) in SHAFT_AXES.items():
        print("=" * 78)
        print("THE TOP PLATE's MATERIAL about the shaft %s, (%.2f, %.2f)"
              % (tag, x, y))
        print("=" * 78)
        for z in (-7.5, -5.0, -2.0, -0.5):
            slab = cq.Solid.makeBox(2 * R_MAX, 2 * R_MAX, 0.2,
                                    cq.Vector(x - R_MAX, y - R_MAX, z - 0.1))
            try:
                m = plate.intersect(slab)
                m = m.clean()
            except Exception:
                m = None
            if m is None or m.Volume() < 0.02:
                print("   z=%+6.2f   (no material within r %.0f)" % (z, R_MAX))
                continue
            bands = []
            for piece in m.Solids():
                rs = [math.hypot(v.X - x, v.Y - y) for v in piece.Vertices()]
                if rs:
                    bands.append((round(min(rs), 2), round(max(rs), 2)))
            bands.sort()
            print("   z=%+6.2f   the material's bands %s"
                  % (z, ", ".join("r %.2f..%.2f" % b for b in bands)))
        print()

    # and the whole plate's outline at z = -4 (its mid-thickness)
    print("=" * 78)
    print("THE TOP PLATE's whole footprint at z = -4")
    print("=" * 78)
    slab = cq.Solid.makeBox(400.0, 400.0, 0.2, cq.Vector(-200.0, -200.0, -4.1))
    try:
        m = plate.intersect(slab)
        m = m.clean()
    except Exception:
        m = None
    if m is not None:
        for piece in sorted(m.Solids(), key=lambda p: -p.Area()):
            b = piece.BoundingBox()
            print("   a piece, the area %9.2f  x %8.2f..%8.2f  "
                  "y %8.2f..%8.2f" % (piece.Area(), b.xmin, b.xmax,
                                      b.ymin, b.ymax))
    print()

    # the plate's outer boundary: how does it meet the chamber?
    print("=" * 78)
    print("THE PLATE's OUTER EDGE: its radius by azimuth")
    print("=" * 78)
    try:
        m2 = plate.intersect(slab)
        m2 = m2.clean()
        for piece in sorted(m2.Solids(), key=lambda p: -p.Area()):
            rs = []
            for v in piece.Vertices():
                rs.append((round(math.degrees(math.atan2(v.Y, v.X)), 1),
                           round(math.hypot(v.X, v.Y), 2)))
            rs.sort()
            for a, r in rs:
                print("   the angle %7.1f deg, r %7.2f" % (a, r))
    except Exception as exc:
        print("   %s" % exc)
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
