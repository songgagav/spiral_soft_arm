"""What is actually around each motor shaft? The top plate's slots."""
from __future__ import annotations
import math, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "diag_assembly.pkl"
SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    print("THE COMPONENTS whose z range includes -8..0")
    for name, sh in comp.items():
        b = sh.BoundingBox()
        if b.zmin < 1.0 and b.zmax > -9.0:
            print("   %-46s z %8.2f..%8.2f  r %7.2f..%7.2f"
                  % (name, b.zmin, b.zmax,
                     math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax)))

    plate = comp["fixed_top_plate"]
    print()
    print("THE TOP PLATE: the faces")
    for f in plate.Faces():
        b = f.BoundingBox()
        print("   %-12s area %9.2f  z %8.2f..%8.2f  x %8.2f..%8.2f y %8.2f..%8.2f"
              % (f.geomType(), f.Area(), b.zmin, b.zmax, b.xmin, b.xmax, b.ymin, b.ymax))

    print()
    print("THE PLATE's material at z=-4 (a horizontal section), by azimuth at r=113.8")
    for name, (x, y) in SHAFT_AXES.items():
        az = math.degrees(math.atan2(y, x))
        print("   %s  azimuth %.2f deg" % (name, az))
        # sample along the azimuth at r=113.8
        for d in (-40, -30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, 40):
            a = math.radians(az + d)
            px = math.cos(a) * 113.8
            py = math.sin(a) * 113.8
            inside = plate.isInside(cq.Vector(px, py, -4.0))
            print("      d=%+4d deg  %s" % (d, "#" if inside else "."))

    print()
    print("WHAT is above and below the shaft 01, on its axis?")
    x, y = SHAFT_AXES["fixed_shaft_01"]
    for z in range(60, -40, -2):
        inside = plate.isInside(cq.Vector(x, y, float(z)))
        if inside:
            print("      the plate is solid at z=%d" % z)


if __name__ == "__main__":
    main()
