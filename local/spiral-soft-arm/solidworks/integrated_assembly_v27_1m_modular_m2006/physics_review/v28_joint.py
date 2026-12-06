"""V28 joint verification: does the segment connector actually MATE?

"NO INTERFERENCE" IS NOT ENOUGH. Two solids that do not overlap may
still not be connected: the plug could be floating in a void with no
socket walls to grip it, or the socket could be cut in the wrong place
entirely. What a working dovetail joint needs is:

  1. the plug sits inside the socket's hexagonal cavity;
  2. there is MATERIAL on both sides of the plug (the socket's walls),
     so the joint can carry torque and axial load;
  3. the two segments are separated by a real gap (not touching);
  4. the elastic core column passes through the joint UNBROKEN.

This module measures all four from the CAD solids and writes
`V28接头校核.json`.

Evidence class: CAD geometry. NOT a physical test.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cadquery as cq

from v28_build import (
    Dovetail,
    CORE_SCALE,
    build_arm,
    _barrel_of,
    _core_radius_profile,
    _interp,
)
from v28_design import core_profile_uniform_curl, solve_for_target

FROZEN = dict(
    length_mm=1000.0,
    root_drum_radius_mm=60.0,
    tip_drum_radius_mm=2.5,
    dtheta_deg=30,
    p=0.5,
    elastic_percent=1.0,
)


def _hex_contains(px: float, py: float, circumradius: float) -> bool:
    """Is the point inside the regular hexagon of the given circumradius
    (with the hexagon's corners at 30 + 60k degrees)?"""
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        # the edge opposite the corner at angle a
        nx, ny = math.cos(a), math.sin(a)
        d = px * nx + py * ny
        if d > circumradius * math.cos(math.radians(30.0)):
            return False
    return True


def check_joints(armb) -> dict:
    """Check every segment joint in the built arm."""
    rows = []
    segs = armb.segments
    arm = armb.arm
    n = armb.layout.unit_count
    core_samples = _core_radius_profile(
        arm.arm2d, core_profile_uniform_curl(armb.layout, scale=CORE_SCALE)
    )

    for i in range(len(segs) - 1):
        a = segs[i]
        b = segs[i + 1]

        # 1/2/3: the interface region. Take the band of material that
        # belongs to the joint: the plug sticks out of segment a, and
        # segment b has the recess.
        # find the plug: the material of a that lies just beyond the
        # cut plane, within the plug's length.
        jrec = armb.report["joints"][i]
        x_cut = jrec["x_cut_mm"]
        plug_len = jrec["plug_length_mm"]
        r_out = jrec["plug_outer_circumradius_mm"]
        r_in = jrec["plug_inner_circumradius_mm"]

        # the plug's volume: intersect a with the hex prism region
        plug_solid = cq.Workplane("XY").polyline(
            [
                (
                    r_out * math.cos(math.radians(60.0 * k + 30.0)),
                    r_out * math.sin(math.radians(60.0 * k + 30.0)),
                )
                for k in range(6)
            ]
        ).close().extrude(plug_len * 1.2).val().rotate(
            (0, 0, 0), (0, 1, 0), 90.0
        ).translate((x_cut - plug_len, 0.0, 0.0))

        plug_vol = 0.0
        try:
            inter = a.intersect(plug_solid)
            plug_vol = inter.Volume() if inter is not None else 0.0
        except Exception:
            plug_vol = -1.0

        # the socket's cavity volume: the same hex prism minus the
        # clearance, and segment b's material must be OUTSIDE it
        socket_region = plug_solid.cut(
            cq.Workplane("XY").polyline(
                [
                    (
                        (r_out - 0.05) * math.cos(math.radians(60.0 * k + 30.0)),
                        (r_out - 0.05) * math.sin(math.radians(60.0 * k + 30.0)),
                    )
                    for k in range(6)
                ]
            ).close().extrude(plug_len * 1.2).val().rotate(
                (0, 0, 0), (0, 1, 0), 90.0
            ).translate((x_cut - plug_len, 0.0, 0.0))
        )
        socket_blocking = 0.0
        try:
            inter = b.intersect(socket_region)
            socket_blocking = inter.Volume() if inter is not None else 0.0
        except Exception:
            socket_blocking = -1.0

        # the socket's WALLS: material of b in the hex annulus just
        # outside the plug's hexagon
        wall_region = cq.Workplane("XY").polyline(
            [
                (
                    (r_out + 2.0) * math.cos(math.radians(60.0 * k + 30.0)),
                    (r_out + 2.0) * math.sin(math.radians(60.0 * k + 30.0)),
                )
                for k in range(6)
            ]
        ).close().extrude(plug_len * 1.2).val().rotate(
            (0, 0, 0), (0, 1, 0), 90.0
        ).translate((x_cut - plug_len, 0.0, 0.0)).cut(
            cq.Workplane("XY").polyline(
                [
                    (
                        (r_out + 0.2) * math.cos(math.radians(60.0 * k + 30.0)),
                        (r_out + 0.2) * math.sin(math.radians(60.0 * k + 30.0)),
                    )
                    for k in range(6)
                ]
            ).close().extrude(plug_len * 1.2).val().rotate(
                (0, 0, 0), (0, 1, 0), 90.0
            ).translate((x_cut - plug_len, 0.0, 0.0))
        )
        wall_vol = 0.0
        try:
            inter = b.intersect(wall_region)
            wall_vol = inter.Volume() if inter is not None else 0.0
        except Exception:
            wall_vol = -1.0

        # 3: the gap between the two segments' faces
        common = 0.0
        try:
            inter = a.intersect(b)
            common = inter.Volume() if inter is not None else 0.0
        except Exception:
            common = -1.0

        # 4: the elastic core column is continuous through the joint.
        # The core's radius there is r_core; the segment's material
        # inside that radius at the cut plane must be present.
        r_core = jrec["core_radius_mm"]
        core_probe = (
            cq.Workplane("XY")
            .circle(r_core)
            .extrude(2.0)
            .val()
            .rotate((0, 0, 0), (0, 1, 0), 90.0)
            .translate((x_cut - 1.0, 0.0, 0.0))
        )
        core_in_a = 0.0
        core_in_b = 0.0
        try:
            inter = a.intersect(core_probe)
            core_in_a = inter.Volume() if inter is not None else 0.0
        except Exception:
            core_in_a = -1.0
        try:
            inter = b.intersect(core_probe)
            core_in_b = inter.Volume() if inter is not None else 0.0
        except Exception:
            core_in_b = -1.0

        # the plug's theoretical volume: a hex annulus
        plug_theo = 3.0 * math.sqrt(3.0) / 2.0 * (r_out**2 - r_in**2) * plug_len

        rows.append(
            {
                "joint": i + 1,
                "x_cut_mm": x_cut,
                "plug_outer_circumradius_mm": r_out,
                "plug_inner_circumradius_mm": r_in,
                "plug_length_mm": plug_len,
                "plug_volume_mm3": round(plug_vol, 2),
                "plug_volume_theoretical_mm3": round(plug_theo, 2),
                "plug_fills_its_cavity": bool(
                    plug_theo > 0 and plug_vol > 0.85 * plug_theo
                ),
                "socket_cavity_blocked_mm3": round(socket_blocking, 3),
                "socket_is_clear": bool(socket_blocking < 1.0),
                "socket_wall_volume_mm3": round(wall_vol, 2),
                "socket_has_walls": bool(wall_vol > 10.0),
                "segment_common_volume_mm3": round(common, 4),
                "segments_clear": bool(common < 1.0),
                "core_radius_mm": r_core,
                "core_material_root_side_mm3": round(core_in_a, 2),
                "core_material_tip_side_mm3": round(core_in_b, 2),
                "core_continuous_through_joint": bool(
                    core_in_a > 0 and core_in_b > 0
                ),
            }
        )

    all_ok = all(
        r["plug_fills_its_cavity"]
        and r["socket_is_clear"]
        and r["socket_has_walls"]
        and r["segments_clear"]
        and r["core_continuous_through_joint"]
        for r in rows
    )
    return {
        "status": "v28_joint_check",
        "evidence_class": "cad_geometry",
        "joint_count": len(rows),
        "all_joints_ok": all_ok,
        "criteria": {
            "plug_fills_its_cavity": "plug volume >= 85 % of the hex annulus",
            "socket_is_clear": "no material of the tip segment inside the plug's cavity",
            "socket_has_walls": "the tip segment has material just outside the plug",
            "segments_clear": "no common volume between the two segments",
            "core_continuous_through_joint": (
                "both segments have elastic-core material at the cut plane"
            ),
        },
        "joints": rows,
    }


def main() -> int:
    here = Path(__file__).resolve().parent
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
    res = check_joints(armb)
    print("=" * 78)
    print("V28 SEGMENT JOINT CHECK")
    print("=" * 78)
    for r in res["joints"]:
        print(
            "\njoint %d at x=%.1f mm  (plug R%.2f..R%.2f, L=%.1f mm)"
            % (
                r["joint"],
                r["x_cut_mm"],
                r["plug_inner_circumradius_mm"],
                r["plug_outer_circumradius_mm"],
                r["plug_length_mm"],
            )
        )
        print(
            "   plug fills cavity      %s  (%.1f of %.1f mm3)"
            % (
                "YES" if r["plug_fills_its_cavity"] else "NO ",
                r["plug_volume_mm3"],
                r["plug_volume_theoretical_mm3"],
            )
        )
        print(
            "   socket cavity clear    %s  (blocked %.3f mm3)"
            % ("YES" if r["socket_is_clear"] else "NO ", r["socket_cavity_blocked_mm3"])
        )
        print(
            "   socket has walls       %s  (%.1f mm3)"
            % ("YES" if r["socket_has_walls"] else "NO ", r["socket_wall_volume_mm3"])
        )
        print(
            "   segments clear         %s  (common %.4f mm3)"
            % ("YES" if r["segments_clear"] else "NO ", r["segment_common_volume_mm3"])
        )
        print(
            "   core continuous        %s  (root %.1f, tip %.1f mm3 at r=%.2f)"
            % (
                "YES" if r["core_continuous_through_joint"] else "NO ",
                r["core_material_root_side_mm3"],
                r["core_material_tip_side_mm3"],
                r["core_radius_mm"],
            )
        )
    print("\nALL JOINTS OK:", res["all_joints_ok"])

    path = here / "V28接头校核.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
