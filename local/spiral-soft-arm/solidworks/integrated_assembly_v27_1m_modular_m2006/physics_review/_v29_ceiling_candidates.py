"""Which minimal closure keeps the motor chamber dry?

The chamber's roof at z = -8 is already formed by the root receiver's
underside (r 40..90) and the top plate's underside (r 90.25..125),
with a 0.25 mm ring gap between them at r 90..90.25. So G7 does NOT
have to be a full disc — it may only have to bridge that gap.

This tests candidate G7 shapes with the boolean flood fill and
reports, for each, whether the chamber stays TRAPPED.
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
OUT = HERE / "_v29_ceiling_candidates.json"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)
BAY_PROBE = (0.0, 0.0, -150.0)
CHAMBER_PROBE = (100.0, 0.0, -60.0)
PHANTOMS = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
            "fixed_bevel_input_envelope_03", "fixed_bevel_output_envelope_01",
            "fixed_bevel_output_envelope_02", "fixed_bevel_output_envelope_03")


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def annulus(r_inner, r_outer, z0, z1):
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
            "the_chamber_reaches_the_sea": chamber in open_set,
            "the_trapped_L": round(trapped, 4)}


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    base = [c for n, c in comp.items() if n not in PHANTOMS]

    # the other six closures, fixed
    other = [
        cyl(13.9, -250.0, -206.0),                 # G2 the M28's blank
        cyl(65.25, -8.0, -6.0),                    # G3 the core chimney cap
        annulus(125.0, 128.0, -8.0, 0.0),          # G4 the inner slot ring
        annulus(132.0, 137.8, -8.0, 64.0),         # G5 the outer slot wall
        annulus(66.5, 132.0, -114.0, -110.0),      # G6 the hull floor
    ]
    # the three port glands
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
    for a in (0.0, 115.65, 235.65):
        body = wedge(63.0, 73.0, -81.0, -71.0, a, 9.5)
        flange = wedge(60.0, 63.0, -84.0, -68.0, a, 13.5)
        other.append(body.fuse(flange).clean())

    candidates = {
        "A the full disc r 72..128, z -8..-6":
            annulus(72.0, 128.0, -8.0, -6.0),
        "B the bridging ring r 89.5..90.5, z -10..-8":
            annulus(89.5, 90.5, -10.0, -8.0),
        "C the bridging ring r 89.5..90.5, z -8..-6":
            annulus(89.5, 90.5, -8.0, -6.0),
        "D the bridging ring r 89.0..91.0, z -10..-8":
            annulus(89.0, 91.0, -10.0, -8.0),
        "E nothing (the control)": None,
    }
    results = {}
    print("=" * 78)
    print("THE G7 CANDIDATES")
    print("=" * 78)
    for label, shape in candidates.items():
        kit = list(other) + ([shape] if shape is not None else [])
        outcome = evaluate(base, kit)
        results[label] = outcome
        print("   %-44s the bay %-9s the chamber %-9s the air %9.3f L"
              % (label,
                 "SEA" if outcome["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if outcome["the_chamber_reaches_the_sea"] else "TRAPPED",
                 outcome["the_trapped_L"]))
    print()

    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
