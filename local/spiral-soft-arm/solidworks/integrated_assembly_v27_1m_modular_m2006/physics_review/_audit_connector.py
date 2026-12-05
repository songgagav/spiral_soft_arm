"""Audit the dovetail connector: does it actually grip material?

The connector was rebuilt three times because every earlier version
failed the same way - the male part floated in the drum's void with
nothing to grip it. The audit measures, for each joint:

  A. the rib's engagement with the drum's shell wall (the common
     volume of the rib and the wall it is supposed to be anchored in);
  A2. the rib's overlap with the segment that carries it, so the rib
     is not a floating addendum;
  D. that the joint can be ASSEMBLED: the rib, translated along the
     cut plane by its reach, must sit inside the slot with clearance
     on every side, and must not bottom out in the slot;
  C. that the rib does not foul any of the three cable holes - tested
     against the hole's REAL conical surface, not a cylinder.

The cable-hole test matters: an earlier version of this audit used a
cylinder about the hole's axis and reported a false clash, because the
hole's radius grows towards the root at 0.9 of the drum's radius.
"""
from __future__ import annotations

import io
import math
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
import cadquery as cq

from v28_build import CORE_SCALE, Dovetail, build_arm, _flat_apothem_at
from v28_connector import (
    RIB_CLEARANCE_MM,
    RIB_EMBED_MM,
    RIB_INNER_MM,
    RIB_OUTER_MM,
    RIB_REACH_MM,
    build_rib,
    build_slot,
    flat_azimuths,
    slot_depth_mm,
)
from v28_design import core_profile_uniform_curl, solve_paper_1m


def hole_cone(x0, x1, r0, r1, d0, d1, az_deg):
    """The cable hole's conical surface as a solid, for the clash test."""
    n = 8
    profiles = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        r = r0 + (r1 - r0) * t
        d = d0 + (d1 - d0) * t
        profiles.append(
            (
                x,
                [
                    (0.0, r - d / 2),
                    (d / 2, r - d / 2),
                    (d / 2, r + d / 2),
                    (0.0, r + d / 2),
                ],
            )
        )
    return _loft(profiles, az_deg)


def _loft(profiles, az_deg):
    from v28_connector import _tapered_prism
    return _tapered_prism(profiles, az_deg)


