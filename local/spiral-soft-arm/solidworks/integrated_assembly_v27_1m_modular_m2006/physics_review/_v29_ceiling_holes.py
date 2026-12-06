"""The ceiling plate's own holes.

The chamber's interior crosses the roof plane through patches of
~2855 mm^2 at r ~112. So the ceiling must have holes far bigger
than the shaft bores. This lists the ceiling's faces: every
cylindrical face is a hole (or the outer edge), with its radius and
centre.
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


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, _ = design.build_all_parts(comp)

    ceiling = new_parts["v29_chamber_ceiling"]
    print("THE CEILING: %d faces, the area %.1f mm^2, the volume %.1f mm^3"
          % (len(ceiling.Faces()), ceiling.Area(), ceiling.Volume()))
    for face in ceiling.Faces():
        b = face.BoundingBox()
        if face.geomType() != "CYLINDER":
            continue
        c = face.Center()
        r = math.hypot(c.x - 0.0, c.y - 0.0)
        # the cylinder's radius: the distance from the axis to the face
        try:
            rr = face.radius()
        except Exception:
            rr = float("nan")
        print("   CYLINDER r %8.3f  the area %10.2f  the centre (x %7.2f, "
              "y %7.2f) r_from_axis %7.2f"
              % (rr, face.Area(), c.x, c.y, r))
    print()

    # the expected full annulus
    full = math.pi * (128.3 ** 2 - 66.0 ** 2)
    print("a full annulus r 66..128.3 would be %.1f mm^2, so the holes "
          "total %.1f mm^2" % (full, full - ceiling.Area() + math.pi * 17.0**2 * 3))
    print()

    # which parts overlap the ceiling?
    print("THE PARTS THAT OVERLAP THE CEILING PLATE")
    for name, part in list(comp.items()) + list(new_parts.items()):
        if name == "v29_chamber_ceiling":
            continue
        try:
            shared = ceiling.intersect(part)
            shared = shared.clean()
            v = shared.Volume()
        except Exception:
            continue
        if v > 0.5:
            b = shared.BoundingBox()
            print("   %-44s %10.1f mm^3  z %7.2f..%7.2f"
                  % (name, v, b.zmin, b.zmax))
    return 0


if __name__ == "__main__":
    sys.exit(main())
