"""Isolated test: does the hexagonal flat cutter cut the right side?

Builds a plain hollow drum, cuts it with the current flat cutter, and
reports the resulting cross-section as (radius, azimuth). A correct
hexagonal flat must leave a HEXAGON: the radius must vary with
azimuth, smaller on the flats and larger at the corners.
"""
from __future__ import annotations

import math
import sys

import cadquery as cq

from v28_arm import build_local_hex_flat, _revolve_about_x
from v28_design import solve_for_target

FROZEN = dict(
    length_mm=1000.0,
    root_drum_radius_mm=60.0,
    tip_drum_radius_mm=2.5,
    dtheta_deg=30,
    p=0.5,
    elastic_percent=1.0,
)


def radius_vs_azimuth(solid, x, r_max, step_deg=6.0):
    """The solid's outer radius in each azimuth, at the station x."""
    probe = cq.Workplane("XY").sphere(0.05).val()
    out = []
    for az in range(0, 360, int(step_deg)):
        r = r_max
        found = 0.0
        while r > 0.05:
            s = probe.translate(
                (x, r * math.cos(math.radians(az)), r * math.sin(math.radians(az)))
            )
            try:
                if solid.intersect(s).Volume() > 1e-9:
                    found = r
                    break
            except Exception:
                pass
            r -= 0.25
        out.append((az, found))
    return out


def main():
    lay = solve_for_target(**FROZEN)
    n = lay.unit_count
    # take a mid unit's polygon
    arm2d_probe = None
    from v28_arm import build_arm_2d

    arm2d = build_arm_2d(
        a=lay.a,
        b=lay.b,
        dtheta_deg=lay.dtheta_deg,
        p=lay.p,
        elastic_percent=lay.elastic_percent,
        unit_count=lay.unit_count,
    )
    j = 30
    u = arm2d.units[j]
    poly = u.poly
    x = (u.x_start + u.x_end) / 2.0
    r_out = 60.0
    for p in poly:
        r_out = max(r_out, p[1])
    r_outer = max(p[1] for p in poly)
    print("unit j=%d  x %.3f..%.3f  station x=%.3f  max poly r %.3f"
          % (j, u.x_start, u.x_end, x, r_outer))

    drum = _revolve_about_x(poly)

    cos_step = math.cos(math.pi / 3)
    body_r = 24.199
    apothem = body_r * (1.0 - 0.7 * (1.0 - cos_step))
    print("apothem %.3f  -> corner radius %.3f" % (apothem, apothem / math.cos(math.radians(30))))

    print("\n--- BEFORE the flat cut ---")
    for az, r in radius_vs_azimuth(drum, x, r_outer):
        print("   az %3d  r %7.3f" % (az, r))

    cutter = build_local_hex_flat(
        x0=u.x_start,
        x1=u.x_end,
        r0=r_outer,
        r1=r_outer,
        apothem0=apothem,
        apothem1=apothem,
        n_sides=3,
        azimuth_deg=0.0,
    )
    print("\ncutter is None: %s" % (cutter is None))
    if cutter is not None:
        try:
            cut = drum.cut(cutter)
            print("cut ok, volume %.2f -> %.2f" % (drum.Volume(), cut.Volume()))
        except Exception as exc:
            print("cut FAILED: %s" % exc)
            return 1
        print("\n--- AFTER the flat cut ---")
        for az, r in radius_vs_azimuth(cut, x, r_outer):
            print("   az %3d  r %7.3f" % (az, r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
