"""WHERE does the motor chamber connect to the sea, without G7?

With G6 (the hull floor) fitted and the other closures, the chamber
still reaches the sea unless the full disc G7 is fitted. A bridging
ring at r 89..91 is not enough. So the roof has other openings.

This takes the chamber's free-space pocket without G7 and lists every
opening: the patches where the pocket crosses the roof planes, and
the parts that bound them.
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
OUT = HERE / "_v29_chamber_openings.json"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)
CHAMBER_PROBE = (100.0, 0.0, -60.0)
PHANTOMS = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
            "fixed_bevel_input_envelope_03", "fixed_bevel_output_envelope_01",
            "fixed_bevel_output_envelope_02", "fixed_bevel_output_envelope_03")


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def annulus(r_inner, r_outer, z0, z1):
    return cyl(r_outer, z0, z1).cut(cyl(r_inner, z0 - 1.0, z1 + 1.0)).clean()


def wedge(r_inner, r_outer, z0, z1, centre_deg, width_deg):
    a = math.radians(centre_deg)
    half = math.radians(width_deg / 2.0)
    big = 600.0
    sector = cyl(r_outer, z0, z1)
    for sign in (-1, 1):
        angle = a + sign * half
        box = cq.Solid.makeBox(big, big, z1 - z0 + 4.0,
                               cq.Vector(0.0, -big / 2.0, z0 - 2.0))
        box = box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                         math.degrees(angle))
        probe = cq.Vector(math.cos(a) * (r_inner + r_outer) / 2.0,
                          math.sin(a) * (r_inner + r_outer) / 2.0, 0.0)
        try:
            keep = box.isInside(probe)
        except Exception:
            keep = True
        sector = (sector.cut(box).clean() if keep
                  else sector.intersect(box).clean())
    return sector.cut(cyl(r_inner, z0 - 2.0, z1 + 2.0)).clean()


def free_space(solids):
    space = cq.Solid.makeCylinder(SEA_RADIUS, SEA_Z[1] - SEA_Z[0],
                                 cq.Vector(0, 0, SEA_Z[0]))
    for solid in solids:
        try:
            space = space.cut(solid)
        except Exception:
            continue
    try:
        space = space.clean()
    except Exception:
        pass
    return list(space.Solids())


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    base = [c for n, c in comp.items() if n not in PHANTOMS]

    kit = [
        cyl(13.9, -250.0, -206.0),
        cyl(65.25, -8.0, -6.0),
        annulus(125.0, 128.0, -8.0, 0.0),
        annulus(132.0, 137.8, -8.0, 64.0),
        annulus(66.5, 132.0, -114.0, -110.0),
    ]
    for a in (0.0, 115.65, 235.65):
        body = wedge(63.0, 73.0, -81.0, -71.0, a, 9.5)
        flange = wedge(60.0, 63.0, -84.0, -68.0, a, 13.5)
        kit.append(body.fuse(flange).clean())

    pockets = free_space(base + kit)
    chamber = None
    for pocket in pockets:
        try:
            if pocket.isInside(cq.Vector(*CHAMBER_PROBE)):
                chamber = pocket
                break
        except Exception:
            continue
    if chamber is None:
        print("the chamber's pocket was not found")
        return 1
    b = chamber.BoundingBox()
    print("THE CHAMBER'S POCKET: %0.3f L, z %.1f..%.1f, r .. %.1f"
          % (chamber.Volume() / 1e6, b.zmin, b.zmax,
             max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))))
    print()

    # ---- the openings: where the pocket crosses the roof --------------
    for label, z0, z1 in (("the roof plane z -8..-6", -8.0, -6.0),
                          ("just above the roof, z -6..-4", -6.0, -4.0),
                          ("the plate's thickness z -8..0", -8.0, 0.0),
                          ("above the plate z 0..2", 0.0, 2.0)):
        slab = cq.Solid.makeBox(700.0, 700.0, z1 - z0,
                                cq.Vector(-350.0, -350.0, z0))
        try:
            patch = chamber.intersect(slab)
            patch = patch.clean()
        except Exception:
            patch = None
        if patch is None or patch.Volume() < 1.0:
            print("   %-28s : no opening" % label)
            continue
        pieces = list(patch.Solids())
        print("   %-28s : %d patches" % (label, len(pieces)))
        for p in pieces:
            pb = p.BoundingBox()
            c = p.Center()
            print("        an area %8.1f mm^2, r %6.1f..%6.1f, "
                  "the centre (x %7.1f, y %7.1f), z %6.1f..%6.1f"
                  % (p.Area(), math.hypot(pb.xmin, pb.ymin),
                     math.hypot(pb.xmax, pb.ymax), c.x, c.y, pb.zmin, pb.zmax))
    print()

    # ---- which parts bound the pocket ----------------------------------
    print("   THE PARTS THAT BOUND THE CHAMBER'S POCKET (the shared area)")
    rows = []
    for name, shape in comp.items():
        try:
            v = chamber.intersect(shape).Volume()
        except Exception:
            continue
        if v > 1.0:
            rows.append((v, name))
    for v, name in sorted(rows, reverse=True):
        print("      %-40s %10.1f mm^2 of shared wall" % (name, v))
    print()

    OUT.write_text(json.dumps({"the_bounds": [(n, v) for v, n in rows]},
                              indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