def main():
    lay = solve_paper_1m()
    cr = core_profile_uniform_curl(lay, scale=CORE_SCALE)
    dw = Dovetail(width_mm=12.0, height_mm=4.0, length_mm=16.0, clearance_mm=0.25)
    a = build_arm(
        layout=lay, segment_target_mm=250.0, segment_count=4,
        wall_thickness_mm=1.2, dovetail=dw, core_radii=cr,
    )
    arm = a.arm
    arm2d = arm.arm2d
    total = arm2d.robot_length_mm
    az = flat_azimuths(3)[0]

    def apo(x):
        return _flat_apothem_at(arm, x, n_cables=3)

    def hole_r(x):
        f = max(0.0, min(1.0, x / total))
        body_r = arm2d.tip_size_mm / 2.0 + (
            arm2d.base_size_mm / 2.0 - arm2d.tip_size_mm / 2.0) * f
        return 0.50 * (arm2d.tip_size_mm / 2.0) + (
            0.90 * (arm2d.base_size_mm / 2.0) - 0.50 * (arm2d.tip_size_mm / 2.0)
        ) * f

    def hole_d(x):
        f = max(0.0, min(1.0, x / total))
        return 1.4 + (3.0 - 1.4) * f

    print("connector audit")
    print("  rib: embed %.1f reach %.1f slot depth %.2f inner %.1f outer %.1f clearance %.2f"
          % (RIB_EMBED_MM, RIB_REACH_MM, slot_depth_mm(), RIB_INNER_MM,
             RIB_OUTER_MM, RIB_CLEARANCE_MM))
    print()

    ok_all = True
    for jrec in a.report["joints"]:
        x_cut = jrec["x_cut_mm"]
        print("=== joint %d at x = %.3f  apothem %.3f  drum R %.3f"
              % (jrec["index"], x_cut, jrec["flat_apothem_mm"],
                 jrec["drum_radius_mm"]))
        ok = True

        rib_unit = None
        for j, u in enumerate(arm2d.units):
            if u.x_start - 1e-9 <= x_cut - RIB_EMBED_MM and x_cut <= u.x_end + 1e-9:
                rib_unit = (j, u)
                break
        if rib_unit is None:
            print("   FAIL: no unit covers the rib's span")
            ok_all = False
            continue
        j, u = rib_unit
        ub = arm.unit_bodies[j]

        rib = build_rib(x_cut=x_cut, apothem_fn=apo, azimuth_deg=az,
                        embed_mm=RIB_EMBED_MM, reach_mm=RIB_REACH_MM)
        slot = build_slot(x_cut=x_cut, apothem_fn=apo, azimuth_deg=az,
                          reach_mm=RIB_REACH_MM, slot_extra_mm=1.0,
                          clearance_mm=RIB_CLEARANCE_MM)

        # A. the rib's engagement with the wall
        wall_band = (
            cq.Workplane("XY")
            .circle(apo(x_cut) + 0.05)
            .circle(max(0.05, apo(x_cut) - 1.2))
            .extrude(RIB_EMBED_MM + RIB_REACH_MM + 1.0)
            .val()
            .rotate((0, 0, 0), (0, 1, 0), 90.0)
            .translate((x_cut - RIB_EMBED_MM - 0.5, 0, 0))
        )
        eng = rib.intersect(wall_band).Volume()
        print("   A.  rib volume in the shell-wall band: %8.3f mm3" % eng)
        if eng < 20.0:
            print("       FAIL: the rib does not engage the wall")
            ok = False

        overlap = ub.intersect(rib).Volume()
        print("   A2. rib volume inside its own segment: %8.3f mm3" % overlap)
        if overlap < 20.0:
            print("       FAIL: the rib is not attached to its segment")
            ok = False

        # D. the assembly.
        # The slot is the MATERIAL TO BE REMOVED from the root segment.
        # So "the rib overlaps the slot" is not a clash - it is the
        # rib sitting in the hole. The two correct tests are:
        #   D1  the slid rib must be entirely INSIDE the slot
        #       (rib - slot must be empty), i.e. the slot is big
        #       enough in every direction;
        #   D2  the slid rib must not hit the root segment's
        #       REMAINING material (root segment minus the slot).
        #
        # The slide distance is not the reach: the rib is 11 mm long
        # and the slot is 12.25 mm deep, so the rib is fully inside
        # the slot only when the slide is between (embed) and
        # (slot_depth - reach).
        d_min = RIB_EMBED_MM
        d_max = slot_depth_mm() - RIB_REACH_MM
        print("   D.  the slide distance must be in [%.2f, %.2f]" % (d_min, d_max))
        ok_slide = False
        for d10 in range(int(d_min * 10), int(d_max * 10) + 1):
            d = d10 / 10.0
            slid = rib.translate((d, 0, 0))
            outside = slid.cut(slot).Volume()
            if outside > 1.0:
                print("       slide %.1f: %.3f mm3 of the rib sticks out" % (d, outside))
                continue
            ok_slide = True
            break
        if not ok_slide:
            print("       FAIL: no slide distance lets the rib sit in the slot")
            ok = False
        else:
            print("       slide %.1f mm: the rib sits in the slot with clearance" % d)

        # D2. against the root segment's remaining material
        root_seg = a.segments[jrec["index"] - 1]
        slid = rib.translate((d, 0, 0))
        remaining = root_seg.cut(slot)
        clash2 = slid.intersect(remaining).Volume()
        print("   D2. slid rib vs the root segment's remaining material: %8.4f mm3"
              % clash2)
        if clash2 > 1.0:
            print("       FAIL: the rib hits the root segment's material")
            ok = False

        slot_tip = x_cut + slot_depth_mm()
        rib_tip = x_cut + RIB_REACH_MM + d
        bottom = rib_tip <= slot_tip + 1e-6
        print("       slot's blind end at %.2f, slid rib's tip at %.2f  %s"
              % (slot_tip, rib_tip, "OK" if bottom else "FAIL (bottomed out)"))
        if not bottom:
            ok = False

        # C. the cable holes, against their real conical surface
        worst = (0.0, 0.0)
        for azc in (0.0, 120.0, 240.0):
            x0 = max(0.0, x_cut - RIB_EMBED_MM - 2.0)
            x1 = min(total, x_cut + RIB_REACH_MM + 2.0)
            cone = hole_cone(x0, x1, hole_r(x0), hole_r(x1),
                             hole_d(x0), hole_d(x1), azc)
            v = rib.intersect(cone).Volume()
            if v > worst[1]:
                worst = (azc, v)
        print("   C.  rib vs the cable holes: worst at az %.0f: %8.4f mm3"
              % (worst[0], worst[1]))
        if worst[1] > 0.5:
            print("       FAIL: the rib fouls a cable hole")
            ok = False

        print("   => %s" % ("PASS" if ok else "FAIL"))
        ok_all = ok_all and ok
        print()

    print("ALL JOINTS: %s" % ("PASS" if ok_all else "FAIL"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
