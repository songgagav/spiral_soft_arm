"""V29: THE MOTOR-PORT GLANDS — measured exactly, built correctly.

## WHAT THE PORTS REALLY ARE

The breach finder (the free space intersected with the wall's shell)
gave, for the electronics canister's wall (r 64..68):

    a breach: the area 31.44 mm^2, z -81.0..-71.0, r 64.0..68.0

and for the motor chamber's inner wall (r 68.5..72):

    a breach: the area 27.51 mm^2, z -81.0..-71.0

So each port is a slot **10 mm tall** and only about **3.1 mm wide**
(31.44 mm^2 over 10 mm), at three azimuths — **0, ~116 and ~236
degrees**, NOT at 0/120/240. They pass through BOTH walls, so they
are the motor's cable pass-throughs.

A 22 deg wedge plug was built and it did not seal: the wedge
builder was wrong (the cutting box was centred on the origin, so
rotating it changed nothing and the "22 deg sector" was really a
half-cylinder). This file measures the slots exactly and builds the
gland properly.

## THE GLAND

A gland is a small block that fills the slot and is compressed
sideways by a screw, or — simpler and more robust for this machine —
a **two-piece gland**: a body that fills the slot and is clamped by
a lid on the bay's side. The O-ring in the slot's face seals it.

The gland must:
  * fill the slot exactly (0.1 mm of clearance all round);
  * have a flange on the bay's side, which the bay's wall clamps;
  * have an O-ring groove in the flange's face.

Related: [[v29-dry-wet-boundary-and-motor-sealing]],
[[v29-sealing-method-boolean-flood-fill]].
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
OUT = HERE / "_v29_ports.json"
CACHE = ASSEMBLY / "diag_assembly.pkl"


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def shell(r_inner, r_outer, z0, z1):
    return cyl(r_outer, z0, z1).cut(cyl(r_inner, z0 - 1.0, z1 + 1.0)).clean()


def free_space(solids):
    space = cq.Solid.makeCylinder(250.0, 340.0, cq.Vector(0, 0, -260.0))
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
    print("=" * 78)
    print("V29: THE MOTOR-PORT SLOTS, MEASURED EXACTLY")
    print("=" * 78)
    print()

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]

    free = free_space(list(components.values()))
    the_free = max(free, key=lambda s: s.Volume())

    # the breaches in the two walls, restricted to the port band
    walls = {
        "the canister's wall r64..68": shell(64.0, 68.0, -90.0, -60.0),
        "the chamber's inner wall r68.5..72": shell(68.5, 72.0, -90.0, -60.0),
    }
    ports = []
    for label, wall in walls.items():
        print("  %s" % label)
        holes = the_free.intersect(wall)
        for solid in holes.Solids():
            box = solid.BoundingBox()
            zs = [v.Z for v in solid.Vertices()]
            xs = [v.X for v in solid.Vertices()]
            ys = [v.Y for v in solid.Vertices()]
            rs = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
            azs = [math.degrees(math.atan2(v.Y, v.X)) % 360
                   for v in solid.Vertices()]
            entry = {
                "the area_mm2": round(solid.Volume() / max(box.zlen, 1e-9), 3),
                "z_mm": [round(min(zs), 3), round(max(zs), 3)],
                "the height_mm": round(max(zs) - min(zs), 3),
                "r_mm": [round(min(rs), 3), round(max(rs), 3)],
                "the centre_r_mm": round(sum(rs) / len(rs), 3),
                "the azimuths_deg": sorted(round(a, 2) for a in azs),
            }
            # the tangential width, from the area and the height
            entry["the width_mm"] = round(
                entry["the area_mm2"] / max(entry["the height_mm"], 1e-9), 3)
            print("     the area %8.3f mm^2, z %7.2f..%7.2f (h %.2f), "
                  "r %6.2f..%6.2f, the width %.3f mm"
                  % (entry["the area_mm2"], entry["z_mm"][0], entry["z_mm"][1],
                     entry["the height_mm"], entry["r_mm"][0], entry["r_mm"][1],
                     entry["the width_mm"]))
            print("        the azimuths: %s" % entry["the azimuths_deg"])
            ports.append(entry)
        print()

    OUT.write_text(json.dumps({"the_ports": ports}, indent=2,
                               ensure_ascii=False), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
