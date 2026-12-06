"""What bounds the chamber's roof crossing at each shaft?

The chamber's component crosses the plane z = -8 through patches of
~2855 mm^2 at each of the three shafts. This computes that crossing
patch and asks every part: how much of your face is on it? The part
with the largest share is the rim the sea comes through.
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
sys.path.insert(0, str(HERE))
CACHE = HERE.parent / "diag_assembly.pkl"


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, _ = design.build_all_parts(comp)
    everything = list(comp.items()) + list(new_parts.items())

    space = cq.Solid.makeCylinder(250.0, 252.0, cq.Vector(0, 0, -260.0))
    for name, solid in everything:
        if name in design.PHANTOMS:
            continue
        try:
            space = space.cut(solid)
        except Exception:
            continue
    try:
        space = space.clean()
    except Exception:
        pass

    slab = cq.Solid.makeBox(600.0, 600.0, 0.5,
                            cq.Vector(-300.0, -300.0, -8.25))
    try:
        crossing = space.intersect(slab)
        crossing = crossing.clean()
    except Exception:
        crossing = None
    if crossing is None or crossing.Volume() < 1e-9:
        print("nothing crosses z = -8")
        return 0

    print("THE CROSSING AT z = -8")
    for patch in sorted(crossing.Solids(), key=lambda p: -p.Area()):
        b = patch.BoundingBox()
        c = patch.Center()
        rmin = min(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
        rmax = max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
        print("   a patch, the area %9.2f mm^2, the centre (x %7.2f, y %7.2f)"
              " r %6.2f..%6.2f"
              % (patch.Area(), c.x, c.y, rmin, rmax))
    print()

    print("THE PARTS THAT BOUND THE CROSSING")
    for name, part in everything:
        try:
            shared = crossing.intersect(part)
            shared = shared.clean()
            area = shared.Area()
        except Exception:
            continue
        if area > 0.5:
            b = part.BoundingBox()
            print("   %-44s %9.2f mm^2   z %8.2f..%8.2f"
                  % (name, area, b.zmin, b.zmax))
    return 0


if __name__ == "__main__":
    sys.exit(main())
