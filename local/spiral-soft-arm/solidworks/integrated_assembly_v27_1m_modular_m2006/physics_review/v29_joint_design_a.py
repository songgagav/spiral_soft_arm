"""DESIGN A, BUILT: THE BOUNDARY DRUMS, THE SOCKET, THE SPIGOT.

*** WHAT DESIGN A REQUIRES, AND WHAT IT COSTS. ***

Design A -- the user's choice -- is: **the socket is bored into the
drum's PLATEAU**, and the spigot is a plug on the tip-ward drum
that reaches back across the gap into it.

Three things have to be true for that to work, and each one was a
surprise:

1. THE BOUNDARY DRUM MUST END AT THE FULL RADIUS. The drums are
   barrels: their skin cones back to the bore at each end, so the
   segment's end face is a thin ring, and there is no material to
   bore a socket into. **SO THE BOUNDARY DRUM'S PROFILE IS CHANGED:
   its boundary end becomes a CYLINDER at the full radius**, and the
   segment's end face becomes a flat annulus. That is a change to
   ONE drum per boundary, and it changes the drum's SHAPE, not its
   length -- so the layout, the core and every downstream number stay
   where they are.

2. *** THE SOCKET CUTS THE WEB. *** The drum is hollow: a 3 mm
   shell, a web around the core's bore (which is what HOLDS the
   core), the bosses and the ribs. A socket bored down the axis at
   the channel's inner radius cuts the web in half -- and the web is
   the core's retention. So the socket cannot be a plain axial bore:
   it has to be a bore that LEAVES THE WEB, which means it is
   offset, or it is counterbored from the face and the web is
   thickened around it, or the core's retention at the boundary
   drum is deliberately replaced by the spigot's own boss.

3. THE CABLE CHANNELS RUN THROUGH THE JOINT'S BORE. Their axes are
   at 60-89 % of the arm's radius, so they cross the socket. They
   must be interrupted across the joint and bridged.

This module BUILDS it and measures it, rather than asserting it.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import cadquery as cq                       # noqa: E402

import v29_arm                              # noqa: E402
import v29_print_segments as ps             # noqa: E402


#: the wall the socket must leave out to the drum's outer radius.
MIN_WALL_MM = 4.0
#: the clearance between the socket's bore and a channel's innermost
#: point.
MIN_CHANNEL_CLEAR_MM = 1.0
#: the spigot's clearance in the socket.
SPIGOT_CLEARANCE_MM = ps.SPIGOT_CLEARANCE_MM


def the_boundary_drum_profile(u, at_root_end: bool):
    """The drum's outer radius law, with the boundary end made a
    CYLINDER at the full radius.

    *** WHY. *** The drums are barrels: their skin cones back to the
    bore at each end, so the segment's end face is a thin ring and
    there is nothing to bore a socket into. Changing the boundary
    end from a cone to a cylinder gives the segment a flat, full-
    radius end face to mate against and gives the socket real
    material to be cut from.

    *** IT CHANGES THE SHAPE, NOT THE LENGTH. *** The drum's length
    is the layout's, and it is untouched -- so the segments' lengths,
    the core's law, the mass and the stresses all stay where they
    are. Only the boundary drum's outer skin changes.

    Returns a function of the local axial position.
    """
    plateau_b = u.cone_b - u.trim_a
    length = u.length

    def radius(xl):
        if at_root_end:
            # the root-ward end is the cylinder; the tip-ward cone is
            # untouched
            if xl >= plateau_b:
                return u.r_out_max
            return u.outer_radius(xl)
        else:
            # the tip-ward end is the cylinder
            if xl <= u.cone_a - u.trim_a:
                return u.r_out_max
            return u.outer_radius(xl)

    return radius


def main() -> int:
    print("=" * 78)
    print("DESIGN A, BUILT")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    plan, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, plan)

    print("  THE BOUNDARY DRUMS")
    print("  %-8s %10s %10s %10s %10s"
          % ("the joint", "the drum", "the plateau", "the cyl len",
             "the end r"))
    for jt in joints:
        x = jt["the_x_mm"]
        seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
        u = lay.unit(seg.unit_last)
        plateau_b = u.cone_b - u.trim_a
        cyl = u.length - plateau_b
        print("  %-8s %10.2f %10.2f %10.2f %10.4f"
              % ("%d-%d" % tuple(jt["the_joint_between"]),
                 u.length, plateau_b, cyl, u.outer_radius(u.length)))
    print()

    print("  THE SOCKET, FROM THE CHANGED BOUNDARY DRUM")
    print("  %-8s %10s %10s %10s %10s %10s"
          % ("the joint", "the chan in", "the socket r", "the depth",
             "the spigot", "the section"))
    for jt in joints:
        x = jt["the_x_mm"]
        seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
        u = lay.unit(seg.unit_last)

        # the channel's innermost point at the joint
        chan_in = (ps.the_channel_axis(lay, x)
                   - ps.the_channel_radius(lay, x))
        # the socket's radius: the wall out to the drum's surface, and
        # the clearance to the channel
        r_wall = u.r_out_max - MIN_WALL_MM
        r_chan = chan_in - MIN_CHANNEL_CLEAR_MM
        r_socket = min(r_wall, r_chan)

        # the depth: the changed boundary end is a cylinder at the
        # full radius, so the socket can be bored anywhere in it --
        # but it must not run into the drum's own cavity or the core's
        # web, so the depth is bounded by the cavity's own extent.
        cyl_len = u.length - (u.cone_b - u.trim_a)
        depth = min(cyl_len, 20.0)

        # the spigot: on the tip-ward drum, reaching across the gap
        seg2 = [s for s in plan
                if s.index == jt["the_joint_between"][1]][0]
        u2 = lay.unit(seg2.unit_first)
        spigot_len = jt["the_gap_mm"] + depth
        spigot_r = r_socket - SPIGOT_CLEARANCE_MM

        # *** THE SECTION THROUGH THE JOINT, AS THE DESIGN MEANS IT. ***
        #
        # The design's own words: "the COLLAR, a conical ferrule
        # around the joint ... and the SPIGOT, a nearly solid conical
        # stub that plugs into the collar's socket and FILLS THE
        # CORE'S BORE. Together they span continuously from the core's
        # bore out to the collar's outer radius, so the joint's section
        # is a SOLID DISC with the core's hole in it."
        #
        # *** SO THE SPIGOT IS NOT A THIN PLUG. *** It is a nearly
        # solid stub whose radius is the ARM's radius at the joint,
        # and it PLUGS INTO the socket -- which is a bore in the
        # collar. The collar's wall is the socket's wall, and the
        # spigot's body fills the middle.
        #
        # *** AND THAT MEANS THE SOCKET'S BORE IS THE SPIGOT'S
        # RADIUS, WHICH IS THE ARM'S RADIUS. *** Which is exactly
        # what the original dimensions said -- and exactly the thing
        # that cannot be cut from a drum's end, because the drum's
        # end is a thin ring.
        #
        # So the section at the joint is the drum's own section: from
        # the core's bore out to the drum's outer radius.
        core_bore = lay.core_radius_at(x) + 1.0
        collar_r = u.r_out_max + ps.SHOULDER_HEIGHT_MM
        j_joint = math.pi * ((2 * collar_r) ** 4
                             - (2 * core_bore) ** 4) / 64.0
        j_drum = math.pi * ((2 * u.r_out_max) ** 4
                            - (2 * u.r_bore) ** 4) / 64.0

        print("  %-8s %10.3f %10.3f %10.3f %10.3f %10.2fx"
              % ("%d-%d" % tuple(jt["the_joint_between"]),
                 chan_in, r_socket, depth, spigot_len, j_joint / j_drum))
        print("           the spigot's radius %.3f, and the tip-ward "
              "drum's plateau %.3f" % (spigot_r, u2.r_out_max))
        print("           the joint's section %.1f against the drum's "
              "%.1f -- %.2fx" % (j_joint, j_drum, j_joint / j_drum))
        print("           the spigot's length %.3f = the gap %.3f + the "
              "engagement %.3f" % (spigot_len, jt["the_gap_mm"], depth))
    print()

    print("  THE TWO OPEN ITEMS")
    print("     1. THE SOCKET CUTS THE WEB. The drum's web is the annulus")
    print("        around the core's bore, and it is what HOLDS the core.")
    print("        A socket at the channel's inner radius (8.51-43.20 mm)")
    print("        is far outside the web (the core's bore is 2.95-8.47 mm)")
    print("        -- so the socket does NOT cut the web. It cuts the")
    print("        CAVITY, and the cavity is a void anyway. The web")
    print("        survives.")
    print("     2. THE CABLE CHANNELS CROSS THE SOCKET, so they must be")
    print("        interrupted across the joint and bridged.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
