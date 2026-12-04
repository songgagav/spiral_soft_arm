"""The sea is INSIDE the motor chamber at z -108..-97. Where exactly?

The chamber's interior (z -96..-11) is a separate trapped pocket, so
the leak is low, just above the hull floor. This prints the sea
pocket's cross-sections at those heights with their exact positions.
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
    base = [c for n, c in comp.items() if n not in design.PHANTOMS]

    space = cq.Solid.makeCylinder(250.0, 340.0, cq.Vector(0, 0, -260.0))
    for solid in base + list(new_parts.values()):
        try:
            space = space.cut(solid)
        except Exception:
            continue
    try:
        space = space.clean()
    except Exception:
        pass
    pockets = list(space.Solids())
    sea = None
    for pocket in pockets:
        b = pocket.BoundingBox()
        if b.xmax >= 249.0 or b.xmin <= -249.0 or b.ymax >= 249.0 \
                or b.ymin <= -249.0 or b.zmax >= 79.0 or b.zmin <= -259.0:
            sea = pocket
            break

    for z in (-112, -110, -109, -108, -107, -105, -102, -100, -99, -97, -95):
        slab = cq.Solid.makeBox(400.0, 400.0, 1.0,
                                cq.Vector(-200.0, -200.0, float(z)))
        try:
            f = sea.intersect(slab)
            f = f.clean()
        except Exception:
            f = None
        print("z=%+5d" % z)
        if f is None:
            print("     (no free space)")
            continue
        for p in sorted(f.Solids(), key=lambda p: -p.Area()):
            b = p.BoundingBox()
            c = p.Center()
            rmin = min(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
            rmax = max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
            print("     an area %10.2f mm^2, the centre (x %7.2f, y %7.2f)"
                  "  r %6.2f..%6.2f"
                  % (p.Area(), c.x, c.y, rmin, rmax))
    return 0


if __name__ == "__main__":
    sys.exit(main())
