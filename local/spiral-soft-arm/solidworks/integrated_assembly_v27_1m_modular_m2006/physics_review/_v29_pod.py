"""THE BEVEL POD: what is it, and how does it meet the roof?

The ceiling (z -8..-6) was carved open around the pods, and those
carvings are the chamber's leak. So the pod's geometry decides the
ceiling's design. This measures:
  * the pod's radial profile about the SHAFT axis;
  * the pod's radial profile about the MACHINE's axis;
  * every part that occupies the band r 60..135, z -16..+2 (the roof
    zone), with its own r-z profile about the machine's axis.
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
OUT = HERE / "_v29_pod.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}


def profile(shape, x, y, z0, z1, step=1.0, rmax=200.0):
    rows = []
    z = z0
    while z <= z1 + 1e-9:
        slab = cq.Solid.makeBox(2 * rmax, 2 * rmax, 0.2,
                                cq.Vector(x - rmax, y - rmax, z - 0.1))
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

    x, y = SHAFT_AXES["fixed_shaft_01"]
    pod = comp["fixed_bevel_pod_01"]
    print("=" * 78)
    print("THE BEVEL POD 01: the profile about the SHAFT axis")
    print("=" * 78)
    for z, rmin, rmax in profile(pod, x, y, -38.0, 36.0, 1.0):
        if rmin is None:
            print("   z=%+7.2f   (no material)" % z)
        else:
            print("   z=%+7.2f   r %7.2f .. %7.2f" % (z, rmin, rmax))
    print()

    print("=" * 78)
    print("THE BEVEL POD 01: the profile about the MACHINE's axis")
    print("=" * 78)
    for z, rmin, rmax in profile(pod, 0.0, 0.0, -38.0, 36.0, 1.0):
        if rmin is None:
            print("   z=%+7.2f   (no material)" % z)
        else:
            print("   z=%+7.2f   r %7.2f .. %7.2f" % (z, rmin, rmax))
    print()

    print("=" * 78)
    print("EVERY PART in the ROOF ZONE, r 55..140, z -16..+2")
    print("=" * 78)
    for name in sorted(comp):
        shape = comp[name]
        b = shape.BoundingBox()
        if b.zmax < -16.0 or b.zmin > 2.0:
            continue
        if b.xmax < 55 or b.xmin > 140 or b.ymax < 55 or b.ymin > 140:
            continue
        print("   %-42s z %8.2f..%8.2f" % (name, b.zmin, b.zmax))
        for z, rmin, rmax in profile(shape, 0.0, 0.0, -12.0, 2.0, 2.0):
            if rmin is not None:
                print("        z=%+7.2f   r %7.2f .. %7.2f" % (z, rmin, rmax))
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
