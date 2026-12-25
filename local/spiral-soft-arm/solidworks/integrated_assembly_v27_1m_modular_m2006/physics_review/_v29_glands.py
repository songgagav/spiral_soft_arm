"""V29: THE MOTOR-PORT GLANDS, AND THE COMPLETE SEALING KIT.

## THE PORTS, MEASURED

The breach finder (the free space intersected with the wall's shell)
gives, for the electronics canister's wall (r 64..68):

    a breach: 31.44 mm^2, z -81..-71, at azimuths 0, 115.65, 235.65

and for the motor chamber's inner wall (r 68.5..72), at the same
three azimuths, a 27.5 mm^2 breach over z -81..-71 plus a narrow
5.3 mm^2 slit over z -83.5..-68.5.

So each motor port is a **slot 10 mm tall and about 3.1 mm wide**
that passes through BOTH the canister's wall and the motor chamber's
inner wall: it is the motor's cable pass-through. It is NOT a Ø10
round hole, and the ports are at 0 / 115.65 / 235.65 degrees, not
0 / 120 / 240.

The first plug attempt (a 22-degree wedge) failed for two reasons:
the wedge builder was broken (the cutting box was centred on the
origin, so rotating it did nothing and the "sector" was really a
half-cylinder), and the geometry was guessed rather than measured.

## THE GLAND

A gland fills the slot and is clamped by a lid on the bay's side:

  * the body fills the slot: radially from r 63 to r 73 (through
    both walls), axially z -84..-69 (15 mm, 5 mm over the slot at
    each end), and angularly 6 degrees wide (2 mm of material over
    the slot's 3.1 mm);
  * a flange on the bay's side (r 61..63) with an O-ring groove, so
    the lid can squeeze it against the wall's inner face;
  * a cross-bolt through it, so it cannot be pushed into the bay.

## THE COMPLETE KIT

  G  the three motor-port glands
  M  the M28's blank (the Ø27.8 bore runs right through the
     canister's bottom wall, so the bay's bottom is open)
  C1 the inner slot ring, r 125..128, z -8..0
  C2 the outer slot wall, r 132..138, z -8..+64
  C3 the top plate's radial slots filled, r 90.25..125
  C5 the hull floor, r 66.5..132, z -114..-110
  C6 the core chimney, a disc r 0..65.25 at z -8..-6

This script builds them all, runs the boolean flood fill, and reports
whether the electronics bay and the motor chamber are separated from
the sea.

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
OUT = HERE / "_v29_glands.json"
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
PORT_AZIMUTHS = [0.0, 115.65, 235.65]

GLAND = {
    "the angular width_deg": 6.0,
    "z_mm": [-84.0, -69.0],
    "r_inner_mm": 63.0,
    "r_outer_mm": 73.0,
    "the flange r_mm": [60.0, 63.0],
    "the flange thickness_mm": 3.0,
    "the bolt diameter_mm": 4.0,
}


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def annulus(r_inner, r_outer, z0, z1):
    return cyl(r_outer, z0, z1).cut(cyl(r_inner, z0 - 1.0, z1 + 1.0)).clean()


def wedge(r_inner, r_outer, z0, z1, centre_deg, width_deg):
    """A pie-slice-shaped annular sector.

    Built by intersecting a cylinder with two half-spaces whose
    boundary planes pass through the axis. The half-spaces are built
    as big boxes that are ROTATED ABOUT THE ORIGIN (their corner is
    put back on the axis afterwards), so the rotation really moves
    the cutting plane.
    """
    a = math.radians(centre_deg)
    half = math.radians(width_deg / 2.0)
    big = 600.0
    sector = cyl(r_outer, z0, z1)
    for sign in (-1, 1):
        angle = a + sign * half
        # a box whose +X face is the cutting plane, with the box
        # extending in the -X direction so that the face passes
        # through the origin
        box = cq.Solid.makeBox(big, big, z1 - z0 + 4.0,
                               cq.Vector(0.0, -big / 2.0, z0 - 2.0))
        box = box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                         math.degrees(angle))
        # keep the half that contains the sector's centre ray
        probe = cq.Vector(math.cos(a) * (r_inner + r_outer) / 2.0,
                          math.sin(a) * (r_inner + r_outer) / 2.0, 0.0)
        try:
            keep = box.isInside(probe)
        except Exception:
            keep = True
        sector = (sector.cut(box).clean() if keep
                  else sector.intersect(box).clean())
    return sector.cut(cyl(r_inner, z0 - 2.0, z1 + 2.0)).clean()


def gland(centre_deg):
    """One motor-port gland."""
    z0, z1 = GLAND["z_mm"]
    body = wedge(GLAND["r_inner_mm"], GLAND["r_outer_mm"], z0, z1,
                 centre_deg, GLAND["the angular width_deg"])
    # the flange, on the bay's side
    flange = wedge(GLAND["the flange r_mm"][0], GLAND["the flange r_mm"][1],
                   z0 - GLAND["the flange thickness_mm"], z1
                   + GLAND["the flange thickness_mm"],
                   centre_deg, GLAND["the angular width_deg"] + 6.0)
    # the O-ring groove, 1.5 mm deep, in the flange's face
    groove = wedge(GLAND["the flange r_mm"][1] - 1.5,
                   GLAND["the flange r_mm"][1] + 0.1,
                   z0 - GLAND["the flange thickness_mm"] + 1.0,
                   z1 + GLAND["the flange thickness_mm"] - 1.0,
                   centre_deg, GLAND["the angular width_deg"] + 1.0)
    flange = flange.cut(groove).clean()
    return body.fuse(flange).clean()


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


def evaluate(base, kit):
    pockets = free_space(base + kit)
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
    return {"the_bay_reaches_the_sea": bay in open_set,
            "the_bay_is_trapped": bay is not None and bay not in open_set,
            "the_chamber_reaches_the_sea": chamber in open_set,
            "the_chamber_is_trapped": (chamber is not None
                                       and chamber not in open_set),
            "the_trapped_L": round(trapped, 4),
            "the_pockets": len(pockets)}


def main() -> int:
    print("=" * 78)
    print("V29: THE MOTOR-PORT GLANDS AND THE COMPLETE KIT")
    print("=" * 78)
    print()

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]
    base = list(components.values())

    # ---- the glands ------------------------------------------------------
    print("  THE GLANDS")
    glands = []
    for angle in PORT_AZIMUTHS:
        g = gland(angle)
        glands.append(g)
        box = g.BoundingBox()
        rs = [math.hypot(v.X, v.Y) for v in g.Vertices()]
        print("     at %6.2f deg: the volume %9.1f mm^3, r %5.1f..%5.1f, "
              "z %6.1f..%6.1f"
              % (angle, g.Volume(), min(rs), max(rs), box.zmin, box.zmax))
    print()

    # ---- the other closures ----------------------------------------------
    m28 = cyl(13.9, -250.0, -206.0)          # the M28's blank
    c1 = annulus(125.0, 128.0, -8.0, 0.0)    # the inner slot
    c2 = annulus(132.0, 137.8, -8.0, 64.0)   # the outer slot
    c5 = annulus(66.5, 132.0, -114.0, -110.0)  # the hull floor
    c6 = cyl(65.25, -8.0, -6.0)              # the core chimney
    c3 = annulus(90.25, 125.0, -8.0, 0.0)    # the filled top plate
    for x, y in SHAFT_AXES.values():
        c3 = c3.cut(cyl(9.0, -9.0, 1.0, x, y)).clean()

    kits = [
        ("K1  the three glands", glands),
        ("K2  + the M28's blank", glands + [m28]),
        ("K3  + the core chimney", glands + [m28, c6]),
        ("K4  + the inner slot ring", glands + [m28, c6, c1]),
        ("K5  + the outer slot wall", glands + [m28, c6, c1, c2]),
        ("K6  + the hull floor", glands + [m28, c6, c1, c2, c5]),
        ("K7  + the top plate's slots filled",
         glands + [m28, c6, c1, c2, c5, c3]),
    ]
    results = {}
    for name, kit in kits:
        outcome = evaluate(base, kit)
        results[name] = outcome
        print("   %-34s the bay: %-9s the chamber: %-9s the air %8.3f L"
              % (name,
                 "SEA" if outcome["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if outcome["the_chamber_reaches_the_sea"] else "TRAPPED",
                 outcome["the_trapped_L"]))
    print()

    OUT.write_text(json.dumps({
        "the_gland": {"the_parameters": GLAND,
                      "the_azimuths_deg": PORT_AZIMUTHS},
        "the_results": results}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
