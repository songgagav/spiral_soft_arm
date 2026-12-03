"""WHERE CAN THE LEVEL-WIND'S IDLER ACTUALLY GO?

THE PROBLEM
-----------
The contract wants a guide roller of r >= 25 mm on the arm's side of
the spool's flange. That roller CANNOT BE FITTED. The flange's
r = 17 and the drive plate together leave no room for it, and a
boolean check against the built base confirms the collision.

SO: WHAT DOES FIT?

This script does not guess. It SWEEPS the idler's position over the
drive pod, boolean-checks every candidate against the BUILT base and
the BUILT spool, and reports the positions with clearance.

THE SWEEP
---------
The idler is a cylinder of radius r whose axis is PARALLEL to the
spool's axis (tangential), so that sweeping it along the spool's
axis lays the cable down across the groove.

Its axis is placed at:
  * a radius from the spool's axis, in the plane containing the
    spool's axis and the vertical;
  * an axial position along the spool's axis (which is what the
    carriage traverses).

For each candidate:
  * does it touch the built base?
  * does it touch the built spool?
  * is its top AT the cable's tangent line (so the cable is guided)?

THE TWO ROLES THE IDLER HAS TO PLAY
------------------------------------
1. It has to guide the cable as it leaves the groove, so its top
   must be at the cable's tangent line -- that fixes its height.
2. It has to sweep along the spool's axis to lay the cable down, so
   its axis has to be parallel to the spool's.

AND IT MUST NOT TOUCH ANYTHING.

THE ANSWER THIS SCRIPT EXPECTS
-------------------------------
The idler can sit BESIDE the spool, pressing the cable onto the
groove's floor -- that is the classical "fairlead" position, and it
is where a winch's guide lives. Whether there is room for it depends
on the base, which is why the answer has to be measured and not
argued.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_guide_sweep.json"

#: the idler's radius. It is NOT 25 mm -- that cannot be fitted. A
#: thin idler on a spring arm is the winching solution, and the bend
#: count is low: the spool turns 2.84 times over the whole travel.
IDLER_RADIUS_MM = 4.0
#: the idler's width: the groove's width plus the clearance.
IDLER_WIDTH_MM = 3.6


def main() -> int:
    print("=" * 78)
    print("WHERE CAN THE LEVEL-WIND'S IDLER GO?")
    print("=" * 78)
    print()

    import numpy as np
    import cadquery as cq

    import v29_contract
    import drive_and_base
    import root_quick_change
    import arm_module

    contract = v29_contract.the_v29_contract()
    section = root_quick_change.load_root_section(
        0.5 * float(contract.arm.root_diameter_mm))
    stub = arm_module.build_arm_module(contract)
    root = root_quick_change.build_root_interface(contract, stub, section)
    axes = drive_and_base.optimize_drive_axes(contract, root)

    base = drive_and_base.build_fixed_base(contract, root, axes)
    base_solids = []
    for name, shape in base.components.items():
        try:
            for solid in shape.Solids():
                base_solids.append((name, solid))
        except Exception:
            pass
    print("  the base: %d parts, %d solids"
          % (len(base.components), len(base_solids)))

    spool = base.components["fixed_wet_spool_01"]
    spool_solids = list(spool.Solids())

    axis = axes[0]
    spool_c = np.array(axis.spool_center, dtype=float)
    spool_axis = np.array(axis.spool_axis, dtype=float)
    spool_axis = spool_axis / np.linalg.norm(spool_axis)
    radial = np.array([spool_c[0], spool_c[1], 0.0], dtype=float)
    radial = radial - np.dot(radial, spool_axis) * spool_axis
    radial = radial / np.linalg.norm(radial)
    up = -np.cross(spool_axis, radial)

    effective = float(contract.drive.spool_effective_radius_mm)
    cable_line_z = float(spool_c[2]) - effective
    print("  the spool's centre %s" % ", ".join("%.2f" % v for v in spool_c))
    print("  the cable's tangent line z = %.3f" % cable_line_z)
    print("  the idler's radius %.1f, its width %.1f" % (IDLER_RADIUS_MM,
                                                         IDLER_WIDTH_MM))
    print()

    # ---- the sweep -----------------------------------------------------
    # The idler's axis is parallel to the spool's, so it is placed at
    # (a radius from the spool's axis, in the radial/vertical plane)
    # and (an axial position along the spool's axis).
    #
    # THE CABLE'S TANGENT LINE IS AT THE SPOOL'S BOTTOM, so the idler
    # that guides the cable must have its TOP on that line -- which
    # fixes its height at cable_line_z - IDLER_RADIUS_MM.
    idler_z = cable_line_z - IDLER_RADIUS_MM

    candidates = []
    # the radius from the spool's axis: from the spool's own surface
    # outward, i.e. from 15.25 (the groove's floor) to 40
    for radius_from_axis in [16.0, 18.0, 20.0, 22.0, 25.0, 28.0, 30.0, 35.0, 40.0]:
        # the idler's centre is at that radius from the spool's axis,
        # on the DOWN side (the cable's side)
        # the spool's centre is at z=17.75; the idler is below it.
        # the idler's centre's height is fixed at idler_z, so the
        # radius from the spool's axis is
        #   sqrt(dx^2 + (17.75 - idler_z)^2)
        # -> dx = sqrt(r^2 - dz^2), which needs r > dz.
        dz = float(spool_c[2]) - idler_z
        if radius_from_axis <= dz:
            continue
        dx = math.sqrt(radius_from_axis ** 2 - dz ** 2)
        for sign in (+1.0, -1.0):
            # the idler's axis is at the spool's radius minus dx,
            # along the radial
            offset = sign * dx
            centre = np.array([spool_c[0], spool_c[1], idler_z]) + \
                radial * (-offset)
            # the axial position along the spool's axis: the groove's
            # band, and just outside it
            for axial in (-3.0, -1.8, 0.0, 1.8, 3.0):
                point = centre + spool_axis * axial
                candidates.append((radius_from_axis, sign, axial, point))

    print("  THE SWEEP: %d candidates" % len(candidates))
    print()

    feasible = []
    for radius_from_axis, sign, axial, point in candidates:
        # the idler: a cylinder whose axis is along the spool's axis
        roller = (cq.Workplane("XY")
                  .circle(IDLER_RADIUS_MM)
                  .extrude(IDLER_WIDTH_MM)
                  .translate((0.0, 0.0, -IDLER_WIDTH_MM / 2.0)))
        # the local frame: X along the spool's axis, Y along up,
        # Z along the radial
        rotation = np.column_stack([spool_axis, up, radial])
        if np.linalg.det(rotation) < 0:
            rotation = np.column_stack([spool_axis, up, -radial])
        from OCP.gp import gp_Trsf
        trsf = gp_Trsf()
        trsf.SetValues(
            float(rotation[0][0]), float(rotation[0][1]), float(rotation[0][2]), 0.0,
            float(rotation[1][0]), float(rotation[1][1]), float(rotation[1][2]), 0.0,
            float(rotation[2][0]), float(rotation[2][1]), float(rotation[2][2]), 0.0)
        solid = roller.val().moved(cq.Location(trsf))
        solid = solid.translate(cq.Vector(*point))

        clash = 0.0
        clash_name = None
        for name, base_solid in base_solids:
            try:
                piece = base_solid.intersect(solid)
                if piece is None:
                    continue
                volume = piece.Volume()
                if volume > clash:
                    clash = volume
                    clash_name = name
            except Exception:
                continue

        # the idler's distance to the spool's axis
        delta = point - spool_c
        perp = delta - np.dot(delta, spool_axis) * spool_axis
        distance = float(np.linalg.norm(perp))

        if clash <= 1e-6:
            feasible.append({
                "the_radius_from_the_spool_axis_mm": radius_from_axis,
                "the_side": "inward" if sign > 0 else "outward",
                "the_axial_mm": axial,
                "the_centre": [float(v) for v in point],
                "the_distance_to_the_spool_axis_mm": distance,
                "the_clearance_to_the_spool_mm": distance - IDLER_RADIUS_MM
                                                  - effective,
            })

    print("  THE FEASIBLE POSITIONS: %d of %d"
          % (len(feasible), len(candidates)))
    print()
    if feasible:
        # the best is the one closest to the spool's surface, because
        # the closer the idler is to the groove, the more it guides
        feasible.sort(key=lambda c: c["the_distance_to_the_spool_axis_mm"])
        print("     the radius  the side     the axial   the distance"
              "  the clearance")
        for entry in feasible[:14]:
            print("     %6.1f   %-8s  %6.1f   %8.2f   %8.2f"
                  % (entry["the_radius_from_the_spool_axis_mm"],
                     entry["the_side"],
                     entry["the_axial_mm"],
                     entry["the_distance_to_the_spool_axis_mm"],
                     entry["the_clearance_to_the_spool_mm"]))
    print()

    data = {
        "the_idler_radius_mm": IDLER_RADIUS_MM,
        "the_cable_line_z_mm": cable_line_z,
        "the_candidates": len(candidates),
        "the_feasible": feasible,
        "the_feasible_count": len(feasible),
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if feasible else 1


if __name__ == "__main__":
    sys.exit(main())
