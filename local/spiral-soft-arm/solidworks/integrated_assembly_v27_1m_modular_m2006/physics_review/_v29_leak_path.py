"""WHERE does the leak path run, with the kit fitted?

The kit now has zero interference, yet the flood fill still says the
bay and the chamber reach the sea, with only 106.7 L of trapped air.
So there is a leak path somewhere in the assembled machine. This finds
it by taking the free space and tracing every pocket that touches the
sea, then listing where that pocket crosses the ROOF planes.

The pocket's own cross-section at each height is the leak path's
fingerprint.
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
OUT = HERE / "_v29_leak_path.json"

SEA_RADIUS = 250.0
SEA_Z = (-260.0, 80.0)
PHANTOMS = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
            "fixed_bevel_input_envelope_03", "fixed_bevel_output_envelope_01",
            "fixed_bevel_output_envelope_02", "fixed_bevel_output_envelope_03")


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def annulus(r_inner, r_outer, z0, z1, x=0.0, y=0.0):
    return (cyl(r_outer, z0, z1, x, y)
            .cut(cyl(r_inner, z0 - 1.0, z1 + 1.0, x, y)).clean())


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


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    base = [c for n, c in comp.items() if n not in PHANTOMS]

    kit = [
        cyl(13.9, -248.0, -206.0),
        annulus(0.0, 40.0, -8.0, -6.0),
        annulus(125.0, 128.0, -8.0, 0.0),
        annulus(132.0, 138.0, -8.0, 64.0),
        annulus(66.5, 132.0, -114.0, -110.0),
    ]
    for a in (0.0, 115.65, 235.65):
        nose = wedge(63.5, 68.5, -80.5, -71.5, a, 8.5)
        shoulder = wedge(68.5, 72.5, -80.5, -71.5, a, 11.5)
        kit.append(nose.fuse(shoulder).clean())
    # the ceiling with a r 12.5 bore at each shaft
    ceiling = annulus(72.0, 128.0, -8.0, -6.0)
    for x, y in ((110.0, -29.0), (-29.885, 109.763), (-80.115, -80.763)):
        ceiling = ceiling.cut(cyl(12.5, -9.0, -5.0, x, y)).clean()
    kit.append(ceiling)

    space = cq.Solid.makeCylinder(SEA_RADIUS, SEA_Z[1] - SEA_Z[0],
                                 cq.Vector(0, 0, SEA_Z[0]))
    for solid in base + kit:
        try:
            space = space.cut(solid)
        except Exception:
            continue
    try:
        space = space.clean()
    except Exception:
        pass
    pockets = list(space.Solids())
    print("the free space has %d pockets" % len(pockets))
    for index, pocket in enumerate(pockets):
        b = pocket.BoundingBox()
        print("   pocket %d: %9.3f L, z %8.2f..%8.2f, r .. %6.1f"
              % (index, pocket.Volume() / 1e6, b.zmin, b.zmax,
                 max(math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax))))
    print()

    # the open pocket(s)
    for index, pocket in enumerate(pockets):
        b = pocket.BoundingBox()
        touches_sea = (b.xmax >= SEA_RADIUS - 1.0 or b.xmin <= -SEA_RADIUS + 1.0
                       or b.ymax >= SEA_RADIUS - 1.0
                       or b.ymin <= -SEA_RADIUS + 1.0
                       or b.zmax >= SEA_Z[1] - 1.0 or b.zmin <= SEA_Z[0] + 1.0)
        if not touches_sea:
            continue
        print("THE OPEN POCKET %d: %9.3f L" % (index, pocket.Volume() / 1e6))
        # where does it narrow to a thread? the cross-section's area
        for z in range(-20, 8):
            slab = cq.Solid.makeBox(700.0, 700.0, 0.4,
                                    cq.Vector(-350.0, -350.0, float(z)))
            try:
                f = pocket.intersect(slab)
                f = f.clean()
            except Exception:
                f = None
            if f is None or f.Volume() < 1e-4:
                continue
            pieces = list(f.Solids())
            total = sum(p.Area() for p in pieces)
            biggest = max(pieces, key=lambda p: p.Area())
            c = biggest.Center()
            print("   z=%+5d  %3d pieces, the total area %9.4f mm^2, "
                  "the biggest %9.4f mm^2 at (x %7.2f, y %7.2f) r %6.2f"
                  % (z, len(pieces), total, biggest.Area(), c.x, c.y,
                     math.hypot(c.x, c.y)))
        print()

    OUT.write_text(json.dumps({"the_pockets": len(pockets)}, indent=2),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    main()
