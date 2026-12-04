"""FLOOD THE MOTOR CHAMBER FROM THE INSIDE and see where it escapes.

The sea-pocket analysis says the chamber and the sea are one volume,
but it cannot say WHERE. This does the decisive test: it seeds a
free-space solid inside the chamber's interior and computes the
chamber's OWN reachable free volume (the space connected to the
chamber, ignoring the sea). Then it compares that volume with the
full free space: the difference is the leak, and its location is
where the two differ.

If the chamber's reachable volume is the whole machine, the chamber
is open. If it is just the chamber, it is closed.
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


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, _ = design.build_all_parts(comp)
    solids = [c for n, c in comp.items() if n not in design.PHANTOMS] \
        + list(new_parts.values())

    # the free space, in two halves: the chamber's half and the sea's
    # half, separated by the plane z = -8 (the roof)
    def free_space(z0, z1, radius=250.0):
        space = cq.Solid.makeCylinder(radius, z1 - z0,
                                     cq.Vector(0, 0, z0))
        for solid in solids:
            try:
                space = space.cut(solid)
            except Exception:
                continue
        try:
            space = space.clean()
        except Exception:
            pass
        return space

    below = free_space(-260.0, -8.0)
    above = free_space(-8.0, 80.0)

    # the chamber's reachable volume: the part of `below` that is
    # connected to the chamber's probe. Since a boolean cut gives one
    # solid per connected component, we find the component that holds
    # the probe.
    below_solids = list(below.Solids())
    print("the free space below z=-8 has %d components" % len(below_solids))
    chamber_component = None
    for index, piece in enumerate(below_solids):
        try:
            if piece.isInside(cq.Vector(*design.CHAMBER_PROBE)):
                chamber_component = piece
                print("   the chamber is in component %d, %8.3f L"
                      % (index, piece.Volume() / 1e6))
                break
        except Exception:
            continue
    if chamber_component is None:
        print("   the chamber's probe is NOT in any component")
        return 1
    b = chamber_component.BoundingBox()
    print("   it spans z %8.2f..%8.2f" % (b.zmin, b.zmax))
    print()

    # the same, above the roof
    above_solids = list(above.Solids())
    print("the free space above z=-8 has %d components" % len(above_solids))
    for index, piece in enumerate(above_solids):
        pb = piece.BoundingBox()
        print("   %2d  %9.4f L  z %8.2f..%8.2f"
              % (index, piece.Volume() / 1e6, pb.zmin, pb.zmax))
    print()

    # THE TEST: does the chamber's component touch the plane z = -8 in
    # a place where the roof is open?
    # the chamber's component's top face at z = -8
    slab = cq.Solid.makeBox(600.0, 600.0, 0.5,
                            cq.Vector(-300.0, -300.0, -8.25))
    try:
        top = chamber_component.intersect(slab)
        top = top.clean()
    except Exception:
        top = None
    if top is not None and top.Volume() > 1e-9:
        print("THE CHAMBER'S COMPONENT crosses the roof plane z = -8:")
        for patch in sorted(top.Solids(), key=lambda p: -p.Area()):
            pb = patch.BoundingBox()
            c = patch.Center()
            print("   an area %9.3f mm^2, the centre (x %7.2f, y %7.2f) "
                  "r %6.2f" % (patch.Area(), c.x, c.y, math.hypot(c.x, c.y)))
    else:
        print("the chamber's component does NOT cross the roof plane")
    return 0


if __name__ == "__main__":
    sys.exit(main())
