"""The leak finder, driven by the REAL kit.

It imports the parts from `_v29_sealing_design.py` so it always
tracks the current design, then finds the pockets that touch the
sea's pocket — the touching pair is the leak path.

Adjacency is measured with BRepExtrema (a distance of 0 means they
touch); a boolean common of two pockets that share only a FACE has
zero volume, so the boolean cannot find it.
"""
from __future__ import annotations
import json, math, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CACHE = HERE.parent / "diag_assembly.pkl"
OUT = HERE / "_v29_leak_pockets.json"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)


def distance_between(a, b):
    solver = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    solver.Perform()
    return solver.Value()


def build_space(solids):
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


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    new_parts, _ = design.build_all_parts(comp)
    base = [c for n, c in comp.items() if n not in design.PHANTOMS]
    kit = list(new_parts.values())
    pockets = build_space(base + kit)
    print("the free space has %d pockets" % len(pockets))

    sea_index = None
    for index, pocket in enumerate(pockets):
        b = pocket.BoundingBox()
        if (b.xmax >= SEA_RADIUS - 1.0 or b.xmin <= -SEA_RADIUS + 1.0
                or b.ymax >= SEA_RADIUS - 1.0
                or b.ymin <= -SEA_RADIUS + 1.0
                or b.zmax >= SEA_Z[1] - 1.0 or b.zmin <= SEA_Z[0] + 1.0):
            sea_index = index
            break
    sea = pockets[sea_index]
    print("the sea's pocket is #%d, %8.3f L" % (sea_index,
                                                 sea.Volume() / 1e6))
    print()
    print("EVERY POCKET:")
    for index, pocket in enumerate(pockets):
        b = pocket.BoundingBox()
        try:
            inside = pocket.isInside(cq.Vector(*design.CHAMBER_PROBE))
        except Exception:
            inside = False
        print("   %2d  %9.4f L  z %8.2f..%8.2f  r..%6.1f  the chamber %s"
              % (index, pocket.Volume() / 1e6, b.zmin, b.zmax,
                 max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax)),
                 inside))
    print()

    report = []
    for index, pocket in enumerate(pockets):
        if index == sea_index:
            continue
        try:
            b = pocket.BoundingBox()
            distance = distance_between(sea, pocket)
        except Exception:
            continue
        # the CHAMBER's pocket is the one that holds the chamber's probe
        try:
            is_chamber = pocket.isInside(
                cq.Vector(*design.CHAMBER_PROBE))
        except Exception:
            is_chamber = False
        if distance >= 1e-6 and not is_chamber:
            continue
        print("   %s: pocket %2d (%8.4f L, z %7.2f..%7.2f) "
              "the distance to the sea %s"
              % ("THE CHAMBER" if is_chamber else "A LEAK", index,
                 pocket.Volume() / 1e6, b.zmin, b.zmax,
                 "TOUCHES" if distance < 1e-6 else "%.4f" % distance))
        entry = {"the_pocket": index, "the_volume_L": pocket.Volume() / 1e6,
                 "the_z": [b.zmin, b.zmax], "the_sections": [],
                 "the_bounds": []}
        # the three widest sections
        z = b.zmin
        while z <= b.zmax + 1e-9:
            slab = cq.Solid.makeBox(700.0, 700.0, 0.4,
                                    cq.Vector(-350.0, -350.0, z - 0.2))
            try:
                f = pocket.intersect(slab)
                f = f.clean()
            except Exception:
                f = None
            if f is not None and f.Volume() > 1e-9:
                pieces = list(f.Solids())
                biggest = max(pieces, key=lambda p: p.Area())
                c = biggest.Center()
                section = {"z": round(z, 2),
                           "the_area": round(sum(p.Area() for p in pieces), 5),
                           "the_centre": [round(c.x, 2), round(c.y, 2)],
                           "the_r": round(math.hypot(c.x, c.y), 2),
                           "the_pieces": len(pieces)}
                entry["the_sections"].append(section)
            z += 0.5
        entry["the_sections"].sort(key=lambda s: -s["the_area"])
        for section in entry["the_sections"][:4]:
            print("      z=%+8.2f  %2d pieces, the area %10.5f mm^2, "
                  "the biggest at (x %7.2f, y %7.2f) r %6.2f"
                  % (section["z"], section["the_pieces"], section["the_area"],
                     section["the_centre"][0], section["the_centre"][1],
                     section["the_r"]))
        print("      THE PARTS THAT BOUND IT:")
        for part_name, part in comp.items():
            try:
                shared = pocket.intersect(part)
                shared = shared.clean()
                area = shared.Area()
            except Exception:
                continue
            if area > 1.0:
                print("         %-40s %10.1f mm^2" % (part_name, area))
                entry["the_bounds"].append([part_name, round(area, 1)])
        report.append(entry)
        print()

    OUT.write_text(json.dumps({"the_leaks": report}, indent=2),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
