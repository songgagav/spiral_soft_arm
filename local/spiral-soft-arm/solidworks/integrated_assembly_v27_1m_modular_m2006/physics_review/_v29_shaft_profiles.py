"""THE EXACT PROFILES around a shaft: the gear, the shaft, the post.

Everything about the seal design depends on three numbers:
  * the bevel gear's outer radius as a function of z (it decides
    where a static part can physically exist);
  * the shaft's radius as a function of z (it decides where a lip
    seal can ride);
  * what else is around the axis at each height.

This measures all three by slicing, and lists the assembly's parts.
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
OUT = HERE / "_v29_shaft_profiles.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}


def radial_profile(shape, x, y, z0, z1, step=0.5):
    rows = []
    z = z0
    while z <= z1 + 1e-9:
        slab = cq.Solid.makeBox(200.0, 200.0, 0.2,
                                cq.Vector(x - 100.0, y - 100.0, z - 0.1))
        try:
            s = shape.intersect(slab)
            s = s.clean()
        except Exception:
            s = None
        if s is None or s.Volume() < 0.02:
            rows.append((round(z, 2), None, None))
        else:
            rs = [math.hypot(v.X - x, v.Y - y) for v in s.Vertices()]
            rows.append((round(z, 2), round(min(rs), 2), round(max(rs), 2)))
        z += step
    return rows


def main() -> int:
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    print("THE ASSEMBLY'S PARTS (%d)" % len(comp))
    for name in sorted(comp):
        b = comp[name].BoundingBox()
        print("   %-46s z %8.2f..%8.2f" % (name, b.zmin, b.zmax))
    print()

    x, y = SHAFT_AXES["fixed_shaft_01"]
    report = {}
    targets = [
        ("fixed_bevel_input_envelope_01", -16.0, 6.0),
        ("fixed_shaft_01", -40.0, 6.0),
        ("fixed_input_support_post_01", -38.0, -10.0),
    ]
    for name, z0, z1 in targets:
        if name not in comp:
            print("%s: NOT IN THE ASSEMBLY" % name)
            continue
        print("=" * 74)
        print("%s about the shaft 01's axis (r from the axis)" % name)
        print("=" * 74)
        rows = radial_profile(comp[name], x, y, z0, z1, 0.5)
        for z, rmin, rmax in rows:
            if rmin is None:
                print("   z=%+7.2f   (no material)" % z)
            else:
                print("   z=%+7.2f   r %6.2f .. %6.2f" % (z, rmin, rmax))
        report[name] = rows
        print()

    # the output side: where is the output gear and the output shaft?
    print("=" * 74)
    print("THE OUTPUT SIDE")
    print("=" * 74)
    for name in sorted(comp):
        if "output" in name or "spool" in name or "retainer" in name:
            b = comp[name].BoundingBox()
            print("   %-46s z %8.2f..%8.2f  x %8.1f..%8.1f y %8.1f..%8.1f"
                  % (name, b.zmin, b.zmax, b.xmin, b.xmax, b.ymin, b.ymax))

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
