"""THE POD's FOOTPRINT and the TOP PLATE's holes.

Two facts decide the closure:
  * the pod's XY footprint at the roof height (z -7): is it a full
    annulus about the shaft, or a sector? A sector means the wet
    sump can leak around its ends, so the closure must be a full
    360-degree plug.
  * every hole in the top plate, so the roof's penetrations are known.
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
OUT = HERE / "_v29_pod_footprint.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}


def main() -> int:
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    x, y = SHAFT_AXES["fixed_shaft_01"]
    pod = comp["fixed_bevel_pod_01"]

    print("=" * 78)
    print("THE POD 01's XY FOOTPRINT at z = -7 (the roof height)")
    print("=" * 78)
    slab = cq.Solid.makeBox(400.0, 400.0, 0.4,
                            cq.Vector(-200.0, -200.0, -7.2))
    try:
        f = pod.intersect(slab)
        f = f.clean()
    except Exception:
        f = None
    if f is None:
        print("   (nothing)")
    else:
        print("   the section's area %.1f mm^2, %d faces"
              % (f.Area(), len(f.Faces())))
        # the angles of the section's outer boundary about the shaft
        angles = []
        for edge in f.Edges():
            for v in edge.Vertices():
                a = math.degrees(math.atan2(v.Y - y, v.X - x))
                r = math.hypot(v.X - x, v.Y - y)
                angles.append((round(a, 2), round(r, 2)))
        angles.sort()
        for a, r in angles:
            print("      the angle %8.2f deg, r %7.2f" % (a, r))
    print()

    # is it a full annulus? the area of a full annulus 24.75..38.95
    full = math.pi * (38.95 ** 2 - 24.75 ** 2)
    print("   a full annulus would be %.1f mm^2" % full)
    print()

    print("=" * 78)
    print("THE TOP PLATE's cylindrical faces (its holes)")
    print("=" * 78)
    plate = comp["fixed_top_plate"]
    b = plate.BoundingBox()
    print("   the plate: z %.2f..%.2f, x %.1f..%.1f, y %.1f..%.1f"
          % (b.zmin, b.zmax, b.xmin, b.xmax, b.ymin, b.ymax))
    holes = []
    for face in plate.Faces():
        if face.geomType() != "CYLINDER":
            continue
        pts = face.Vertices()
        if not pts:
            continue
        cx = sum(p.X for p in pts) / len(pts)
        cy = sum(p.Y for p in pts) / len(pts)
        rr = [math.hypot(p.X - cx, p.Y - cy) for p in pts]
        radius = sum(rr) / len(rr)
        if radius < 0.5:
            continue
        holes.append((radius, cx, cy, face.Area(), b.zmin))
        print("   r %8.3f  the axis (%8.2f, %8.2f)  the area %9.2f  "
              "z %.2f" % (radius, cx, cy, face.Area(), b.zmin))
    print()
    print("   THE PLANE faces of the top plate (the annular lands):")
    for face in plate.Faces():
        if face.geomType() != "PLANE":
            continue
        fb = face.BoundingBox()
        if abs(fb.zmin - b.zmin) > 0.01:
            continue
        c = face.Center()
        print("      the area %9.2f at z %.2f, the centre (%.2f, %.2f)"
              % (face.Area(), fb.zmin, c.x, c.y))
    print()

    # which part owns each hole? the nearest shaft
    print("=" * 78)
    print("THE HOLES AND THE NEAREST SHAFT")
    print("=" * 78)
    for radius, cx, cy, area, z in sorted(holes):
        best = None
        for tag, (sx, sy) in SHAFT_AXES.items():
            d = math.hypot(cx - sx, cy - sy)
            if best is None or d < best[1]:
                best = (tag, d)
        print("   r %8.3f at (%8.2f, %8.2f): the nearest shaft %s, "
              "%.2f away" % (radius, cx, cy, best[0], best[1]))
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
