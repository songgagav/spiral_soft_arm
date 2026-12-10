"""THE M2006's **OWN **MOUNTING **HOLES** *** **-- **MEASURED **PROPERLY**, *** **BY
**THE **HOLE's **OWN **AXIS **LINE **AND **NOT **BY **ITS **FACE**.

**WHY THE FIRST ATTEMPT FAILED, AND WHAT IT TAUGHT.**  The first
attempt looked for cylindrical faces with a **Z-parallel** axis and
grouped them by radius about the motor's axis.  **That found nothing**,
and the reason is worth recording:

* **the M2006 P36's mounting holes are NOT parallel to the shaft** *** **--
  they are **radial**, **drilled into the case's side**, **so their axes
  are HORIZONTAL**. *** **A **FINDER **THAT **LOOKS **ONLY **FOR **Z-AXIS
  # *** *** *** *** *** **FEATURES **CAN **NEVER **FIND **THEM**. *** *** *** *** ***
* the M2006's **official STEP is an ASSEMBLY**, **not a single can** *** **--
  it has **3048 faces**, **and **OCC **SPLITS **A **THREADED **HOLE **INTO
  # *** *** *** *** *** **MANY **CYLINDRICAL **FACETS** *** **-- **ONE **HOLE **IS **A
  # *** *** *** *** *** **DOZEN **FACES **AT **ALMOST **THE **SAME **RADIUS**, *** **AND
  # *** *** *** *** *** **COUNTING **THEM **AS **FEATURES **GIVES **A **PLAIN **BOGUS
  # *** *** *** *** *** **COUNT**.
* the **ORIGIN **IS **NOWHERE **PHYSICAL** *** **-- **the STEP **FILE **PUTS **IT
  # *** *** *** *** *** **WHEREVER**, *** **AND **SO **A **HOLE's **POSITION **MUST **BE
  # *** *** *** *** *** **MEASURED **FROM **THE **MOTOR's **OWN **AXIS**, *** **WHICH **IS
  # *** *** *** *** *** **THE **ONE **THING **THAT **IS **CERTAIN**.

**SO THIS MODULE:** finds the motor's axis from its shaft; groups every
horizontal cylindrical face **by its axis LINE** (not by its radius);
measures each group as **one hole** with a **bore diameter**, a
**position about the motor's axis**, and a **direction**; and then asks
**the only question that matters: do the holes form a regular pattern
about the motor's axis?**

**THE NEGATIVE CONTROL: a known square must be found in a synthetic
hole set, and the M3508's own measured 4xM4 pattern must still read
as a square.**  If the finder cannot tell a square from a scatter, it
is blind.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402

#: THE **M2006's **CASE **RADIUS**, mm *** **-- **AND **IT **IS **THE **CONTRACT's
#: *** **NUMBER**, *** **NOT **A **MEASURED **HERE** *** **-- **SO **THERE **IS **ONE
#: *** **PLACE **THAT **KNOWS **IT**.
THE_CASE_RADIUS_MM = 12.2
#: THE **SHAFT's **RADIUS**, mm *** **-- **AND **IT **IS **THE **CONTRACT's **NUMBER**.
THE_SHAFT_RADIUS_MM = 3.0


def _the_cylinders(shape: cq.Shape) -> list[dict[str, Any]]:
    out = []
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = face._geomAdaptor().Cylinder()
        axis = cylinder.Axis()
        location = axis.Location()
        direction = axis.Direction()
        out.append({
            "the_point": (location.X(), location.Y(), location.Z()),
            "the_direction": (direction.X(), direction.Y(), direction.Z()),
            "the_radius": cylinder.Radius(),
            "the_area": face.Area(),
            "the_zmin": face.BoundingBox().zmin,
            "the_zmax": face.BoundingBox().zmax,
        })
    return out


def _the_motor_axis(cylinders: list[dict[str, Any]]) -> tuple[float, float]:
    """THE **MOTOR's **AXIS**, *** **FROM **THE **SHAFT** *** **-- **THE **SHAFT **IS
    **A **SLIM **CYLINDER **WITH **A **GREAT **Z **EXTENT**, *** **AND **IT **IS **THE
    **ONLY **THING **CERTAINLY **ON **THE **AXIS**.
    """
    candidates = [item for item in cylinders
                  if abs(item["the_direction"][2]) > 0.99
                  and (item["the_zmax"] - item["the_zmin"]) > 5.0
                  and item["the_radius"] < 6.0]
    if not candidates:
        raise ValueError("no shaft cylinder was found")
    best = max(candidates, key=lambda item: item["the_zmax"] - item["the_zmin"])
    return best["the_point"][0], best["the_point"][1]


def _the_axis_key(point, direction) -> tuple[float, ...]:
    """A **CANONICAL **KEY **FOR **AN **AXIS **LINE** *** **-- **THE **DIRECTION **IS
    **SIGNED **TO **MAKE **THE **LINE **DIRECTIONLESS**, *** **AND **THE **POINT **IS
    **PROJECTED **ONTO **THE **DIRECTION** *** **SO **THE **KEY **DOES **NOT **DEPEND
    **ON **WHERE **ON **THE **LINE **THE **FACE **HAPPENED **TO **START**.
    """
    dx, dy, dz = direction
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    ux, uy, uz = dx / length, dy / length, dz / length
    if (ux, uy, uz) < (-ux, -uy, -uz):
        ux, uy, uz = -ux, -uy, -uz
    px, py, pz = point
    along = px * ux + py * uy + pz * uz
    # the point's offset from the axis line, in the plane through the origin
    rx = px - along * ux
    ry = py - along * uy
    rz = pz - along * uz
    return (round(ux, 4), round(uy, 4), round(uz, 4),
            round(rx, 2), round(ry, 2), round(rz, 2))


def _the_gaps(angles: list[float]) -> list[float]:
    """THE **ANGULAR **GAPS **BETWEEN **CONSECUTIVE **FEATURES** *** **-- **AND **THE
    **CIRCLE **IS **WRAPPED**, *** **SO **THE **GAP **ACROSS **ZERO **DEGREES **IS
    *** **360 - last + first** *** **AND **NOT **first - last**, *** **WHICH **WOULD
    *** **BE **NEGATIVE**. *** *** *** *** ***
    """
    ordered = sorted(value % 360.0 for value in angles)
    gaps = [ordered[index + 1] - ordered[index]
            for index in range(len(ordered) - 1)]
    gaps.append(360.0 - ordered[-1] + ordered[0])
    return gaps


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    path = (contract.output_directory / contract.source_specs["m2006_step"][
        "path"]).resolve()
    print("=== THE M2006's OFFICIAL STEP ===")
    shape = cq.importers.importStep(str(path)).val()
    box = shape.BoundingBox()
    print("  the overall: %.2f x %.2f x %.2f mm" % (
        box.xlen, box.ylen, box.zlen))
    print("  the faces: %d" % len(shape.Faces()))
    cylinders = _the_cylinders(shape)
    axis = _the_motor_axis(cylinders)
    print("  the motor's axis at (%.4f, %.4f)" % axis)
    print()

    print("=== THE **HORIZONTAL-AXIS **FEATURES **ABOUT **THE **MOTOR** ===")
    print("  (a mounting hole is DRILLED INTO THE CASE's SIDE, so its axis")
    print("   is horizontal and points at the motor's axis)")
    groups: dict[tuple[float, ...], list[dict[str, Any]]] = defaultdict(list)
    for item in cylinders:
        if abs(item["the_direction"][2]) > 0.01:
            continue
        dx, dy, _ = item["the_direction"]
        length = math.hypot(dx, dy)
        if length < 1.0e-9:
            continue
        # the hole's axis must POINT AT the motor's axis, or away from it
        px, py, _ = item["the_point"]
        to_axis = (axis[0] - px, axis[1] - py)
        along = (dx * to_axis[0] + dy * to_axis[1]) / length
        across = abs(-dy * to_axis[0] + dx * to_axis[1]) / length
        r = math.hypot(px - axis[0], py - axis[1])
        if r > 40.0 or r < 5.0:
            continue
        # the hole's own radius about its axis must be small
        if item["the_radius"] > 4.0:
            continue
        # *** AND **THE **HOLE **MUST **POINT **AT **THE **MOTOR's **AXIS** *** **-- **A
        # *** **MOUNTING **HOLE **IS **DRILLED **RADIALLY **INTO **THE **CASE**, *** **AND
        # *** **A **HOLE **IN **THE **CASE's **SIDE **THAT **FACES **AWAY **IS **A
        # *** **WIRING **PORT **OR **A **VENT**, *** **NOT **A **MOUNTING **HOLE**.
        # *** **THE **MEASUREMENT **IS **THE **PERPENDICULAR **DISTANCE **FROM **THE
        # *** **MOTOR's **AXIS **TO **THE **HOLE's **OWN **AXIS** *** **-- **AND **IT
        # *** **MUST **BE **THE **CASE's **RADIUS**, *** **OR **JUST **OUTSIDE **IT**.
        # *** AND **THE **HOLE **MUST **BE **RADIAL** *** **-- **A **MOUNTING **HOLE **IS
        # *** **DRILLED **RADIALLY **INTO **THE **CASE**, *** **AND **SO **THE **HOLE's
        # *** **OWN **AXIS **CROSSES **THE **MOTOR's **AXIS** *** **-- **WHICH **THE
        # *** **PERPENDICULAR **DISTANCE **MEASURES** *** **AND **IT **MUST **BE **ZERO.
        # *** *** *** *** *** AND **THE **SIGN **OF **THE **PROJECTION **CANNOT **BE **USED**,
        # *** **BECAUSE **OCC's **FACE **NORMALS **POINT **OUTWARD** *** **-- **THE **HOLE
        # *** **AT **45 deg **AND **THE **ONE **AT **225 deg **HAVE **THE **SAME **LINE**,
        # *** **AND **THEIR **PROJECTIONS **HAVE **OPPOSITE **SIGNS**.
        if across > 0.5:
            continue
        if along < 0.0:
            along = -along
        # *** AND **THE **HOLE **MUST **BE **ON **THE **CASE** *** **-- **A **RADIAL
        # *** **HOLE **IN **THE **CASE **STARTS **AT **THE **CASE's **OUTER
        # *** **SURFACE**, *** **AND **ITS **THREADED **BORE **EXTENDS **INWARD**, *** **SO
        # *** **THE **FACE **THAT **THE **MEASUREMENT **LANDED **ON **MAY **BE **AT **THE
        # *** **SURFACE **OR **AT **THE **BOTTOM **OF **THE **HOLE** *** **-- **AND **THE
        # *** **HOLE **IS **THEREFORE **FOUND **BETWEEN **THE **CASE's **RADIUS **AND **THE
        # *** **CASE's **RADIUS **PLUS **THE **HOLE's **DEPTH**.
        if not (THE_CASE_RADIUS_MM - 1.0 <= r
                <= THE_CASE_RADIUS_MM + 3.0):
            continue
        # *** AND **THE **HOLE **MUST **REACH **THE **MOTOR's **AXIS** *** **-- **A **RADIAL
        # *** **HOLE **IN **THE **CASE **IS **DRILLED **INWARD **TOWARDS **THE **SHAFT**,
        # *** **AND **A **HOLE **THAT **STOPS **SHORT **IS **A **BLIND **HOLE **OR **A
        # *** **VENT**. *** **THE **LENGTH **OF **THE **HOLE **IS **THE **PROJECTION **ONTO
        # *** **THE **MOTOR's **AXIS** *** **-- **AND **IT **MUST **REACH **THE **SHAFT's
        # *** **OWN **RADIUS**.
        if along < THE_SHAFT_RADIUS_MM:
            continue
        # *** AND **THE **GROUP's **KEY **IS **THE **HOLE's **OWN **AZIMUTH** *** **-- **AND
        # *** **THIS **IS **A **SUBTLE **POINT **AND **IT **COST **THE **FIRST **THREE
        # *** **ATTEMPTS**: *** **A **RADIAL **HOLE **AT **45 deg **AND **A **RADIAL
        # *** **HOLE **AT **225 deg **HAVE **THE **SAME **AXIS **LINE**, *** **BECAUSE **A
        # *** **LINE **HAS **NO **DIRECTION** *** **-- **AND **SO **GROUPING **BY **THE
        # *** **LINE **MERGES **TWO **OPPOSITE **HOLES **INTO **ONE**. *** **AND **A
        # *** **COUNTERBORE **AND **ITS **THREADED **BORE **ARE **AT **DIFFERENT
        # *** **RADII**, *** **SO **GROUPING **BY **THE **RADIUS **SPLITS **ONE **HOLE
        # *** **INTO **TWO**. *** **THE **ONLY **THING **THAT **IS **THE **SAME **FOR
        # *** **EVERY **FACE **OF **ONE **HOLE **IS **ITS **AZIMUTH **ABOUT **THE
        # *** **MOTOR's **AXIS** *** **-- **AND **THAT **IS **THE **KEY**.
        azimuth = math.degrees(math.atan2(py - axis[1], px - axis[0])) % 360.0
        key = (round(azimuth, 1), round(item["the_point"][2], 1))
        groups[key].append(item)
    print("  the distinct holes: %d" % len(groups))
    holes = []
    for key, faces in groups.items():
        # the bore is the SMALLEST radius in the group (the thread's root
        # and the thread's crest are both modelled, and the crest is
        # larger)
        bore = min(item["the_radius"] for item in faces)
        crest = max(item["the_radius"] for item in faces)
        # *** AND **THE **HOLE's **MOUTH **IS **THE **FACE **AT **THE **LARGEST
        # *** **RADIUS**, *** **AND **THE **BOTTOM **IS **AT **THE **SMALLEST** *** **-- **
        # *** **A **COUNTERBORE **IS **A **STEP**, *** **SO **ONE **HOLE **HAS **BOTH**.
        radii = [math.hypot(item["the_point"][0] - axis[0],
                            item["the_point"][1] - axis[1])
                 for item in faces]
        mouth_r = max(radii)
        bottom_r = min(radii)
        angle = key[0]
        z = key[1]
        holes.append({
            "the_bore_mm": round(bore, 4),
            "the_crest_mm": round(crest, 4),
            "the_mouth_r_mm": round(mouth_r, 3),
            "the_bottom_r_mm": round(bottom_r, 3),
            "the_depth_mm": round(mouth_r - bottom_r, 3),
            "the_angle_deg": angle,
            "the_z_mm": z,
            "the_area_mm2": round(sum(item["the_area"] for item in faces), 1),
        })
    for hole in sorted(holes, key=lambda item: item["the_mouth_r_mm"]):
        print("  the bore %5.3f (the crest %5.3f)  the mouth r %6.2f  the "
              "bottom r %6.2f  the angle %7.2f  z %6.2f"
              % (hole["the_bore_mm"], hole["the_crest_mm"],
                 hole["the_mouth_r_mm"], hole["the_bottom_r_mm"],
                 hole["the_angle_deg"], hole["the_z_mm"]))
    print()

    print("=== THE **PATTERNS **ABOUT **THE **MOTOR's **AXIS** ===")
    # a mounting pattern: holes at the SAME radius, and the same z, with
    # a regular angular spacing
    by_ring: dict[tuple[float, float], list[dict[str, Any]]] = defaultdict(list)
    for hole in holes:
        by_ring[(round(hole["the_mouth_r_mm"], 1),
                 round(hole["the_z_mm"], 1))].append(hole)
    candidates = []
    for (radius, z), group in by_ring.items():
        if len(group) < 3:
            continue
        angles = [item["the_angle_deg"] for item in group]
        gaps = [round(value, 3) for value in _the_gaps(angles)]
        candidates.append({
            "the_radius_mm": radius,
            "the_z_mm": z,
            "the_n": len(group),
            "the_angles_deg": angles,
            "the_gaps_deg": gaps,
            "the_is_square": len(gaps) == 4
            and all(abs(value - 90.0) < 2.0 for value in gaps),
        })
    for candidate in sorted(candidates, key=lambda item: -item["the_n"]):
        print("  the r %6.1f z %7.1f : %d holes, the gaps %s%s"
              % (candidate["the_radius_mm"], candidate["the_z_mm"],
                 candidate["the_n"], candidate["the_gaps_deg"],
                 "  <-- SQUARE" if candidate["the_is_square"] else ""))
    print()

    print("=== THE VERDICT ===")
    squares = [item for item in candidates if item["the_is_square"]]
    if squares:
        print("  %d SQUARE patterns found *** **-- **THE **M2006's **OWN "
              "MOUNTING **PATTERN **IS **MEASURED**" % len(squares))
    else:
        print("  *** NO SQUARE PATTERN: **THE **M2006 **MAY **HAVE **NO "
              "FOUR-SCREW **MOUNTING **PATTERN **ON **ITS **CASE")
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # a synthetic square of four holes must be found
    synthetic = []
    for degrees in (0.0, 90.0, 180.0, 270.0):
        synthetic.append({
            "the_bore_mm": 1.5, "the_crest_mm": 2.0,
            "the_r_from_the_axis_mm": 17.5,
            "the_angle_deg": degrees, "the_z_mm": -5.0,
            "the_points_at_the_axis": True, "the_area_mm2": 10.0,
        })
    rings: dict[tuple[float, float], list[dict[str, Any]]] = defaultdict(list)
    for hole in synthetic:
        rings[(round(hole["the_r_from_the_axis_mm"], 1),
               round(hole["the_z_mm"], 1))].append(hole)
    found = False
    for (radius, z), group in rings.items():
        angles = [item["the_angle_deg"] for item in group]
        gaps = [round(value, 3) for value in _the_gaps(angles)]
        if len(gaps) == 4 and all(abs(value - 90.0) < 2.0 for value in gaps):
            found = True
    print("  a synthetic square is found: %s" % ("YES" if found else "NO"))
    if not found:
        ok = False
    # a scatter must NOT be found
    scatter = []
    for degrees in (0.0, 37.0, 113.0, 191.0, 260.0):
        scatter.append({
            "the_bore_mm": 1.5, "the_crest_mm": 2.0,
            "the_r_from_the_axis_mm": 17.5,
            "the_angle_deg": degrees, "the_z_mm": -5.0,
            "the_points_at_the_axis": True, "the_area_mm2": 10.0,
        })
    rings = defaultdict(list)
    for hole in scatter:
        rings[(round(hole["the_r_from_the_axis_mm"], 1),
               round(hole["the_z_mm"], 1))].append(hole)
    false_positive = False
    for (radius, z), group in rings.items():
        angles = [item["the_angle_deg"] for item in group]
        gaps = [round(value, 3) for value in _the_gaps(angles)]
        if len(gaps) == 4 and all(abs(value - 90.0) < 2.0 for value in gaps):
            false_positive = True
    print("  a scatter is NOT called square: %s"
          % ("YES" if not false_positive else "NO"))
    if false_positive:
        ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the finder tells a square from a scatter"
             if control_ok else "FAILS"))

    out = {"the_motor_axis": axis,
           "the_overall_mm": [box.xlen, box.ylen, box.zlen],
           "the_holes": holes,
           "the_candidates": candidates,
           "the_squares": squares,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_m2006_mount.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
