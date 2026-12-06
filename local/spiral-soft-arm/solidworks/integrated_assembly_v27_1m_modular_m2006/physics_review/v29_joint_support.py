"""THE SOCKET'S SUPPORT: DOES THE ROOT-WARD SEGMENT HAVE ANY MATERIAL
FOR THE SOCKET TO BE CUT FROM?

*** THE JOINT'S DIMENSIONS COME FROM `v29_print_segments.py`, AND
THEY ARE SELF-CONSISTENT AS NUMBERS. *** The spigot's radius is the
arm's radius less the clearance, and the socket is the spigot plus
twice the clearance -- so the cone-on-cone fit is right, and the
clearance is one number all the way along.

*** BUT THE ARM'S OWN MATERIAL IS NOT A CONE. *** The arm's drums are
BARRELS: their outer skin tapers back to the bore's radius at each
end, so at a drum BOUNDARY -- which is exactly where a joint sits --
the arm's own material is a thin ring at the bore's radius, not the
plateau's radius.

So the socket's bore, dimensioned on the ARM's radius law, may be
LARGER THAN THE SEGMENT'S ACTUAL MATERIAL at the joint. This module
measures that, on the real drums, and reports it.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import v29_arm                       # noqa: E402
import v29_print_segments as ps      # noqa: E402


def the_profile(lay, j):
    """The drum's outer radius at a set of stations across its length."""
    u = lay.unit(j)
    out = []
    n = 40
    for i in range(n + 1):
        xl = u.length * i / n
        out.append((u.x_start + xl, u.outer_radius(xl)))
    return out


def main() -> int:
    print("=" * 78)
    print("THE SOCKET'S SUPPORT")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    plan, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, plan)

    worst = None
    for jt in joints:
        x = jt["the_x_mm"]
        # the root-ward segment's LAST unit
        seg = [p for p in plan if abs(p.x_end - x) < 1e-6][0]
        last = seg.unit_last
        u = lay.unit(last)
        prof = the_profile(lay, last)

        # the socket's bore, as a function of x over the engagement
        length = jt["the_spigot_length_mm"]
        s_root = jt["the_socket_r_root_mm"]
        s_tip = jt["the_socket_r_tip_mm"]

        # for each station of the drum, the socket's radius there
        # (the socket spans x .. x - length)
        unsupported = 0.0
        worst_station = None
        for (xs, r_drum) in prof:
            if not (x - length - 1e-9 <= xs <= x + 1e-9):
                continue
            frac = (x - xs) / length
            r_socket = s_root + frac * (s_tip - s_root)
            if r_drum < r_socket - 1e-9:
                unsupported += 1.0
                if worst_station is None or (r_socket - r_drum) > \
                        (worst_station[1] - worst_station[0]):
                    worst_station = (r_drum, r_socket, xs)

        print("  THE JOINT AT x %.3f  (between the segments %d and %d)"
              % (x, seg.index, seg.index + 1))
        print("     the root-ward segment's last unit: %d, x %.3f..%.3f"
              % (last, u.x_start, u.x_start + u.length))
        print("     the arm's plateau radius        %.4f" % u.r_out_max)
        print("     the socket's bore at the mouth   %.4f" % s_root)
        print("     the socket's bore at the far end %.4f" % s_tip)
        if worst_station is None:
            print("     -> THE SOCKET IS FULLY SUPPORTED over the engagement")
        else:
            r_drum, r_socket, xs = worst_station
            print("     *** THE SOCKET IS NOT SUPPORTED at %d of the "
                  "drum's stations." % int(unsupported))
            print("         the worst: at x %.3f the drum's material only "
                  "reaches" % xs)
            print("         r %.4f, but the socket's bore is %.4f -- the "
                  "bore is" % (r_drum, r_socket))
            print("         %.4f mm WIDER than the material it is cut from."
                  % (r_socket - r_drum))
        print()
        if worst is None or (worst_station and
                             (worst_station[1] - worst_station[0]) >
                             (worst[1] - worst[0])):
            worst = worst_station

    print("  THE VERDICT")
    if worst is None:
        print("     EVERY SOCKET IS FULLY SUPPORTED. The joint can be cut "
              "from the")
        print("     root-ward segment's own material.")
        return 0
    r_drum, r_socket, xs = worst
    print("     *** THE SOCKET IS NOT SUPPORTED. ***")
    print("     At x %.3f the arm's own material reaches r %.4f, but the "
          "socket's" % (xs, r_drum))
    print("     bore is %.4f -- %.4f mm wider. Cutting it removes the "
          "segment's" % (r_socket, r_socket - r_drum))
    print("     end entirely, and the collar would float.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
