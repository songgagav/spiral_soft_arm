"""The r-z cross-section of the machine at the azimuth BETWEEN two shafts.

The chamber's component crosses the roof plane z = -8 through patches
of ~2855 mm^2 whose centres are NOT at the shafts (they are at
r ~110-120, between the shafts). The ceiling disc (r 66..128.3,
z -8..-6) is the roof, so the crossing must be a HOLE in it, or the
ceiling is not where it thinks it is.

This takes a vertical slab 2 mm wide through the azimuth of one
crossing patch and prints the free space's r-z profile there.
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

    # the crossing patch centres
    spots = [(107.42, -34.34), (-83.45, -75.86), (-23.97, 110.20)]
    for index, (px, py) in enumerate(spots, 1):
        az = math.degrees(math.atan2(py, px))
        print("=" * 74)
        print("THE CROSSING %d at (%.2f, %.2f), the azimuth %.2f deg, "
              "r %.2f" % (index, px, py, az, math.hypot(px, py)))
        half = 1.0
        r = math.hypot(px, py)
        # a slab through the axis at this azimuth
        slab = cq.Solid.makeBox(2 * half, 300.0, 300.0,
                                cq.Vector(-half, -150.0, -250.0))
        slab = slab.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), az)
        # keep only the part of the slab beyond r = 0 (the far side)
        space = slab
        for name, solid in list(comp.items()) + list(new_parts.items()):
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
        print("   the free space in the slab:")
        if space is None:
            print("      (none)")
            continue
        for piece in sorted(space.Solids(), key=lambda p: -p.Volume()):
            b = piece.BoundingBox()
            rr = max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
            print("      a piece, the area %9.2f mm^2, r ..%7.2f, "
                  "z %8.2f..%8.2f"
                  % (piece.Area(), rr, b.zmin, b.zmax))
        print("   the parts that reach z -10..-4 in this azimuth:")
        for name, part in list(comp.items()) + list(new_parts.items()):
            try:
                shared = part.intersect(slab)
                shared = shared.clean()
                b = shared.BoundingBox()
            except Exception:
                continue
            if b.zmin < -10.0 and b.zmax > -4.0 and b.xmax > 60:
                rr = max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
                print("      %-44s z %8.2f..%8.2f  r ..%7.2f"
                      % (name, b.zmin, b.zmax, rr))
    return 0


if __name__ == "__main__":
    sys.exit(main())
