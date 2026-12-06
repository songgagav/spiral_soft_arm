"""THE OCCUPANCY MAP around one shaft axis: what is at each height?

This is the measurement the seal design needs: for every height z,
the radii that are occupied by a part (within 30 mm of the axis) and
the radii that are free. The free annulus around the axis is where
the sea can travel; the seal must break every continuous free channel
between the wet side (above the top plate) and the motor chamber.

Also: the top plate's holes at each shaft, exactly.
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
OUT = HERE / "_v29_occupancy.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
R_WINDOW = 30.0


def main() -> int:
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    for tag, (x, y) in SHAFT_AXES.items():
        print("=" * 78)
        print("THE OCCUPANCY about the shaft %s's axis, (%.2f, %.2f), "
              "r %.2f from the machine's axis"
              % (tag, x, y, math.hypot(x, y)))
        print("=" * 78)

        # the window: a cylinder of R_WINDOW about the axis
        window = cq.Solid.makeCylinder(R_WINDOW, 60.0,
                                       cq.Vector(x, y, -40.0))
        occupied = {}
        for name, part in comp.items():
            try:
                b = part.BoundingBox()
                if (b.xmax < x - R_WINDOW or b.xmin > x + R_WINDOW
                        or b.ymax < y - R_WINDOW or b.ymin > y + R_WINDOW
                        or b.zmax < -40.0 or b.zmin > 20.0):
                    continue
                shared = window.intersect(part)
                shared = shared.clean()
            except Exception:
                continue
            if shared.Volume() < 0.05:
                continue
            occupied[name] = shared
            print("   %-42s %10.1f mm^3 in the window"
                  % (name, shared.Volume()))
        print()

        # the free space in the window
        space = window
        for name, shared in occupied.items():
            try:
                space = space.cut(shared)
            except Exception:
                continue
        try:
            space = space.clean()
        except Exception:
            pass

        print("   the free space in the window, by height:")
        z = -40.0
        while z <= 20.0 - 1e-9:
            slab = cq.Solid.makeBox(2 * R_WINDOW, 2 * R_WINDOW, 0.2,
                                    cq.Vector(x - R_WINDOW, y - R_WINDOW,
                                             z - 0.1))
            try:
                s = space.intersect(slab)
                s = s.clean()
            except Exception:
                s = None
            if s is None or s.Volume() < 0.01:
                print("      z=%+7.2f   (solid all the way out to r %.0f)"
                      % (z, R_WINDOW))
            else:
                bands = []
                for piece in sorted(s.Solids(), key=lambda p: -p.Area()):
                    b = piece.BoundingBox()
                    rs = [math.hypot(v.X - x, v.Y - y) for v in piece.Vertices()]
                    if rs:
                        bands.append((round(min(rs), 2), round(max(rs), 2)))
                bands.sort()
                print("      z=%+7.2f   the free bands %s"
                      % (z, ", ".join("r %.2f..%.2f" % b for b in bands)))
            z += 1.0
        print()

    # the top plate's holes
    print("=" * 78)
    print("THE TOP PLATE's holes at each shaft")
    print("=" * 78)
    plate = comp["fixed_top_plate"]
    b = plate.BoundingBox()
    print("   the plate's extent: z %.2f..%.2f  x %.1f..%.1f  y %.1f..%.1f"
          % (b.zmin, b.zmax, b.xmin, b.xmax, b.ymin, b.ymax))
    for tag, (x, y) in SHAFT_AXES.items():
        probe = cq.Solid.makeCylinder(R_WINDOW, 10.0, cq.Vector(x, y, -9.0))
        try:
            shared = plate.intersect(probe)
            shared = shared.clean()
        except Exception:
            continue
        print("   %s:" % tag)
        for face in shared.Faces():
            fb = face.BoundingBox()
            c = face.Center()
            print("      %-10s the area %9.2f  the centre (x %7.2f, y %7.2f)"
                  " r %6.2f" % (face.geomType(), face.Area(), c.x, c.y,
                                math.hypot(c.x - x, c.y - y)))
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
