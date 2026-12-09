"""V29: THE MINIMAL SEALING KIT — an experiment, take 2.

## WHAT THE FLOOD FILL FOUND (the boolean: the sea cylinder minus
## every solid, then the connected pockets)

The as-built V27 has the sea, the electronics bay and the motor
chamber as **one connected pocket**. The bay is not dry. The leaks:

**L1  the annular slot r 125..128, z -8..0.** The top plate's outer
    edge is at r = 125; the motor chamber's outer wall's inner face
    is at r = 128. The 3 mm gap runs the full 360°, all the way up
    to z = +64, and opens into the chamber at z = -8.
    **Measured: r = 126.5 is free at 36/36 azimuths, z -9..-1.**

**L2  the annular slot r 132..138, z -8..+64.** The motor chamber's
    outer wall is at r 128..132; the cover panels' inner faces are at
    r = 138. Another 6 mm gap, open to the sea at the top.

**L3  the top plate's three radial slots.** The plate (r 90.25..125,
    z -8..0) has three radial slots that pass right through it, at
    r 109..124, 24° wide. They open the spool cavity into the
    motor chamber. (They are the tendon routes.)

**L4  the three motor ports.** Each is a **window**, not a hole: at
    z -80..-71 (10 mm tall), r 60..79, and 22° wide in azimuth
    (measured: the free span at r = 64 is 12..34° around 0°, and the
    same at 120° and 240°). The window cuts through the canister's
    wall (r 64..68) AND the chamber's inner wall (r 68.5..72).
    **A round Ø9.8 plug 8.5 mm long cannot seal it** — the first
    attempt at this (a plain cylinder) changed nothing in the flood
    fill, which is how the window shape was found.

**L5  the chamber's open bottom.** The chamber's walls stop at
    z = -110 and the annulus r 72..128 below that is open to the sea.

**L6  the core chimney.** The root receiver's underside is an
    annulus (r 40..90), so the core r < 40 is open from the sea down
    to the canister's top wall at z = -20.

## THE EXPERIMENT

Each closure is added and the flood fill is re-run. The question for
each: **does the electronics bay reach the sea? does the motor
chamber? how much air is trapped?**

Related: [[v29-dry-wet-boundary-and-motor-sealing]].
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
OUT = HERE / "_v29_wetdry.json"
CACHE = ASSEMBLY / "diag_assembly.pkl"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)

BAY_PROBE = (0.0, 0.0, -150.0)
CHAMBER_PROBE = (100.0, 0.0, -60.0)

SHAFT_AXES = {
    "fixed_shaft_01": (110.0000, -29.0000),
    "fixed_shaft_02": (-29.8853, 109.7628),
    "fixed_shaft_03": (-80.1147, -80.7628),
}


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def radial_cyl(radius, length, angle_deg, r_start, z):
    a = math.radians(angle_deg)
    d = cq.Vector(math.cos(a), math.sin(a), 0.0)
    return cq.Solid.makeCylinder(float(radius), float(length),
                                 cq.Vector(d.x * r_start, d.y * r_start,
                                           float(z)), d)


def annulus(r_inner, r_outer, z0, z1):
    return cyl(r_outer, z0, z1).cut(cyl(r_inner, z0 - 1.0, z1 + 1.0)).clean()


def port_plug(angle_deg, r0=59.5, r1=79.5, z0=-80.3, z1=-70.7,
              half_angle_deg=11.4):
    """The plug that fills one motor-port window.

    The window is 10 mm tall (z -80..-71), 22° wide and spans
    r 60..79. The plug is an ANNULAR SECTOR (a pie slice with the
    inner radius cut out), not a full pie slice: a full slice reaches
    the axis and would block the whole bay.
    """
    a = math.radians(angle_deg)
    half = math.radians(half_angle_deg)
    # the sector: a cylinder from the axis, cut by two half-spaces
    sector = cq.Solid.makeCylinder(r1, z1 - z0, cq.Vector(0, 0, z0))
    for sign in (-1, 1):
        angle = a + sign * half
        box = cq.Solid.makeBox(800.0, 800.0, z1 - z0 + 4.0,
                               cq.Vector(-400.0, -400.0, z0 - 2.0))
        # the box's +X face is the cutting plane; rotate it so that the
        # face's normal points along the sector's edge
        box = box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                         math.degrees(angle))
        # keep the half that contains the sector's centre ray
        centre = cq.Vector(math.cos(a) * r0 * 0.5,
                           math.sin(a) * r0 * 0.5, 0.0)
        try:
            keep = box.isInside(centre)
        except Exception:
            keep = True
        if keep:
            sector = sector.cut(box).clean()
        else:
            sector = sector.intersect(box).clean()
    # the inner radius
    sector = sector.cut(cq.Solid.makeCylinder(
        r0, z1 - z0 + 4.0, cq.Vector(0, 0, z0 - 2.0))).clean()
    return sector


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


def pocket_of(pockets, point):
    for index, pocket in enumerate(pockets):
        try:
            if pocket.isInside(cq.Vector(*point)):
                return index
        except Exception:
            continue
    return None


def report(name, pockets):
    open_set = set()
    for index, pocket in enumerate(pockets):
        box = pocket.BoundingBox()
        if (box.xmax >= SEA_RADIUS - 1.0 or box.xmin <= -SEA_RADIUS + 1.0
                or box.ymax >= SEA_RADIUS - 1.0
                or box.ymin <= -SEA_RADIUS + 1.0
                or box.zmax >= SEA_Z[1] - 1.0 or box.zmin <= SEA_Z[0] + 1.0):
            open_set.add(index)
    bay = pocket_of(pockets, BAY_PROBE)
    chamber = pocket_of(pockets, CHAMBER_PROBE)
    trapped = sum(p.Volume() for i, p in enumerate(pockets)
                  if i not in open_set) / 1000000.0
    print("  %-52s the bay: %-16s the chamber: %-16s the air %8.3f L"
          % (name,
             "REACHES THE SEA" if bay in open_set
             else ("TRAPPED" if bay is not None else "in a solid"),
             "REACHES THE SEA" if chamber in open_set
             else ("TRAPPED" if chamber is not None else "in a solid"),
             trapped))
    return {"the_bay_reaches_the_sea": bay in open_set,
            "the_bay_is_trapped": bay is not None and bay not in open_set,
            "the_chamber_reaches_the_sea": chamber in open_set,
            "the_chamber_is_trapped": (chamber is not None
                                       and chamber not in open_set),
            "the_trapped_L": round(trapped, 4),
            "the_pockets": len(pockets)}


def main() -> int:
    print("=" * 78)
    print("V29: THE MINIMAL SEALING KIT, take 2")
    print("=" * 78)
    print()

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]

    base = list(components.values())
    results = {}

    # ---- the closures ----------------------------------------------------
    l1 = annulus(125.0, 128.0, -8.0, 0.0)                    # the inner slot
    l2 = annulus(132.0, 137.8, -8.0, 64.0)                   # the outer slot
    l5 = annulus(66.5, 132.0, -114.0, -110.0)                # the hull floor
    l3 = annulus(90.25, 125.0, -8.0, 0.0)                   # the filled plate
    for x, y in SHAFT_AXES.values():
        l3 = l3.cut(cyl(9.0, -9.0, 1.0, x, y)).clean()

    print("  THE WEDGE PLUGS (the motor ports)")
    plugs = []
    for angle in (0.0, 120.0, 240.0):
        plug = port_plug(angle)
        plugs.append(plug)
        b = plug.BoundingBox()
        print("     at %3d deg: the volume %9.1f mm^3, z %6.1f..%6.1f"
              % (angle, plug.Volume(), b.zmin, b.zmax))
    print()

    kits = [
        ("E0  as built", []),
        ("E1  L1 (the inner slot r125..128)", [l1]),
        ("E2  E1 + L4 (the wedge plugs)", [l1] + plugs),
        ("E3  E2 + L2 (the outer slot r132..138)", [l1, l2] + plugs),
        ("E4  E3 + L5 (the hull floor)", [l1, l2, l5] + plugs),
        ("E5  E4 + L3 (the plate's radial slots filled)",
         [l1, l2, l5, l3] + plugs),
    ]
    for name, kit in kits:
        results[name] = report(name, free_space(base + kit))

    data = {"the_results": results}
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
