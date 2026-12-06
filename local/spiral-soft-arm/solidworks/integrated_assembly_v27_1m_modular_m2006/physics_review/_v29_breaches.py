"""V29: WHERE IS THE BAY'S WALL BREACHED? (a geometric breach finder)

The point-sampling hunt is too slow and too coarse. This does it
geometrically instead:

    the breaches = (the free space) INTERSECT (the wall's own shell)

For the electronics canister, the wall is the cylindrical shell
r 64..68, z -230..-20. The free space is the sea cylinder minus
every solid. Their intersection is exactly the material that is
MISSING from the wall — the breaches — as a set of solid patches,
each with its own area and its z range.

The same is done for the root receiver's underside (the annulus
r 40..90 at z = -8), which is what makes the core chimney.

The result is a list of breaches with their exact sizes, which is
what the sealing design has to close.
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
OUT = HERE / "_v29_breaches.json"
CACHE = ASSEMBLY / "diag_assembly.pkl"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def shell(r_inner, r_outer, z0, z1):
    return cyl(r_outer, z0, z1).cut(cyl(r_inner, z0 - 1.0, z1 + 1.0)).clean()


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


def breaches(free, wall, label):
    print()
    print("  THE WALL: %s" % label)
    try:
        holes = free.intersect(wall)
    except Exception as exc:
        print("     the boolean failed: %s" % exc)
        return []
    solids = list(holes.Solids())
    print("     the wall's volume %10.1f mm^3, the missing %10.1f mm^3 "
          "(%.3f%%)" % (wall.Volume(), holes.Volume(),
                        100.0 * holes.Volume() / max(wall.Volume(), 1e-9)))
    out = []
    for solid in solids:
        box = solid.BoundingBox()
        rs = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
        zs = [v.Z for v in solid.Vertices()]
        azs = [math.degrees(math.atan2(v.Y, v.X)) % 360
               for v in solid.Vertices()]
        entry = {
            "the area_mm2": round(solid.Volume() / max(box.zlen, 1e-9), 2),
            "the volume_mm3": round(solid.Volume(), 3),
            "z_mm": [round(min(zs), 2), round(max(zs), 2)],
            "r_mm": [round(min(rs), 2), round(max(rs), 2)],
            "the azimuths_deg": [round(min(azs), 2), round(max(azs), 2)],
        }
        print("     a breach: the area %9.2f mm^2, z %7.1f..%7.1f, "
              "r %6.1f..%6.1f, az %6.1f..%6.1f"
              % (entry["the area_mm2"], entry["z_mm"][0], entry["z_mm"][1],
                 entry["r_mm"][0], entry["r_mm"][1],
                 entry["the azimuths_deg"][0], entry["the azimuths_deg"][1]))
        out.append(entry)
    return out


def main() -> int:
    print("=" * 78)
    print("V29: WHERE IS EACH WALL BREACHED?")
    print("=" * 78)

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]

    free = free_space(list(components.values()))
    print("  the free space: %d pockets" % len(free))
    the_free = max(free, key=lambda s: s.Volume())

    results = {}

    # the canister's wall
    results["the_canister's_wall"] = breaches(
        the_free, shell(64.0, 68.0, -230.0, -20.0),
        "the electronics canister's wall, r 64..68, z -230..-20")

    # the canister's top wall (the bulkhead, z -26..-20)
    results["the_canister's_top_wall"] = breaches(
        the_free, cyl(68.0, -26.0, -20.0),
        "the canister's top wall, z -26..-20")

    # the canister's bottom (z -230..-226)
    results["the_canister's_bottom"] = breaches(
        the_free, cyl(68.0, -230.0, -226.0),
        "the canister's bottom, z -230..-226")

    # the root receiver's underside (the annulus r 40..90 at z -8)
    results["the_root_receiver's_underside"] = breaches(
        the_free, shell(40.0, 90.0, -8.0, -7.0),
        "the root receiver's underside, r 40..90 at z -8")

    # the top plate (r 90.25..125, z -8..0)
    results["the_top_plate"] = breaches(
        the_free, shell(90.25, 125.0, -8.0, 0.0),
        "the top plate, r 90.25..125, z -8..0")

    # the chamber's inner wall (r 68.5..72) and outer wall (r 128..132)
    results["the_chamber's_inner_wall"] = breaches(
        the_free, shell(68.5, 72.0, -110.0, -8.0),
        "the motor chamber's inner wall, r 68.5..72")
    results["the_chamber's_outer_wall"] = breaches(
        the_free, shell(128.0, 132.0, -110.0, -8.0),
        "the motor chamber's outer wall, r 128..132")

    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
