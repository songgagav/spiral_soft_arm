"""WHERE does the motor chamber join the sea, with the kit fitted?

The sea's pocket now CONTAINS the chamber's probe point, so the two
are one connected volume. The chamber is nominally closed by:
  G6 the hull floor, G7 the ceiling, G8 the canister's wall ring,
  G1 the port glands, G5 the outer wall.

This finds the actual join by checking which parts of the chamber's
region are open to the outside at each height: for a grid of points
in the chamber, it asks "is this point reachable from the sea
cylinder's boundary without crossing a solid?" — which is exactly the
pocket membership, so the answer is the cross-section's area.

Simpler and decisive: the free space's pocket that contains the sea
is cut by a series of thin discs, and where that pocket's section
area is SMALL, the section is the leak's neck. The chamber's
interior is the large-area region; the neck is where it pinches off.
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
OUT = HERE / "_v29_chamber_neck.json"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, _ = design.build_all_parts(comp)
    base = [c for n, c in comp.items() if n not in design.PHANTOMS]

    space = cq.Solid.makeCylinder(SEA_RADIUS, SEA_Z[1] - SEA_Z[0],
                                 cq.Vector(0, 0, SEA_Z[0]))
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
        if (b.xmax >= SEA_RADIUS - 1.0 or b.xmin <= -SEA_RADIUS + 1.0
                or b.ymax >= SEA_RADIUS - 1.0
                or b.ymin <= -SEA_RADIUS + 1.0
                or b.zmax >= SEA_Z[1] - 1.0 or b.zmin <= SEA_Z[0] + 1.0):
            sea = pocket
            break
    print("the sea's pocket: %8.3f L" % (sea.Volume() / 1e6))

    # the chamber's interior: the solid region r 74..128, z -105..-9
    print()
    print("THE CHAMBER'S INTERIOR: the free volume, by height")
    print("   (a column that suddenly gets SMALL is where the chamber")
    print("    joins the sea)")
    rows = []
    for z in range(-108, -6, 1):
        slab = cq.Solid.makeBox(400.0, 400.0, 1.0,
                                cq.Vector(-200.0, -200.0, float(z)))
        try:
            f = sea.intersect(slab)
            f = f.clean()
        except Exception:
            f = None
        if f is None or f.Volume() < 1e-6:
            rows.append((z, 0.0, 0))
            continue
        pieces = list(f.Solids())
        # the chamber's own piece: the one within r 74..128
        inner = 0.0
        for p in pieces:
            b = p.BoundingBox()
            rmax = max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
            rmin = min(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))
            if rmax <= 133.0 and rmin <= 128.0:
                inner += p.Volume()
        rows.append((z, inner, len(pieces)))
    for z, v, n in rows:
        flag = "   <-- the chamber's volume collapses" if 0 < v < 1000 else ""
        print("   z=%+5d  the chamber's free volume %10.1f mm^3  "
              "(%d pieces in the section)%s" % (z, v, n, flag))
    print()

    OUT.write_text(json.dumps({"the_rows": rows}, indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
