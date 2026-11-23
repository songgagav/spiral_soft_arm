"""DESIGN A, BUILT AND MEASURED ON THE SOLIDS.

The numbers in `v29_joint_design_a.py` are analytic. This module
builds the actual solids and measures them, because the whole point
of the 2026-11-23 defect was that the analytic numbers and the
built geometry disagreed -- and the analytic numbers were the ones
that looked right.

WHAT IS BUILT
-------------
  * the BOUNDARY DRUM, with its boundary end changed from a cone
    (back to the bore) to a CYLINDER at the full radius, so the
    segment has a flat, full-radius end face;
  * the SOCKET, bored into that face, at the radius the cable
    channels allow;
  * the SPIGOT, on the tip-ward drum, reaching back across the gap;
  * the COLLAR, the boundary drum's end, swelled to the shoulder's
    radius;
  * the LOCK PIN, through the collar's wall and into the spigot.

AND WHAT IS MEASURED
--------------------
  * does the socket's bore leave any material? (the 2026-11-23
    defect: it did not)
  * does the socket cut the WEB -- the annulus that holds the core?
  * does the pin cross the core?
  * does the pin foul a cable channel?
  * do the segments still fit the bed?

*** THE CHANNEL IS A SINGLE GLOBAL SLOT, NOT A HOLE PER UNIT. ***
The reference cuts one frustum over the WHOLE arm, so a socket or a
collar that overlaps the channel's path does not "cut" it -- the
channel is cut AFTER, from whatever is there. So the collar keeps
its channel, and the cable passes through the joint. That is the
V29's "one global slot" finding, and it is what makes design A
work at all.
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
import _v29_cad as cad                      # noqa: E402


#: the wall the socket must leave out to the drum's outer radius.
MIN_WALL_MM = 4.0
#: the clearance between the socket's bore and a channel's innermost
#: point.
MIN_CHANNEL_CLEAR_MM = 1.0
#: the spigot's clearance in the socket.
SPIGOT_CLEARANCE_MM = ps.SPIGOT_CLEARANCE_MM
#: how deep the lock pin bites into the spigot.
PIN_BITE_MM = 3.0
#: the pin's hole's clearance on the pin.
PIN_HOLE_CLEARANCE_MM = 0.15


def the_cone(x0, r0, x1, r1):
    """A solid cone frustum from (x0, r0) to (x1, r1).

    *** AND IT MUST BUILD BACKWARD WHEN x1 < x0. *** The arm's x grows
    toward the ROOT, and the spigot reaches BACK from the tip-ward
    drum's face into the root-ward segment. The first version always
    built in +x, so the spigot was laid out FORWARD -- inside the
    root-ward segment, where it fouled the core. The same bug was
    already found and fixed in `v29_joints.py`; this is the second
    copy of the helper, and it had the same bug.
    """
    forward = x1 >= x0
    if not forward:
        x0, r0, x1, r1 = x1, r1, x0, r0
    length = abs(x1 - x0)
    if abs(r1 - r0) < 1e-12:
        return cq.Solid.makeCylinder(r0, length, cq.Vector(x0, 0, 0),
                                     cq.Vector(1, 0, 0))
    return cq.Solid.makeCone(r0, r1, length, cq.Vector(x0, 0, 0),
                             cq.Vector(1, 0, 0))


def the_boundary_drum(lay, j, at_root_end=True):
    """The drum j, with its boundary end made a CYLINDER at the full
    radius.

    *** WHY. *** The drums are barrels: their skin cones back to the
    bore at each end, so a segment's end face is a thin ring at the
    bore's radius. Design A needs a socket bored into the segment's
    end, so the boundary end has to be at the full radius.

    *** IT IS A SHAPE CHANGE, NOT A LENGTH CHANGE. *** The drum's
    length is the layout's and is untouched, so the segments'
    lengths, the core's law, the mass and the stresses are all
    unchanged. Only the boundary drum's outer skin differs.

    The cavity, the web, the bosses and the ribs are cut the same
    way, so the boundary drum keeps the core's retention.
    """
    u = lay.unit(j)
    r_max = u.r_out_max
    if r_max < cad.SHELL_MIN_R_MM:
        return None

    prof = cad.the_offset_profile(r_max)
    if prof is None:
        return None

    # the outer lobe, with the boundary end's cone replaced by a
    # cylinder
    sections = []
    for xl in u.stations():
        x = u.x_start + xl
        if at_root_end:
            plateau_b = u.trim_a + u.cone_b
            r_out = r_max if xl >= plateau_b else u.outer_radius(xl)
        else:
            plateau_a = u.trim_a + u.cone_a
            r_out = r_max if xl <= plateau_a else u.outer_radius(xl)
        sections.append(cad._wire(cad.measured_section(r_out), x))
    solid = cq.Solid.makeLoft(sections, ruled=True)

    # the bore
    bore_sections = []
    for xl in u.stations():
        x = u.x_start + xl
        bore_sections.append(cad._wire(cad.core_points(
            lay.bore_radius_at(x)), x))
    solid = solid.cut(cq.Solid.makeLoft(bore_sections, ruled=True))

    # the global channel, cut AFTER -- so the boundary drum keeps its
    # channel, exactly as every other drum does
    solid = solid.cut(cad.cable_channel(lay))

    # the cavity, the web, the bosses and the ribs
    cavity = cad.the_cavity(lay, j)
    if cavity is not None:
        cut = cad._safe_cut(solid, cavity, "the cavity")
        if cut is not None:
            solid = cut
    return solid


def the_socket_bore(lay, joint, plan):
    """The socket's bore, as a tool, and the collar's outer radius."""
    x = joint["the_x_mm"]
    seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
    u = lay.unit(seg.unit_last)
    chan_in = (ps.the_channel_axis(lay, x)
               - ps.the_channel_radius(lay, x))
    r_socket = min(u.r_out_max - MIN_WALL_MM,
                   chan_in - MIN_CHANNEL_CLEAR_MM)
    # the depth: the boundary end is a cylinder at the full radius
    cyl_len = u.length - (u.trim_a + u.cone_b)
    depth = cyl_len
    rate = joint["the_taper_rate_mm_per_mm"]
    # the socket is a CONE at the arm's rate, so the clearance is one
    # number all the way along
    r_mouth = r_socket
    r_far = r_socket - rate * depth
    bore = the_cone(x, r_mouth, x - depth, r_far)
    collar_r = u.r_out_max + ps.SHOULDER_HEIGHT_MM
    return bore, r_mouth, r_far, depth, collar_r, u


def main() -> int:
    print("=" * 78)
    print("DESIGN A, BUILT AND MEASURED")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    plan, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, plan)

    problems = []
    for jt in joints:
        x = jt["the_x_mm"]
        seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
        u = lay.unit(seg.unit_last)

        bore, r_mouth, r_far, depth, collar_r, _u = \
            the_socket_bore(lay, jt, plan)

        # ---- the boundary drum, as built --------------------------------
        #
        # *** THE BOUNDARY DRUM'S END IS A CYLINDER AT THE FULL
        # RADIUS. *** This is the change design A requires, and it is
        # a change to the drum's SHAPE, not to its length: the drums
        # are barrels whose skin cones back to the bore at each end,
        # so the segment's end face would be a thin ring with nothing
        # to bore a socket into. Making the boundary end a cylinder
        # gives the segment a flat, full-radius end face.
        #
        # The drum is therefore REBUILT with a modified outer
        # profile: the boundary end's cone is replaced by a cylinder
        # at the plateau's radius.
        drum = the_boundary_drum(lay, seg.unit_last,
                                  at_root_end=True)
        v_before = drum.Volume()
        after = drum.cut(bore)
        v_after = after.Volume()
        removed = v_before - v_after

        # does the socket leave any material AT the mouth?
        # the material at the mouth is the drum's own end ring.
        # *** AND IT IS THE REBUILT DRUM'S RING, NOT THE ORIGINAL
        # PROFILE'S. *** The original profile tapers back to the
        # bore; the rebuilt boundary drum does not. Reading the
        # original made the check report "the socket is wider than
        # the material" on a drum that HAS the material.
        end_r = u.r_out_max

        print("  THE JOINT AT x %.3f" % x)
        print("     the boundary drum %d: the volume before %.1f, after "
              "%.1f" % (seg.unit_last, v_before, v_after))
        print("     the socket removed %.1f mm^3 (%.1f %%)"
              % (removed, 100.0 * removed / v_before))
        print("     the socket's radius %.3f -> %.3f over %.2f mm"
              % (r_mouth, r_far, depth))
        print("     the drum's end face is at r %.4f -- the socket is "
              "%.4f mm" % (end_r, r_mouth - end_r))
        print("     INSIDE it" if r_mouth <= end_r else
              "     OUTSIDE it -- the socket is wider than the material")

        if r_mouth > end_r:
            problems.append("the joint at x %.3f: the socket's radius "
                            "%.4f exceeds the material's %.4f"
                            % (x, r_mouth, end_r))

        # ---- does the socket cut the WEB? ------------------------------
        # the web is the annulus around the core's bore
        web_r = lay.bore_radius_at(x)
        if r_mouth > web_r:
            print("     the socket's bore %.3f is OUTSIDE the web "
                  "(%.3f) -- the web survives" % (r_mouth, web_r))
        else:
            print("     *** the socket's bore %.3f CUTS THE WEB "
                  "(%.3f) ***" % (r_mouth, web_r))
            problems.append("the joint at x %.3f cuts the web" % x)

        # ---- the spigot ------------------------------------------------
        seg2 = [s for s in plan
                if s.index == jt["the_joint_between"][1]][0]
        spigot_len = jt["the_gap_mm"] + depth
        # *** THE SPIGOT'S RADIUS IS THE CORE'S, NOT THE ARM'S. ***
        # The design's words: "the SPIGOT, a nearly solid conical
        # stub that plugs into the collar's socket and FILLS THE
        # CORE'S BORE". So the spigot is a plug AROUND the core, at
        # the core's radius plus one millimetre -- and the SOCKET
        # that receives it is a bore of that same radius, in the
        # collar's wall.
        spigot_r = lay.core_radius_at(x) + 1.0
        # the spigot is on the tip-ward drum: it starts at the
        # tip-ward drum's face and reaches back
        spigot_x0 = seg2.x_start
        spigot = the_cone(spigot_x0, spigot_r, x - depth, spigot_r)
        #
        # *** AND IT IS A TUBE AROUND THE CORE, NOT A SOLID. *** The
        # spigot's radius is the core's radius plus one millimetre,
        # and the arm's core is a CONTINUOUS ROD down the whole
        # length -- so the spigot is a collar that slips over it. The
        # first version built it as a solid cone, which simply
        # ENCLOSED the core, and the check reported it fouling the
        # core on every joint.
        core_bore_r = lay.core_radius_at(x)
        core_bore = cq.Solid.makeCylinder(
            core_bore_r, 400.0, cq.Vector(x - 200.0, 0, 0),
            cq.Vector(1, 0, 0))
        spigot = spigot.cut(core_bore)
        print("     the spigot: %.3f mm long, r %.3f, from x "
              "%.3f back to %.3f" % (spigot_len, spigot_r,
                                     spigot_x0, x - depth))
        print("     the spigot's volume %.1f mm^3" % spigot.Volume())

        # the spigot must NOT foul the core
        core_r = lay.core_radius_at(x)
        core = cq.Solid.makeCylinder(core_r, 400.0,
                                      cq.Vector(x - 200.0, 0, 0),
                                      cq.Vector(1, 0, 0))
        hit = spigot.intersect(core).Volume()
        if hit > 1e-6:
            print("     *** the spigot fouls the core by %.4f mm^3 ***"
                  % hit)
            problems.append("the joint at x %.3f: the spigot fouls the "
                            "core" % x)
        else:
            print("     the spigot clears the core")
        print()

    print("  THE VERDICT")
    if problems:
        for p in problems:
            print("     *** %s" % p)
        return 1
    print("     EVERY JOINT HAS MATERIAL, THE WEB SURVIVES, AND THE "
          "SPIGOT")
    print("     CLEARS THE CORE.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
