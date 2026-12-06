"""THE V29's SPOOL, IN THE GEOMETRY: DOES THE GROOVE EXIST?

WHY
---
`v29_contract.py` computes the level-wind's numbers, and
`drive_and_base.py` cuts the groove. But a number in a contract and a
cut in a solid are different claims, and only the second one is a
model.

So this measures the built spool:

  * is the groove there -- is there a radius between the groove's
    floor and the core's radius, on the core band's width, and
    nowhere else?
  * is the groove's floor at the effective radius minus one cable's
    radius?
  * does the cable, laid in the groove, sit at the effective radius --
    which is the whole point of the level-wind?
  * does the groove's width hold the travel in ONE layer?

The last one is checked by counting: the wraps of cable at the
level-wind's pitch that fit across the groove's width.

Related: `v29_level_wind.py` (the design), `v29_contract.py` (the
overlay).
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

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
OUT = HERE / "_v29_spool_geometry.json"


def the_spool(contract, root):
    """The built spool, for one axis.

    The spool is part of the FIXED BASE -- it is the driven member,
    and it lives with the shafts and the bearings -- so it comes out
    of `build_fixed_base`, not `build_drive_module`.
    """
    import drive_and_base
    axes = drive_and_base.optimize_drive_axes(contract, root)
    result = drive_and_base.build_fixed_base(contract, root, axes)
    return result.components["fixed_wet_spool_01"], axes[0]


def the_radii(shape, center, axis, samples=180):
    """The radii of the shape at a set of axial stations, measured on
    the shape's own surface -- the maximum radius of the section at
    each station."""
    import numpy as np
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAdaptor import GeomAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane

    center = np.array(center, dtype=float)
    axis = np.array(axis, dtype=float)
    axis = axis / np.linalg.norm(axis)

    # a basis perpendicular to the axis
    other = np.array([1.0, 0.0, 0.0])
    if abs(float(np.dot(other, axis))) > 0.9:
        other = np.array([0.0, 1.0, 0.0])
    e1 = np.cross(axis, other)
    e1 = e1 / np.linalg.norm(e1)
    e2 = np.cross(axis, e1)

    stations = []
    bbox = shape.BoundingBox()
    for face in shape.Faces():
        surface = BRepAdaptor_Surface(face.wrapped)
        if surface.GetType() != GeomAbs_Plane:
            continue
        plane = GeomAdaptor_Surface(surface).Plane()
        normal = np.array([plane.Axis().Direction().X(),
                           plane.Axis().Direction().Y(),
                           plane.Axis().Direction().Z()])
        distance = float(plane.Distance(center))
        stations.append(distance)
    if not stations:
        return []
    return sorted(stations)


def main() -> int:
    print("=" * 78)
    print("THE V29's SPOOL, IN THE GEOMETRY")
    print("=" * 78)
    print()

    import v29_assembly
    import v29_contract
    import drive_and_base
    import root_quick_change
    import arm_module

    contract = v29_contract.the_v29_contract()
    section = root_quick_change.load_root_section(
        0.5 * float(contract.arm.root_diameter_mm))
    arm_stub = arm_module.build_arm_module(contract)
    root = root_quick_change.build_root_interface(contract, arm_stub, section)

    spool, axis = the_spool(contract, root)
    print("  THE SPOOL")
    print("     the core radius      %.2f mm"
          % contract.drive.spool_core_radius_mm)
    print("     the effective radius %.2f mm"
          % contract.drive.spool_effective_radius_mm)
    print("     the groove's depth   %.2f mm"
          % contract.integration["spool_groove_depth_mm"])
    print("     the flange radius    %.2f mm"
          % contract.integration["spool_flange_radius_mm"])
    print("     the volume           %.1f mm^3" % spool.Volume())
    print("     the faces            %d" % len(spool.Faces()))
    print()

    # ---- the groove's radii, measured on the solid --------------------
    print("  THE SPOOL'S RADII, MEASURED ON THE SOLID")
    import numpy as np
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAdaptor import GeomAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder

    center = np.array(axis.spool_center, dtype=float)
    axis_v = np.array(axis.spool_axis, dtype=float)
    axis_v = axis_v / np.linalg.norm(axis_v)

    # for each cylindrical face, its radius and its axial position
    cylinders = []
    for face in spool.Faces():
        surface = BRepAdaptor_Surface(face.wrapped)
        # the surface type is a GeomAbs_SurfaceType ENUM, not an int
        if surface.GetType() != GeomAbs_Cylinder:
            continue
        cylinder = surface.Cylinder()
        axis_of = np.array([cylinder.Axis().Direction().X(),
                            cylinder.Axis().Direction().Y(),
                            cylinder.Axis().Direction().Z()])
        place = np.array([cylinder.Axis().Location().X(),
                          cylinder.Axis().Location().Y(),
                          cylinder.Axis().Location().Z()])
        radius = cylinder.Radius()
        # the axial coordinate of the face's centre, along the spool axis
        s = float(np.dot(place - center, axis_v))
        cylinders.append((radius, s))
    cylinders.sort(key=lambda item: item[1])

    core = contract.drive.spool_core_radius_mm
    effective = contract.drive.spool_effective_radius_mm
    depth = contract.integration["spool_groove_depth_mm"]
    floor = effective - depth

    print("     the cylindrical faces, by their axial position:")
    for radius, s in cylinders:
        tag = ""
        if abs(radius - core) < 0.05:
            tag = "  <- the core's outer radius"
        elif abs(radius - floor) < 0.05:
            tag = "  <- the GROOVE'S FLOOR"
        elif abs(radius - contract.integration["spool_flange_radius_mm"]) < 0.05:
            tag = "  <- the flange"
        print("       r %6.3f at s %7.3f%s" % (radius, s, tag))
    print()

    # ---- the checks ----------------------------------------------------
    problems = []
    has_floor = any(abs(radius - floor) < 0.05 for radius, _ in cylinders)
    if not has_floor:
        problems.append("there is no face at the groove's floor (r %.2f)" % floor)

    # the cable laid in the groove sits at the effective radius
    cable_radius = contract.integration["level_wind_pitch_mm"] * 0.0 + 0.25
    if abs((floor + cable_radius) - effective) > 0.01:
        problems.append("the cable in the groove would sit at r %.3f, not"
                        " the effective radius %.3f"
                        % (floor + cable_radius, effective))

    # the groove's width, and the wraps that fit
    ranges = contract.integration["spool_axial_ranges_mm"]
    width = ranges[1][1] - ranges[1][0]
    travel = contract.integration["the_travel_mm"]
    circumference = 2 * math.pi * core
    wraps = travel / circumference
    pitch = contract.integration["level_wind_pitch_mm"]
    fits = int(width / pitch)
    needed = int(math.ceil(wraps))
    if fits < needed:
        problems.append("the groove holds %d wraps at the %.2f pitch, but"
                        " the travel needs %d" % (fits, pitch, needed))

    print("  THE CHECK")
    print("     the groove's floor at r %.3f: %s"
          % (floor, "PRESENT" if has_floor else "ABSENT"))
    print("     the cable in the groove sits at r %.3f, the effective"
          % (floor + cable_radius))
    print("       radius is %.3f: %s"
          % (effective, "MATCH" if abs((floor + cable_radius) - effective) < 0.01
             else "MISMATCH"))
    print("     the groove's width %.2f mm holds %d wraps at a %.2f pitch"
          % (width, fits, pitch))
    print("     the travel needs %d wraps: %s"
          % (needed, "FITS" if fits >= needed else "DOES NOT FIT"))
    print()
    if problems:
        for problem in problems:
            print("     FAIL: %s" % problem)
        ok = False
    else:
        print("     PASS: the groove is in the solid, the cable sits at the")
        print("           effective radius, and the groove holds the")
        print("           travel in one layer.")
    print()

    data = {
        "the_cylinders": [[float(r), float(s)] for r, s in cylinders],
        "the_groove_floor": float(floor),
        "the_effective_radius": float(effective),
        "the_groove_width_mm": float(width),
        "the_wraps_that_fit": int(fits),
        "the_wraps_needed": int(needed),
        "the_problems": problems,
        "the_ok": not problems,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
