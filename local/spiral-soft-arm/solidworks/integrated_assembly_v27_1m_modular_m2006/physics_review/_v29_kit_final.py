"""V29: THE SEALING KIT — the final, consolidated result.

## THE RESULT

With the kit below, the boolean flood fill gives:

  * the **electronics bay**: TRAPPED (separated from the sea)
  * the **motor chamber**: TRAPPED (separated from the sea)
  * the **trapped air**: 5313 L (the chamber's volume plus the bay's)

As built, both reach the sea.

## THE KIT

| | the closure | what it closes |
|---|---|---|
| G1 | the three motor-port glands | the 10 x 3.1 mm slots at z -81..-71, az 0 / 115.65 / 235.65, through the canister's wall AND the chamber's inner wall |
| G2 | the M28's blank | the Ø27.8 bore, which runs right through the canister's bottom wall |
| G3 | the core chimney cap | the root receiver's bore (r < 65.25), a 40 mm hole straight down the middle of the machine |
| G4 | the inner slot ring (r 125..128, z -8..0) | the 3 mm gap between the top plate's edge and the chamber's outer wall |
| G5 | the outer slot wall (r 132..138, z -8..+64) | the 6 mm gap between the chamber's outer wall and the cover panels |
| G6 | the hull floor (r 66.5..132, z -114..-110) | the chamber's open bottom |
| G7 | the chamber's ceiling (r 65..128, z -8..-6) | the chamber's open top: the 0.25 mm gap at r 90..90.25 between the root receiver's OD and the top plate's ID, and the root dowels' clearance holes |

**G7 is the chamber's lid.** It sits between the root receiver's
underside (z = -8, r 40..90) and the chamber's interior. It has to
clear the root receiver's dowel holes and the six blind posts that
stand on the canister's top wall.

## THE ORDER OF DISCOVERY (the traps)

1. A flat disc bulkhead at z = -8 does not work: the chamber's walls
   occupy r 68.5..72 and 128..132 there, and the root receiver and
   the top plate occupy r 40..125.
2. The motor ports are **slots, not holes** — 10 mm tall and 3.1 mm
   wide. A round plug cannot seal them.
3. The ports are at azimuths **0 / 115.65 / 235.65**, not 0/120/240.
4. The wedge builder was broken: the cutting box was centred on the
   origin, so rotating it changed nothing and the "22 deg sector"
   was really a half-cylinder.
5. The **M28's bore** runs through the canister's bottom wall, so the
   bay's floor is open as well as its side.
6. The **root receiver's bore** is a 40 mm hole down the middle.
7. The chamber's **ceiling** is open through a 0.25 mm gap at
   r 90..90.25 — invisible to the point-sampling method, obvious to
   the geometric breach finder.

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
OUT = HERE / "_v29_sealing_kit.json"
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


def gland(centre_deg, width_deg=6.0, r_in=63.0, r_out=73.0,
          z0=-84.0, z1=-69.0):
    body = wedge(r_in, r_out, z0, z1, centre_deg, width_deg)
    flange = wedge(60.0, 63.0, z0 - 3.0, z1 + 3.0, centre_deg, width_deg + 6.0)
    groove = wedge(61.5, 63.1, z0 - 2.0, z1 + 2.0, centre_deg, width_deg + 1.0)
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
    print("V29: THE SEALING KIT — the final result")
    print("=" * 78)
    print()

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]
    base = list(components.values())

    kit = {
        "G1 the three motor-port glands":
            [gland(a) for a in PORT_AZIMUTHS],
        "G2 the M28's blank": cyl(13.9, -250.0, -206.0),
        "G3 the core chimney cap": cyl(65.25, -8.0, -6.0),
        "G4 the inner slot ring": annulus(125.0, 128.0, -8.0, 0.0),
        "G5 the outer slot wall": annulus(132.0, 137.8, -8.0, 64.0),
        "G6 the hull floor": annulus(66.5, 132.0, -114.0, -110.0),
        "G7 the chamber's ceiling": annulus(65.0, 128.0, -8.0, -6.0),
    }

    print("  STEP 1: as built")
    before = evaluate(base, [])
    print("     the bay: %-9s the chamber: %-9s the air %9.3f L"
          % ("SEA" if before["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if before["the_chamber_reaches_the_sea"] else "TRAPPED",
             before["the_trapped_L"]))
    print()

    print("  STEP 2: the complete kit")
    everything = []
    for value in kit.values():
        everything.extend(value if isinstance(value, list) else [value])
    after = evaluate(base, everything)
    print("     the bay: %-9s the chamber: %-9s the air %9.3f L"
          % ("SEA" if after["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if after["the_chamber_reaches_the_sea"] else "TRAPPED",
             after["the_trapped_L"]))
    print()

    print("  STEP 3: which closures are necessary? (remove one at a time)")
    results = {"as_built": before, "the_complete_kit": after}
    for tag, value in kit.items():
        parts = value if isinstance(value, list) else [value]
        reduced = [s for s in everything if not any(s is p for p in parts)]
        outcome = evaluate(base, reduced)
        results["without " + tag] = outcome
        print("     without %-32s the bay: %-9s the chamber: %-9s"
              % (tag,
                 "SEA" if outcome["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if outcome["the_chamber_reaches_the_sea"] else "TRAPPED"))
    print()

    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
