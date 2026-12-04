"""Why is segment 5 made of 24 disjoint solids?

Measures the common volume between consecutive unit bodies, and whether
each unit's own shell and core column overlap.
"""
from __future__ import annotations

import sys

import cadquery as cq

from v28_build import CORE_SCALE, Dovetail, build_arm
from v28_design import core_profile_uniform_curl, solve_for_target

FROZEN = dict(
    length_mm=1000.0,
    root_drum_radius_mm=60.0,
    tip_drum_radius_mm=2.5,
    dtheta_deg=30,
    p=0.5,
    elastic_percent=1.0,
)


def common(a, b):
    try:
        inter = a.intersect(b)
        return inter.Volume() if inter is not None else 0.0
    except Exception as exc:
        return -1.0


def main():
    lay = solve_for_target(**FROZEN)
    dw = Dovetail(width_mm=12.0, height_mm=4.0, length_mm=16.0, clearance_mm=0.2)
    core_radii = core_profile_uniform_curl(lay, scale=CORE_SCALE)
    armb = build_arm(
        layout=lay,
        segment_target_mm=250.0,
        wall_thickness_mm=1.2,
        dovetail=dw,
        core_radii=core_radii,
    )
    arm = armb.arm
    units = arm.unit_bodies
    arm2d = arm.arm2d

    print("=== consecutive unit overlap (arm order: tip first) ===")
    print("   j   j+1   common mm3   unit j solids")
    for j in range(len(units) - 1):
        c = common(units[j], units[j + 1])
        if j < 4 or j > 18 or j % 6 == 0 or j == len(units) - 2:
            print(
                "  %3d  %3d   %12.4f      %d"
                % (j, j + 1, c, len(units[j].Solids()))
            )

    print("\n=== unit extents and radii ===")
    for j in (0, 1, 2, 10, 20, 21, 30, 42):
        u = arm2d.units[j]
        bb = units[j].BoundingBox()
        print(
            "  j=%2d  arm2d x %8.3f..%8.3f   body bbox x %8.3f..%8.3f  vol %8.4f cm3  solids %d"
            % (
                j,
                u.x_start,
                u.x_end,
                bb.xmin,
                bb.xmax,
                units[j].Volume() / 1000.0,
                len(units[j].Solids()),
            )
        )

    print("\n=== where does the unit's material sit, radially? ===")
    for j in (0, 1, 21, 42):
        u = arm2d.units[j]
        x = (u.x_start + u.x_end) / 2.0
        for r0, r1, tag in ((0.0, 1.0, "r 0-1"), (1.0, 3.0, "r 1-3"), (3.0, 1e9, "r>3")):
            cyl = (
                cq.Workplane("XY")
                .circle(max(r1, r0 + 0.01))
                .circle(r0)
                .extrude(0.6)
                .val()
                .rotate((0, 0, 0), (0, 1, 0), 90.0)
                .translate((x - 0.3, 0.0, 0.0))
            )
            c = common(units[j], cyl)
            print("  j=%2d x=%8.2f %-8s common %10.4f mm3" % (j, x, tag, c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
