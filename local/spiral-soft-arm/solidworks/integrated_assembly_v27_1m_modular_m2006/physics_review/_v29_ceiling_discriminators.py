"""Isolate the chamber's roof leak.

Without G7 the chamber reaches the sea even with G6 fitted, and a
bridging ring at r 89..91 does not fix it. So the roof has an opening
somewhere else. These candidates discriminate:

  A  the full disc r 72..128, z -8..-6         (known to work)
  F  the full disc MINUS each bevel pod's material   -> if this works,
     the leak is NOT at the shafts, and the pods' footprints are it
  G  the full disc MINUS a r=16 circle at each shaft -> if this works,
     the leak IS at the shaft passages
  H  the full disc MINUS the top plate's material  -> the control

Whatever works tells us what G7 has to cover; the interference list
then tells us what G7 must avoid.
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
OUT = HERE / "_v29_ceiling_discriminators.json"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)
BAY_PROBE = (0.0, 0.0, -150.0)
CHAMBER_PROBE = (100.0, 0.0, -60.0)
PHANTOMS = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
            "fixed_bevel_input_envelope_03", "fixed_bevel_output_envelope_01",
            "fixed_bevel_output_envelope_02", "fixed_bevel_output_envelope_03")
SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}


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

    disc = annulus(72.0, 128.0, -8.0, -6.0)

    # F: the disc minus the pods' material
    f = disc
    for i in (1, 2, 3):
        f = f.cut(comp["fixed_bevel_pod_%02d" % i]).clean()
    # G: the disc minus a r=16 circle at each shaft
    g = disc
    for x, y in SHAFT_AXES.values():
        g = g.cut(cyl(16.0, -9.0, -5.0, x, y)).clean()
    # H: the disc minus the top plate
    h = disc.cut(comp["fixed_top_plate"]).clean()
    # I: the disc minus the root receiver
    i_ = disc.cut(comp["fixed_root_receiver"]).clean()

    candidates = {
        "A the full disc": disc,
        "F the disc minus the three bevel pods": f,
        "G the disc minus r16 at each shaft": g,
        "H the disc minus the top plate": h,
        "I the disc minus the root receiver": i_,
    }
    results = {}
    print("=" * 78)
    print("THE G7 DISCRIMINATORS")
    print("=" * 78)
    for label, shape in candidates.items():
        outcome = evaluate(base, list(kit) + [shape])
        results[label] = outcome
        print("   %-42s the bay %-9s the chamber %-9s the air %9.3f L"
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
