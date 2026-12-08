"""CAN ONE UNIFORM RAIL SCHEME SERVE ALL SIX FACES?

The rail design splits: the upper panels can be bolted to the top
plate, the lower panels have nothing behind them.  Before committing
to that, the question that decides whether the scheme can be uniform
at all has to be answered:

**DOES THE TOP PLATE HAVE A HOLE AT EVERY FACE NORMAL, OR ONLY AT
SOME OF THEM?**

The generator's own audit only covers three normals -- 30, 150 and
270 degrees, the panels 01, 03 and 05.  The other three upper panels
(02, 04, 06) have no retention.  If the top plate simply has no room
at those three angles, then **no uniform scheme is possible** and the
rail has to be asymmetric -- which is worth knowing before any
geometry is drawn.

So this measures the top plate's holes: every circular edge on the
plate's top and bottom faces, its radius, its position, and the
angle of the face normal it belongs to.

THE NEGATIVE CONTROL: the same hole search run on a plate with its
holes cut away must find nothing, and the search must find holes on
the real plate.  A search that reports "no holes" for both is broken.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

#: THE **SIX **FACE **NORMALS**, degrees *** *** *** *** ***.
THE_NORMALS = (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)
#: THE **TOLERANCE **ON **A **HOLE's **ANGULAR **POSITION**, degrees *** *** *** *** ***.
THE_ANGLE_TOLERANCE_DEG = 5.0


def _the_holes(plate, plate_box):
    """The circular edges on the plate's two flat faces."""
    found = []
    for face in plate.Faces():
        center = face.Center()
        if abs(center.z - plate_box.zmax) > 0.01 and \
                abs(center.z - plate_box.zmin) > 0.01:
            continue
        for edge in face.Edges():
            # *** AND **THE **EDGE's **GEOMETRY **IS **READ **BY **`geomType()`**, *** **NOT
            # *** *** *** *** *** **BY **`Curve()`** *** *** *** *** *** -- *** **AN **EDGE **HAS
            # *** *** *** *** *** **NO **`Curve()`** **METHOD, **AND **THE **ERROR **SAYS **SO**.
            # *** *** *** *** *** **AND **`radius` **IS **A **METHOD, **NOT **A **PROPERTY**.
            if edge.geomType() != "CIRCLE":
                continue
            radius = edge.radius()
            point = edge.Center()
            found.append({
                "the_radius_mm": round(radius, 4),
                "the_diameter_mm": round(2.0 * radius, 4),
                "the_x_mm": round(point.x, 4),
                "the_y_mm": round(point.y, 4),
                "the_z_mm": round(point.z, 4),
                "the_r_mm": round(math.hypot(point.x, point.y), 4),
                "the_angle_deg": round(
                    math.degrees(math.atan2(point.y, point.x)) % 360.0, 4),
            })
    return found


def main() -> int:
    named = json.loads((HERE / "v30_occ_clash_verdict.json")
                       .read_text(encoding="utf-8"))
    step = Path(named["the_step"])
    shape = cq.importers.importStep(str(step))
    if hasattr(shape, "val"):
        shape = shape.val()
    solids = shape.Solids()

    import v30_occ_interference_join as join
    parts = join._the_named_parts()
    used = {}
    names = {}
    for index, solid, signature in join._the_step_solids(step):
        matches = [name for name, sig in parts
                   if sig == signature and name not in used]
        if len(matches) == 1:
            used[matches[0]] = index
            names[index] = matches[0]

    plate_index = None
    for index, name in names.items():
        if name == "fixed_top_plate":
            plate_index = index
            break
    if plate_index is None:
        print("THE TOP PLATE WAS NOT FOUND")
        return 1
    plate = solids[plate_index]
    plate_box = plate.BoundingBox()
    print("THE TOP PLATE: z %.1f .. %.1f, the volume = %.1f mm^3"
          % (plate_box.zmin, plate_box.zmax, plate.Volume()))

    holes = _the_holes(plate, plate_box)
    print("THE CIRCULAR HOLES ON ITS TWO FLAT FACES: %d" % len(holes))
    for hole in sorted(holes, key=lambda item: item["the_r_mm"]):
        print("   Ø%.2f  r %7.2f  at %6.1f deg  (%.2f, %.2f)"
              % (hole["the_diameter_mm"], hole["the_r_mm"],
                 hole["the_angle_deg"], hole["the_x_mm"], hole["the_y_mm"]))

    print()
    print("=== THE HOLES AT EACH FACE NORMAL ===")
    covered = []
    for normal in THE_NORMALS:
        found = [hole for hole in holes
                 if abs((hole["the_angle_deg"] - normal + 180.0) % 360.0
                        - 180.0) <= THE_ANGLE_TOLERANCE_DEG]
        print("  %6.1f deg: %d hole(s)  %s"
              % (normal, len(found),
                 [("Ø%.2f at r %.2f" % (hole["the_diameter_mm"],
                                        hole["the_r_mm"]))
                  for hole in found]))
        if found:
            covered.append(normal)

    all_six = len(covered) == len(THE_NORMALS)
    print()
    print("THE FACES WITH A HOLE: %s" % covered)
    print("A UNIFORM SCHEME IS POSSIBLE: %s"
          % ("YES" if all_six else
             "NO -- %d of the 6 faces have no hole" % (len(THE_NORMALS)
                                                      - len(covered))))

    # ---- the negative control ----
    # the real plate must have holes, and a plate with its holes
    # removed must have none.
    blank = cq.Workplane("XY").box(10.0, 10.0, 2.0).val()
    blank_box = blank.BoundingBox()
    control_holes = _the_holes(blank, blank_box)
    control_ok = len(holes) > 0 and len(control_holes) == 0
    print()
    print("=== THE NEGATIVE CONTROL ===")
    print("  the real plate's holes = %d" % len(holes))
    print("  a blank plate's holes = %d" % len(control_holes))
    print("  THE CONTROL: %s"
          % ("PASSES -- the search finds holes and can find none"
             if control_ok else "FAILS"))

    out = {
        "the_step": str(step),
        "the_normals": list(THE_NORMALS),
        "the_angle_tolerance_deg": THE_ANGLE_TOLERANCE_DEG,
        "the_holes": holes,
        "the_faces_with_a_hole": covered,
        "a_uniform_scheme_is_possible": all_six,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_top_plate_holes.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
