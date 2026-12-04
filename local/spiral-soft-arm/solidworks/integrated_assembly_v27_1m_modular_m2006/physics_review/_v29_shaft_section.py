"""The r-z section around one motor shaft: what is solid, what is free.

This is the decision-making map for the sleeve and the seal. It cuts a
thin slab through the shaft's axis and reports, for each height, the
free band's around the shaft, together with the parts that bound it.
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
OUT = HERE / "_v29_shaft_section.json"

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


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    shaft = "fixed_shaft_01"
    x, y = SHAFT_AXES[shaft]
    az = math.degrees(math.atan2(y, x))
    radial = (math.cos(math.radians(az)), math.sin(math.radians(az)))
    tangent = (-radial[1], radial[0])

    # a thin slab through the axis, perpendicular to the tangent
    half = 0.35
    # the slab straddles the axis: it spans y -60..+60 through the centre
    slab = cq.Solid.makeBox(2 * half, 120.0, 90.0, cq.Vector(-half, -60.0, -40.0))
    slab = slab.translate(cq.Vector(x, y, 0.0))
    slab = slab.rotate(cq.Vector(x, y, 0.0), cq.Vector(0, 0, 1), az)

    results = {}
    for label, drop in (("WITH the pitch envelopes", set()),
                        ("WITHOUT the pitch envelopes", set(PHANTOMS))):
        solids = [c for n, c in comp.items() if n not in drop and n != shaft]
        union = None
        for c in solids:
            try:
                union = c if union is None else union.fuse(c)
            except Exception:
                continue
        free = slab.cut(union)
        try:
            free = free.clean()
        except Exception:
            pass
        print("=" * 74)
        print("THE r-z SECTION AT THE SHAFT 01's AXIS  (%s)" % label)
        print("=" * 74)
        rows = []
        for z in range(-34, 12):
            band = cq.Solid.makeBox(2 * half, 120.0, 0.6,
                                    cq.Vector(-half, -60.0, float(z)))
            band = band.translate(cq.Vector(x, y, 0.0))
            band = band.rotate(cq.Vector(x, y, 0.0), cq.Vector(0, 0, 1), az)
            try:
                f = free.intersect(band)
                f = f.clean()
            except Exception:
                f = None
            if f is None or f.Volume() < 0.2:
                rows.append((z, None))
                continue
            # the free band's extent along the radial direction
            vals = []
            for v in f.Vertices():
                d = (v.X - x) * radial[0] + (v.Y - y) * radial[1]
                vals.append(d)
            rows.append((z, (round(min(vals), 2), round(max(vals), 2))))
        for z, rr in rows:
            if rr is None:
                print("   z=%+5d   SOLID all through" % z)
            else:
                print("   z=%+5d   free  u %7.2f .. %7.2f" % (z, rr[0], rr[1]))
        results[label] = [{"z": z, "free": r} for z, r in rows]
        print()

    OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
