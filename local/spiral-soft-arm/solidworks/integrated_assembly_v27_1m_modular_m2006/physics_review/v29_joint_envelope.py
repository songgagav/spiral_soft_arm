"""DESIGN A'S FEASIBLE ENVELOPE.

*** DESIGN A IS CHOSEN: THE SOCKET IS CUT INTO THE DRUM'S PLATEAU. ***

Before it can be built, the envelope has to be measured, because
three quantities fight each other:

  1. THE SOCKET'S DEPTH is limited by the drum's PLATEAU -- the part
     that is at the full radius. Beyond the plateau the skin cones
     back to the bore, and there is no material there to cut.
  2. THE SOCKET'S RADIUS is limited by the drum's WALL: the socket
     must leave a real wall out to the drum's outer radius.
  3. THE SOCKET'S RADIUS is ALSO limited by the CABLE CHANNELS --
     their axes are at 60-89 % of the arm's radius, so a socket
     wider than the channel's INNERMOST point would cut the channel
     in half.

And the spigot's length follows: it has to span the gap and the
whole engagement.

This module measures the envelope and reports what is feasible.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import v29_arm                              # noqa: E402
import v29_print_segments as ps             # noqa: E402

#: the minimum wall the socket must leave, in mm.
MIN_WALL_MM = 4.0
#: the minimum clearance between the socket's bore and a channel's
#: innermost point, in mm.
MIN_CHANNEL_CLEAR_MM = 1.0


def the_envelope(lay, joint, plan):
    """The joint's feasible envelope."""
    x = joint["the_x_mm"]
    seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
    u = lay.unit(seg.unit_last)

    # the plateau, in the material's frame
    plateau_a = u.cone_a - u.trim_a
    plateau_b = u.cone_b - u.trim_a
    # the plateau's length
    plateau_len = plateau_b - plateau_a

    # the channel's innermost point at the joint
    chan_ax = ps.the_channel_axis(lay, x)
    chan_r = ps.the_channel_radius(lay, x)
    chan_in = chan_ax - chan_r

    # the socket's radius limits
    r_wall = u.r_out_max - MIN_WALL_MM
    r_chan = chan_in - MIN_CHANNEL_CLEAR_MM
    r_socket_max = min(r_wall, r_chan)

    # the socket's depth: it must stay in the plateau, but it can
    # also go into the down-cone as long as the material is still
    # there. The deepest station where the outer radius is still
    # r_socket_max is found by walking back.
    depth = 0.0
    for i in range(200):
        xl = u.length - 0.1 * i
        if xl < 0:
            break
        if u.outer_radius(xl) >= r_socket_max:
            depth = u.length - xl
        else:
            break

    return {
        "the_x": x,
        "the_drum": u,
        "the_plateau_len": plateau_len,
        "the_plateau_a": plateau_a,
        "the_plateau_b": plateau_b,
        "the_chan_ax": chan_ax,
        "the_chan_r": chan_r,
        "the_chan_in": chan_in,
        "the_r_wall": r_wall,
        "the_r_chan": r_chan,
        "the_socket_r_max": r_socket_max,
        "the_depth": depth,
        "the_gap": joint["the_gap_mm"],
    }


def main() -> int:
    print("=" * 78)
    print("DESIGN A'S FEASIBLE ENVELOPE")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    plan, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, plan)

    print("  %-8s %8s %8s %8s %8s %8s %8s %8s"
          % ("the joint", "the drum", "the plat", "the chan",
             "the wall", "the chan", "the socket", "the depth"))
    rows = []
    for jt in joints:
        e = the_envelope(lay, jt, plan)
        rows.append(e)
        print("  %-8s %8.2f %8.2f %8.2f %8.2f %8.2f %8.2f %8.2f"
              % ("%d-%d" % tuple(jt["the_joint_between"]),
                 e["the_drum"].length, e["the_plateau_len"],
                 e["the_chan_in"], e["the_r_wall"], e["the_r_chan"],
                 e["the_socket_r_max"], e["the_depth"]))
    print()

    print("  THE SPOOL OF CONSEQUENCES")
    print()
    for e, jt in zip(rows, joints):
        gap = e["the_gap"]
        depth = e["the_depth"]
        spigot = gap + depth
        # the spigot's radius at the mouth and at the bottom: it is a
        # cone at the ARM's rate, so the socket is a cone at the same
        # rate and the clearance is one number all the way
        rate = jt["the_taper_rate_mm_per_mm"]
        r_bottom = e["the_socket_r_max"] - 2 * ps.SPIGOT_CLEARANCE_MM
        r_mouth = r_bottom + rate * depth
        print("  %-8s the socket r %.3f -> %.3f over %.2f mm"
              % ("%d-%d" % tuple(jt["the_joint_between"]),
                 r_mouth, r_bottom, depth))
        print("           the spigot is %.2f mm long (the gap %.2f + the "
              "engagement %.2f)" % (spigot, gap, depth))
        print("           the spigot's mouth radius %.3f, and the "
              "tip-ward drum's" % r_mouth)
        # the tip-ward segment's first drum's outer radius
        seg2 = [s for s in plan
                if s.index == jt["the_joint_between"][1]][0]
        u2 = lay.unit(seg2.unit_first)
        print("           plateau is %.3f -- %s"
              % (u2.r_out_max,
                 "the spigot's base is FATTER than its mouth, so the "
                 "spigot necks DOWN"
                 if u2.r_out_max > r_mouth else "the spigot's base is "
                 "thinner than its mouth"))
        print()

    print("  THE VERDICT")
    tight = [e for e in rows if e["the_depth"] < 8.0]
    if tight:
        print("     %d JOINTS HAVE LESS THAN 8 mm OF USABLE ENGAGEMENT."
              % len(tight))
        for e in tight:
            print("     the joint at x %.3f: only %.2f mm." %
                  (e["the_x"], e["the_depth"]))
        print("     The engagement's depth is set by the CABLE CHANNELS,")
        print("     not by the wall: the channels' innermost point is at")
        print("     60-89 %% of the arm's radius, well inside the drum.")
    else:
        print("     EVERY JOINT HAS ROOM.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
