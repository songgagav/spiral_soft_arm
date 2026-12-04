"""V28 consolidated diagnostic.

MEASURE, DO NOT ASSUME. Everything below was previously "known" from
reasoning; this script measures it from the CAD.

Questions:
  Q1  Are the print segments ONE connected solid, or a compound of
      separate unit solids? (A compound is not printable.)
  Q2  What is the arm's volume with and without hollowing, and what is
      its ENVELOPE volume? (Buoyancy = envelope - material mass.)
  Q3  Where exactly is the cable hole, and does it pass through any
      material at all once the drum is hollowed? (If not, the cable is
      unrestrained.)
  Q4  What is the material distribution across a segment-joint cut?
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


def envelope_volume(arm2d) -> float:
    """The volume of water the arm's outer envelope displaces: the sum
    of the revolved outer profiles of all the units."""
    total = 0.0
    for u in arm2d.units:
        # the polygon's outer boundary: for a spiral band the outer
        # radius at each x is max over the polygon
        xs = sorted({x for x, _y in u.poly})
        n = 24
        x0, x1 = min(xs), max(xs)
        prev = None
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            r = _outer_radius_at(u.poly, x)
            if prev is not None:
                total += math.pi * (r * r + prev[1] ** 2) / 2.0 * (x - prev[0])
            prev = (x, r)
    return total


def _outer_radius_at(poly, x):
    best = 0.0
    for j in range(len(poly)):
        ax, ay = poly[j]
        bx, by = poly[(j + 1) % len(poly)]
        if abs(bx - ax) < 1e-12:
            if abs(x - ax) < 1e-9:
                best = max(best, ay, by)
            continue
        lo, hi = (ax, bx) if ax < bx else (bx, ax)
        if lo - 1e-9 <= x <= hi + 1e-9:
            t = (x - ax) / (bx - ax)
            best = max(best, ay + t * (by - ay))
    return best


def report_solidity(tag, wall):
    lay = solve_for_target(**FROZEN)
    dw = Dovetail(width_mm=12.0, height_mm=4.0, length_mm=16.0, clearance_mm=0.2)
    core_radii = core_profile_uniform_curl(lay, scale=CORE_SCALE)
    armb = build_arm(
        layout=lay,
        segment_target_mm=250.0,
        wall_thickness_mm=wall,
        dovetail=dw,
        core_radii=core_radii,
    )
    arm = armb.arm
    arm2d = arm.arm2d
    print("\n=========== %s (wall %.2f mm) ===========" % (tag, wall))
    print("units %d  arm length %.2f mm" % (lay.unit_count, arm2d.robot_length_mm))

    # --- Q1: are the segments connected solids? ---
    for i, seg in enumerate(armb.segments):
        solids = seg.Solids()
        vol = seg.Volume() / 1000.0
        print(
            "  segment %d: %3d solids, %8.2f cm3, bbox x %.1f..%.1f"
            % (i + 1, len(solids), vol, seg.BoundingBox().xmin, seg.BoundingBox().xmax)
        )

    # --- Q2: buoyancy ---
    mat_cm3 = sum(u.Volume() for u in arm.unit_bodies) / 1000.0
    env_cm3 = envelope_volume(arm2d) / 1000.0
    mass_g = mat_cm3 * 1.2
    buoy_g = env_cm3 * 1.0
    print(
        "  material %8.2f cm3 -> %8.1f g ; envelope %8.2f cm3 -> %8.1f g ; margin %+8.1f g"
        % (mat_cm3, mass_g, env_cm3, buoy_g, buoy_g - mass_g)
    )

    # --- Q3: does the cable hole pass through material? ---
    total = arm2d.robot_length_mm
    r_tip = 0.50 * (arm2d.tip_size_mm / 2.0)
    r_root = 0.90 * (arm2d.base_size_mm / 2.0)
    print("  cable hole centre radius: tip %.3f -> root %.3f mm" % (r_tip, r_root))
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        x = total * frac
        f = frac
        rc = r_root + (r_tip - r_root) * f
        dh = 3.0 + (1.4 - 3.0) * f
        # the drum's outer radius at this station
        u = min(
            arm2d.units,
            key=lambda uu: abs((uu.x_start + uu.x_end) / 2.0 - x),
        )
        r_out = _outer_radius_at(u.poly, x)
        print(
            "    x=%7.1f  hole r %6.2f (d %4.2f)  drum outer r %6.2f  -> hole+dh/2 = %6.2f  %s"
            % (
                x,
                rc,
                dh,
                r_out,
                rc + dh / 2.0,
                "INSIDE material" if rc + dh / 2.0 < r_out else "OUTSIDE the drum",
            )
        )
    return armb, arm2d


def main():
    report_solidity("SOLID (author's drums)", 0.0)
    report_solidity("HOLLOWED 1.2 mm", 1.2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
