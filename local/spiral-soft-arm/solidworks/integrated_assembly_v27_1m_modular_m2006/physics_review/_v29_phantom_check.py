"""Is the "chamber TRAPPED" result real, or an artifact of the bevel
pitch-envelope proxies?

`fixed_bevel_input_envelope_*` and `fixed_bevel_output_envelope_*` are
TOOTHLESS CONES — pitch-envelope proxies for the bevel gears, as the
assembly's own comment says ("These toothless conical solids are
pitch-envelope proxies; their expected overlap is not a verified gear
mesh"). They are not manufactured parts, but the flood fill treats them
as solids.

The top plate's openings around the three shafts are ~24 x 31 mm, not
Ø7 holes. If a pitch-envelope cone is what plugs them, then the
"chamber TRAPPED" result is a MODELLING ARTIFACT, and the user's
requirement (轴套+轴封) is precisely the fix.

This script:
  1. measures the plate's actual opening around each shaft;
  2. re-runs the flood fill with the pitch envelopes REMOVED, with and
     without the sealing kit;
  3. reports whether the chamber is still dry.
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
sys.path.insert(0, str(HERE))
CACHE = HERE.parent / "diag_assembly.pkl"
OUT = HERE / "_v29_phantom_check.json"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)
BAY_PROBE = (0.0, 0.0, -150.0)
CHAMBER_PROBE = (100.0, 0.0, -60.0)
SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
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
            "the_trapped_L": round(trapped, 4)}


def gland(centre_deg, width_deg=6.0, r_in=63.0, r_out=73.0,
          z0=-84.0, z1=-69.0):
    body = wedge(r_in, r_out, z0, z1, centre_deg, width_deg)
    flange = wedge(60.0, 63.0, z0 - 3.0, z1 + 3.0, centre_deg, width_deg + 6.0)
    groove = wedge(61.5, 63.1, z0 - 2.0, z1 + 2.0, centre_deg, width_deg + 1.0)
    flange = flange.cut(groove).clean()
    return body.fuse(flange).clean()


def the_kit():
    """THE LIVE DESIGN'S KIT, imported from _v29_sealing_design.

    This script deliberately uses the design module's own parts rather
    than a copy, so that it cannot drift away from the design it is
    supposed to check.
    """
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, _ = design.build_all_parts(comp)
    return list(new_parts.values())


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    print("=" * 78)
    print("PHANTOM CHECK: are the bevel pitch envelopes sealing the machine?")
    print("=" * 78)

    # ---- 1. the plate's opening around each shaft ----------------------
    print()
    print("  THE TOP PLATE'S OPENING around each shaft")
    plate = comp["fixed_top_plate"]
    openings = {}
    for shaft, (x, y) in SHAFT_AXES.items():
        slab = cq.Solid.makeBox(120.0, 120.0, 4.0,
                                cq.Vector(x - 60.0, y - 60.0, -6.0))
        disc = cyl(45.0, -20.0, 0.0, x, y)
        opening = slab.cut(plate).intersect(disc)
        try:
            opening = opening.clean()
        except Exception:
            pass
        b = opening.BoundingBox()
        info = {"the_width_x_mm": round(b.xmax - b.xmin, 3),
                "the_width_y_mm": round(b.ymax - b.ymin, 3),
                "the_area_mm2": round(opening.Area(), 3)}
        openings[shaft] = info
        print("     %s: %.2f x %.2f mm, the area %.1f mm^2"
              % (shaft, info["the_width_x_mm"], info["the_width_y_mm"],
                 info["the_area_mm2"]))
        # does the pitch envelope plug it?
        env = comp["fixed_bevel_input_envelope_" + shaft[-2:]]
        cover = env.intersect(opening)
        try:
            cover = cover.clean()
        except Exception:
            pass
        frac = 100.0 * cover.Volume() / max(opening.Volume(), 1e-9)
        info["the_pitch_envelope_covers_pct"] = round(frac, 2)
        print("        the bevel INPUT pitch envelope covers %.1f %% of it"
              % frac)
    print()

    # ---- 2. the flood fill with and without the phantoms ----------------
    real = [comp[n] for n in comp if n not in PHANTOMS]
    results = {}
    print("  THE FLOOD FILL")
    for label, base in (("WITH the pitch envelopes (as the assembly stands)",
                         list(comp.values())),
                        ("WITHOUT the pitch envelopes (the real parts)",
                         real)):
        before = evaluate(base, [])
        after = evaluate(base, the_kit())
        results[label] = {"as_built": before, "with_the_kit": after}
        print("     %s" % label)
        print("        as built:     the bay %-9s the chamber %-9s the air %9.3f L"
              % ("SEA" if before["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if before["the_chamber_reaches_the_sea"] else "TRAPPED",
                 before["the_trapped_L"]))
        print("        with the kit: the bay %-9s the chamber %-9s the air %9.3f L"
              % ("SEA" if after["the_bay_reaches_the_sea"] else "TRAPPED",
                 "SEA" if after["the_chamber_reaches_the_sea"] else "TRAPPED",
                 after["the_trapped_L"]))
    print()

    OUT.write_text(json.dumps({"the_openings": openings,
                               "the_flood_fill": results},
                              indent=2, ensure_ascii=False), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
