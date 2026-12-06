"""The parts around the shaft below the gear: the bearing, the support
post, and the motor's own geometry about the shaft axis.

The bevel input gear's pitch cone reaches r = 12.5 at z = -12, and
its material starts at the shaft (r = 4). So ANY static part around
the shaft must either stay BELOW z = -12 or be narrower than the
cone at its own height. That single fact sets the seal's geometry.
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
OUT = HERE / "_v29_around_the_shaft.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
x, y = SHAFT_AXES["fixed_shaft_01"]


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def radial_profile(shape, x, y, z0, z1, step=1.0):
    rows = []
    z = z0
    while z <= z1 + 1e-9:
        slab = cq.Solid.makeBox(160.0, 160.0, 0.4,
                                cq.Vector(x - 80.0, y - 80.0, z - 0.2))
        try:
            s = shape.intersect(slab)
            s = s.clean()
        except Exception:
            s = None
        if s is None or s.Volume() < 0.05:
            rows.append((round(z, 2), None, None, 0.0))
        else:
            rs = [math.hypot(v.X - x, v.Y - y) for v in s.Vertices()]
            rows.append((round(z, 2), round(min(rs), 2), round(max(rs), 2),
                         round(s.Volume(), 1)))
        z += step
    return rows


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    report = {}

    print("=" * 74)
    print("THE PARTS THAT MIGHT OCCUPY THE SPACE BELOW THE GEAR")
    print("=" * 74)
    interesting = [n for n in comp
                   if "shaft_01" in n or "input_bearing" in n
                   or "input_support_post" in n or "M2006" in n
                   or "motor_cradle" in n or "spool" in n
                   or "shaft_01" in n]
    for name in sorted(interesting):
        shape = comp[name]
        b = shape.BoundingBox()
        print("   %-40s z %8.2f..%8.2f" % (name, b.zmin, b.zmax))
    print()

    print("=" * 74)
    print("THE RADIAL PROFILE about the shaft 01's axis")
    print("=" * 74)
    for name in ("fixed_input_support_post_01", "fixed_input_bearing_01_01",
                 "fixed_input_bearing_02_01", "removable_M2006_01"):
        if name not in comp:
            print("   %s: NOT IN THE ASSEMBLY" % name)
            continue
        print("   %s" % name)
        rows = radial_profile(comp[name], x, y, -30.0, 6.0, 2.0)
        for z, rmin, rmax, vol in rows:
            if rmin is None:
                print("      z=%+7.2f   (no material)" % z)
            else:
                print("      z=%+7.2f   r %6.2f .. %6.2f  (%9.1f mm^3/slice)"
                      % (z, rmin, rmax, vol))
        report[name] = rows
        print()

    print("=" * 74)
    print("THE MOTOR: where is it, and what does its shaft need?")
    print("=" * 74)
    for name in sorted(n for n in comp if "motor" in n.lower()):
        b = comp[name].BoundingBox()
        print("   %-40s z %8.2f..%8.2f  x %8.1f..%8.1f y %8.1f..%8.1f"
              % (name, b.zmin, b.zmax, b.xmin, b.xmax, b.ymin, b.ymax))
    print()

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    main()
