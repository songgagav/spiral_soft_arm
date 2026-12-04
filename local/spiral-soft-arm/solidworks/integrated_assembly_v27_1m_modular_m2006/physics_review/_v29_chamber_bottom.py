"""The motor chamber's bottom: where is it actually closed?

The sea's intrusion into the chamber is a big volume, so the hull
floor (G6, z -114.3..-110) is not closing the chamber's bottom. This
checks:
  * the chamber wall's actual bottom face (z);
  * the motor plate's radius and thickness;
  * what the hull floor overlaps;
  * the four 49 mm^2 holes at (-82.85, 35.17) and (86.07, 26.31).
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
OUT = HERE / "_v29_chamber_bottom.json"


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def main() -> int:
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    chamber = comp["fixed_common_motor_chamber"]
    print("THE MOTOR CHAMBER: %d faces" % len(chamber.Faces()))
    for face in chamber.Faces():
        b = face.BoundingBox()
        print("   %-10s the area %10.2f  z %8.2f..%8.2f  x %8.1f..%8.1f "
              "y %8.1f..%8.1f"
              % (face.geomType(), face.Area(), b.zmin, b.zmax,
                 b.xmin, b.xmax, b.ymin, b.ymax))
    print()

    print("THE MOTOR PLATE")
    plate = comp["removable_motor_plate"]
    b = plate.BoundingBox()
    print("   z %8.2f..%8.2f  x %8.1f..%8.1f y %8.1f..%8.1f"
          % (b.zmin, b.zmax, b.xmin, b.xmax, b.ymin, b.ymax))
    print("   its faces:")
    for face in plate.Faces():
        fb = face.BoundingBox()
        print("      %-10s the area %10.2f  z %8.2f..%8.2f"
              % (face.geomType(), face.Area(), fb.zmin, fb.zmax))
    print()

    # what is at (-82.85, 35.17) and (86.07, 26.31)?
    print("THE TWO 49 mm^2 HOLES: what is around them?")
    for cx, cy in ((-82.85, 35.17), (86.07, 26.31)):
        print("   at (%.2f, %.2f), r %.2f" % (cx, cy, math.hypot(cx, cy)))
        for z in range(-112, -100):
            for name, shape in comp.items():
                try:
                    if shape.isInside(cq.Vector(cx, cy, float(z))):
                        print("      z=%+5d  %s" % (z, name))
                except Exception:
                    continue
    print()

    # the hull floor's overlap with the chamber
    floor = (cyl(132.3, -114.3, -110.0)
             .cut(cyl(66.2, -115.0, -109.0)).clean())
    try:
        shared = floor.intersect(chamber)
        shared = shared.clean()
        print("THE HULL FLOOR's overlap with the chamber: %.1f mm^3"
              % shared.Volume())
        for face in shared.Faces():
            fb = face.BoundingBox()
            print("      %-10s the area %10.2f  z %8.2f..%8.2f"
                  % (face.geomType(), face.Area(), fb.zmin, fb.zmax))
    except Exception as exc:
        print("the hull floor's overlap: %s" % exc)
    print()

    # what is between z -110 and -96 at r 74..127?
    print("WHAT IS SOLID at r 90, z -114..-96?")
    for z in range(-114, -95):
        hits = []
        for name, shape in comp.items():
            try:
                if shape.isInside(cq.Vector(90.0, 0.0, float(z))):
                    hits.append(name)
            except Exception:
                continue
        print("   z=%+5d  %s" % (z, ", ".join(hits) if hits else "(free)"))

    OUT.write_text(json.dumps({"the_chamber_faces": len(chamber.Faces())},
                              indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
