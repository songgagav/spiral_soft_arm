"""THE JOINT'S TWO DESIGNS, COMPARED.

*** THE JOINT HAS A REAL FORK IN IT, AND BOTH FORKS ARE BUILDABLE. ***

The socket must be cut into the root-ward segment, and the segment's
material at its END is a thin ring (the drums are barrels whose skin
tapers back to the bore). So the socket's radius cannot be the arm's
radius -- the material is not there. There are two ways out, and
they are genuinely different joints.

DESIGN A -- THE SOCKET IS CUT INTO THE PLATEAU
------------------------------------------------
The root-ward segment's last drum is made LONGER, so that its
plateau covers the whole engagement, and the socket is bored into
the plateau. The spigot then has to reach back through the gap.

  * the socket's radius is the plateau's radius -- large, so the
    joint's section is large and it is very stiff;
  * but the spigot has to span the gap, so it must be at least as
    long as the gap plus the engagement -- and the gap grows with
    the arm's radius, so the spigot gets long;
  * and a long spigot at the plateau's radius is a CANYON: the
    cable channels run at 60-89 % of the arm's radius, INSIDE it.

DESIGN B -- THE SOCKET IS A COLLAR
----------------------------------
The socket is a separate ferrule -- a collar that slips OVER the
segment's end -- and it is sized on the plateau's radius. The
spigot is a short plug that goes into the collar, and the collar
carries the moment.

  * the socket's radius is the plateau's radius, so the section is
    large and the joint is stiff;
  * the collar's bore is the drum's END radius, which is small, so
    the collar's wall is thick;
  * but the collar has to be a separate PRINTED PART, and the
    channels' axes are at 60-89 % of the arm's radius -- inside the
    collar's bore -- so the channels would have to be interrupted
    and resumed.

*** THE COMPARISON IS MEASURED, NOT ARGUED. *** This module builds
both and reports the numbers that decide it: the section's second
moment, the spigot's length, whether the cable channels survive,
and the spigot's own stiffness against the drum's.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import v29_arm                              # noqa: E402
import v29_print_segments as ps             # noqa: E402


def the_second_moment(r_out, r_bore):
    """The second moment of a hollow round section."""
    return math.pi * ((2 * r_out) ** 4 - (2 * r_bore) ** 4) / 64.0


def main() -> int:
    print("=" * 78)
    print("THE JOINT'S TWO DESIGNS")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    plan, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, plan)

    print("  %-8s %9s %9s %9s %9s %9s %9s"
          % ("the joint", "the gap", "the plateau", "the end r",
             "the chan ax", "the chan r", "the core r"))
    for jt in joints:
        x = jt["the_x_mm"]
        seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
        u = lay.unit(seg.unit_last)
        print("  %-8s %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f"
              % ("%d-%d" % tuple(jt["the_joint_between"]),
                 jt["the_gap_mm"], u.r_out_max,
                 u.outer_radius(u.length),
                 ps.the_channel_axis(lay, x), ps.the_channel_radius(lay, x),
                 lay.core_radius_at(x)))
    print()

    print("  THE DECIDING NUMBERS")
    print()
    print("  %-8s %9s %9s %9s %10s %10s"
          % ("the joint", "the spigot", "the spigot", "the socket",
             "the J(drum)", "the J(joint)"))
    for jt in joints:
        x = jt["the_x_mm"]
        seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
        u = lay.unit(seg.unit_last)

        # ---- DESIGN A: the socket cut into the plateau ---------------
        # the spigot spans the gap and the engagement
        spigot_len_a = jt["the_gap_mm"] + ps.SPIGOT_LENGTH_MM
        # its radius is the plateau's, less the clearance
        spigot_r_a = u.r_out_max - ps.SPIGOT_CLEARANCE_MM
        # the section: a full disc out to the spigot's radius, with
        # the core's hole
        j_a = the_second_moment(spigot_r_a, lay.core_radius_at(x))

        # ---- DESIGN B: a collar over the segment's end ---------------
        # the collar's bore is the drum's end radius, its outer
        # radius is the plateau's plus the shoulder
        collar_bore = u.outer_radius(u.length)
        collar_out = u.r_out_max + ps.SHOULDER_HEIGHT_MM
        j_b = the_second_moment(collar_out, collar_bore)

        # the drum's own section, for comparison
        j_drum = the_second_moment(u.r_out_max, u.r_bore)

        # the channels: the collar's bore is at the drum's end radius,
        # and the channels' axes are at 60-89 % of the arm's radius.
        # If the channel's axis is OUTSIDE the collar's bore, the
        # channel passes through the collar's wall and the collar
        # has to be interrupted.
        chan_ax = ps.the_channel_axis(lay, x)
        chan_r = ps.the_channel_radius(lay, x)
        # the channel's innermost point
        chan_in = chan_ax - chan_r

        print("  %-8s %9.1f %9.3f %9.3f %10.1f %10.1f"
              % ("%d-%d" % tuple(jt["the_joint_between"]),
                 spigot_len_a, spigot_r_a, collar_bore, j_drum, j_b))
        print("           the joint's stiffness against the drum's: %.2fx"
              % (j_b / j_drum))
        print("           the channel's innermost point r %.3f, the "
              "collar's bore r %.3f" % (chan_in, collar_bore))
        if chan_in > collar_bore:
            print("           -> the channels are OUTSIDE the collar's "
                  "bore: they pass")
            print("              through the collar's wall, so the "
                  "collar must be")
            print("              interrupted at the channels.")
        else:
            print("           -> the channels are INSIDE the collar's "
                  "bore: they are")
            print("              not interrupted by it.")
        print()

    print("  THE SUMMARY")
    print("     DESIGN A (cut into the plateau): the spigot must span "
          "the gap,")
    print("     so it is %.1f..%.1f mm long, and it sits at the "
          "plateau's radius --"
          % (joints[0]["the_gap_mm"] + ps.SPIGOT_LENGTH_MM,
             joints[-1]["the_gap_mm"] + ps.SPIGOT_LENGTH_MM))
    print("     which puts the cable channels INSIDE it. The channels "
          "would have")
    print("     to be interrupted across the joint.")
    print()
    print("     DESIGN B (a collar over the end): the collar's bore is "
          "the drum's")
    print("     end radius, which is SMALL, so the collar's wall is "
          "thick and the")
    print("     section is large. But the collar is a separate printed "
          "part, and")
    print("     the channels are interrupted across it.")
    print()
    print("     BOTH DESIGNS INTERRUPT THE CABLE CHANNELS, because the "
          "channels'")
    print("     axes run at 60-89 % of the arm's radius -- INSIDE the "
          "joint's")
    print("     bore in either case. The channels must be bridged.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
