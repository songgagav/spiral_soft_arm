"""Which parts bound the sea's intrusion into the motor chamber?

The sea pocket reaches into the chamber at z -108..-96. This takes the
sea pocket, clips it to the chamber's nominal interior (r 74..127,
z -105..-9), and reports:
  * where the sea actually intrudes (the patches);
  * the parts that share a large face with the sea INSIDE the chamber,
    which are the rims of the hole the sea came through.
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
OUT = HERE / "_v29_sea_intrusion.json"


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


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

    # the chamber's own pocket: the free-space pocket that holds the
    # chamber's probe point. THAT is the volume that must not reach
    # the sea.
    interior = (cyl(127.0, -106.0, -9.0)
                .cut(cyl(74.0, -107.0, -8.0)).clean())
    chamber_pocket = None
    for pocket in pockets:
        try:
            if pocket.isInside(cq.Vector(*design.CHAMBER_PROBE)):
                chamber_pocket = pocket
                break
        except Exception:
            continue
    if chamber_pocket is None:
        print("the chamber's pocket was NOT FOUND")
        return 1
    b = chamber_pocket.BoundingBox()
    print("THE CHAMBER'S OWN POCKET: %10.1f mm^3, z %7.2f..%7.2f"
          % (chamber_pocket.Volume(), b.zmin, b.zmax))
    print()

    # where does it join the sea? the narrowest section of the sea's
    # pocket that is INSIDE the chamber's footprint
    intrusion = chamber_pocket.intersect(interior)
    try:
        intrusion = intrusion.clean()
    except Exception:
        pass
    print("THE CHAMBER'S POCKET inside the nominal interior: %10.1f mm^3"
          % (intrusion.Volume() if intrusion else 0.0))
    print()

    print("THE PARTS THAT BOUND THE CHAMBER'S POCKET")
    rows = []
    for name, part in list(comp.items()) + list(new_parts.items()):
        try:
            shared = chamber_pocket.intersect(part)
            shared = shared.clean()
            area = shared.Area()
        except Exception:
            continue
        if area > 1.0:
            rows.append((area, name))
            print("   %-42s %10.1f mm^2 of face"
                  % (name, area))
    print()

    # the sea's pocket inside the chamber's footprint
    sea_inside = sea.intersect(interior)
    try:
        sea_inside = sea_inside.clean()
    except Exception:
        pass
    print("THE SEA inside the nominal interior: %10.1f mm^3"
          % (sea_inside.Volume() if sea_inside else 0.0))
    if sea_inside is not None and sea_inside.Volume() > 1e-6:
        for patch in sorted(sea_inside.Solids(), key=lambda p: -p.Volume()):
            pb = patch.BoundingBox()
            c = patch.Center()
            print("   a patch %10.1f mm^3, the centre (x %7.2f, y %7.2f) "
                  "r %6.2f, z %7.2f..%7.2f"
                  % (patch.Volume(), c.x, c.y, math.hypot(c.x, c.y),
                     pb.zmin, pb.zmax))
    print()

    # the parts that bound the sea INSIDE the chamber
    print("THE PARTS THAT BOUND THE SEA inside the chamber's interior")
    rows = []
    for name, part in list(comp.items()) + list(new_parts.items()):
        try:
            shared = sea.intersect(part)
            shared = shared.clean()
            clipped = shared.intersect(interior)
            clipped = clipped.clean()
            area = clipped.Area()
        except Exception:
            continue
        if area > 1.0:
            rows.append((area, name))
            print("   %-42s %10.1f mm^2 of face inside the chamber"
                  % (name, area))
    print()

    # and the parts that bound the intrusion (the hole's rim)
    if intrusion is not None and intrusion.Volume() > 1e-6:
        print("THE PARTS THAT BOUND THE INTRUSION (the hole's rim)")
        for name, part in list(comp.items()) + list(new_parts.items()):
            try:
                shared = intrusion.intersect(part)
                shared = shared.clean()
                area = shared.Area()
            except Exception:
                continue
            if area > 0.5:
                print("   %-42s %10.1f mm^2" % (name, area))
    print()

    OUT.write_text(json.dumps({"the_bounds": [(n, a) for a, n in rows]},
                              indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
