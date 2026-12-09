"""V29: THE MINIMAL SEALING KIT — a bisection.

The breach finder (the free space intersected with each wall) gives
the exact holes. The kit has to close all of them. This script:

  1. closes EVERYTHING that is known to leak, and verifies that the
     electronics bay is then separated from the sea (the test must
     pass, or the kit is incomplete and the search continues);
  2. then removes one closure at a time, to find which ones are
     actually necessary.

The closures, from the breach finder's output:

  C1  the inner slot        r 125..128, z -8..0
  C2  the outer slot        r 132..138, z -8..+64
  C3  the top plate         r 90.25..125, z -8..0, with the shaft holes
  C4  the motor ports       three annular sectors, r 59.5..79.5,
                             z -80.3..-70.7, 22.8° wide
  C5  the hull floor        r 66.5..132, z -114..-110
  C6  the core chimney      a disc r 0..65.25 at z -8..-6 (the root
                             receiver's bore)
  C7  the canister's bottom a disc r 0..68 at z -230..-228
  C8  the M28's bore        a cylinder r 0..13.9, z -250..-200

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


def annulus(r_inner, r_outer, z0, z1):
    return cyl(r_outer, z0, z1).cut(cyl(r_inner, z0 - 1.0, z1 + 1.0)).clean()


def port_plug(angle_deg, r0=59.5, r1=79.5, z0=-80.3, z1=-70.7,
              half_angle_deg=11.4):
    """The annular sector that fills one motor-port window."""
    a = math.radians(angle_deg)
    half = math.radians(half_angle_deg)
    sector = cq.Solid.makeCylinder(r1, z1 - z0, cq.Vector(0, 0, z0))
    for sign in (-1, 1):
        angle = a + sign * half
        box = cq.Solid.makeBox(800.0, 800.0, z1 - z0 + 4.0,
                               cq.Vector(-400.0, -400.0, z0 - 2.0))
        box = box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                         math.degrees(angle))
        centre = cq.Vector(math.cos(a) * r0 * 0.5, math.sin(a) * r0 * 0.5, 0.0)
        try:
            keep = box.isInside(centre)
        except Exception:
            keep = True
        sector = (sector.cut(box).clean() if keep
                  else sector.intersect(box).clean())
    return sector.cut(cq.Solid.makeCylinder(
        r0, z1 - z0 + 4.0, cq.Vector(0, 0, z0 - 2.0))).clean()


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
    return {
        "the_bay_reaches_the_sea": bay in open_set,
        "the_bay_is_trapped": bay is not None and bay not in open_set,
        "the_chamber_reaches_the_sea": chamber in open_set,
        "the_chamber_is_trapped": (chamber is not None
                                   and chamber not in open_set),
        "the_trapped_L": round(trapped, 4),
    }


def main() -> int:
    print("=" * 78)
    print("V29: THE MINIMAL SEALING KIT — the bisection")
    print("=" * 78)
    print()

    with CACHE.open("rb") as stream:
        components = pickle.load(stream)["components"]
    base = list(components.values())

    # ---- the closures ----------------------------------------------------
    c3 = annulus(90.25, 125.0, -8.0, 0.0)
    for x, y in SHAFT_AXES.values():
        c3 = c3.cut(cyl(9.0, -9.0, 1.0, x, y)).clean()

    closures = {
        "C1 the inner slot (r125..128)": annulus(125.0, 128.0, -8.0, 0.0),
        "C2 the outer slot (r132..138)": annulus(132.0, 137.8, -8.0, 64.0),
        "C3 the top plate's radial slots": c3,
        "C4 the three motor ports": [port_plug(a) for a in (0., 120., 240.)],
        "C5 the hull floor (z-110)": annulus(66.5, 132.0, -114.0, -110.0),
        "C6 the core chimney": cyl(65.25, -8.0, -6.0),
        "C7 the canister's bottom": cyl(68.0, -230.0, -228.0),
        "C8 the M28's bore": cyl(13.9, -250.0, -200.0),
    }

    full = []
    for tag in closures:
        value = closures[tag]
        full.extend(value if isinstance(value, list) else [value])

    print("  STEP 1: everything closed")
    result = evaluate(base, full)
    print("     the bay:     %s" % ("REACHES THE SEA"
                                    if result["the_bay_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the chamber: %s" % ("REACHES THE SEA"
                                    if result["the_chamber_reaches_the_sea"]
                                    else "TRAPPED"))
    print("     the trapped air: %.4f L" % result["the_trapped_L"])
    print()
    if result["the_bay_reaches_the_sea"]:
        print("     -> the kit is INCOMPLETE. Stopping here: the search must")
        print("        continue until the kit is complete.")
        return 1

    # ---- step 2: remove one at a time -------------------------------------
    print("  STEP 2: which closures are necessary? (remove one at a time)")
    results = {"the_full_kit": result}
    for tag in closures:
        value = closures[tag]
        parts = value if isinstance(value, list) else [value]
        kit = [s for s in full if not any(s is p for p in parts)]
        outcome = evaluate(base, kit)
        results["without " + tag] = outcome
        print("     without %-34s the bay: %-14s the chamber: %-14s the air %8.3f L"
              % (tag,
                 "REACHES THE SEA" if outcome["the_bay_reaches_the_sea"]
                 else "TRAPPED",
                 "REACHES THE SEA" if outcome["the_chamber_reaches_the_sea"]
                 else "TRAPPED",
                 outcome["the_trapped_L"]))
    print()

    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
