"""Direct cross-section check: what is actually in ONE unit?

Everything so far has been reasoned from assumptions. This slices a
single unit with a plane and reports the section's edges in
(radius, azimuth) form, plus the connectivity of every print segment.
"""
from __future__ import annotations

import math
import sys

import cadquery as cq

from v28_build import CORE_SCALE, Dovetail, build_arm, _barrel_of
from v28_design import core_profile_uniform_curl, solve_for_target

FROZEN = dict(
    length_mm=1000.0,
    root_drum_radius_mm=60.0,
    tip_drum_radius_mm=2.5,
    dtheta_deg=30,
    p=0.5,
    elastic_percent=1.0,
)


def section_report(solid, x, tag):
    """Cut the solid with the plane x = const and report the section."""
    bb = solid.BoundingBox()
    size = max(bb.xlen, bb.ylen, bb.zlen, 1.0) * 4.0
    half = size / 2.0
    for side, keep_lo in ((x + half, True), (x - half, False)):
        box = (
            cq.Workplane("XY")
            .box(size, size, size, centered=(True, True, True))
            .translate((side, 0.0, 0.0))
        )
        try:
            out = solid.intersect(box.val())
        except Exception as exc:
            print("  %s: intersect failed %s" % (tag, exc))
            continue
        if out is None or out.isNull():
            print("  %s side %s: EMPTY" % (tag, "lo" if keep_lo else "hi"))
            continue
        vol = out.Volume()
        radii = []
        for f in out.Faces():
            for v in f.Vertices():
                radii.append(math.hypot(v.Y, v.Z))
        n_solids = len(out.Solids())
        print(
            "  %s side %s: vol %9.2f mm3  solids %d  radius %.3f..%.3f"
            % (
                tag,
                "lo" if keep_lo else "hi",
                vol,
                n_solids,
                min(radii) if radii else 0.0,
                max(radii) if radii else 0.0,
            )
        )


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
    arm2d = arm.arm2d
    n = lay.unit_count

    print("=== cable hole radius along the arm ===")
    total = arm2d.robot_length_mm
    r_tip = 0.50 * (arm2d.tip_size_mm / 2.0)
    r_root = 0.90 * (arm2d.base_size_mm / 2.0)
    print("  tip_size %.2f base_size %.2f  total %.2f" % (arm2d.tip_size_mm, arm2d.base_size_mm, total))
    print("  r_tip should be %.3f at x=0 ; r_root should be %.3f at x=%.1f" % (r_tip, r_root, total))
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        x = total * frac
        used = r_root + (r_tip - r_root) * frac
        print("    x=%7.1f (frac %.2f)  hole centre radius used = %6.2f" % (x, frac, used))

    print("\n=== per-unit radial profile (arm order, tip first) ===")
    for j in (0, 1, 2, 5, 10, 20, 30, 40, 42):
        u = arm2d.units[j]
        k = n - 1 - j
        xlo, xhi, rb = _barrel_of(lay.drum_profile[k])
        print(
            "  unit j=%2d (layout k=%2d)  x %8.2f..%8.2f  barrel r %7.3f  barrel x %8.2f..%8.2f  core r %.3f"
            % (j, k, u.x_start, u.x_end, rb, u.x_start + xlo, u.x_start + xhi, core_radii[k])
        )

    print("\n=== one unit's cross-sections (the ROOT unit, j=%42) ===")
    u = arm2d.units[n - 1]
    body = arm.unit_bodies[n - 1]
    for frac, nm in ((0.5, "mid"), (0.15, "near-tip-end"), (0.85, "near-root-end")):
        x = u.x_start + (u.x_end - u.x_start) * frac
        section_report(body, x, "root unit %s" % nm)

    print("\n=== one unit's cross-sections (a MID unit, j=21) ===")
    u = arm2d.units[21]
    body = arm.unit_bodies[21]
    for frac, nm in ((0.5, "mid"), (0.15, "near-tip-end"), (0.85, "near-root-end")):
        x = u.x_start + (u.x_end - u.x_start) * frac
        section_report(body, x, "mid unit %s" % nm)

    print("\n=== segment connectivity ===")
    for i, seg in enumerate(armb.segments):
        print(
            "  segment %d: %3d solids  vol %8.2f cm3  x %8.2f..%8.2f"
            % (
                i + 1,
                len(seg.Solids()),
                seg.Volume() / 1000.0,
                seg.BoundingBox().xmin,
                seg.BoundingBox().xmax,
            )
        )
    print("\n=== unit solidity (per unit, hollowed) ===")
    for j in (0, 1, 2, 21, 42):
        b = arm.unit_bodies[j]
        print(
            "  unit j=%2d: %2d solids  vol %8.3f cm3"
            % (j, len(b.Solids()), b.Volume() / 1000.0)
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
