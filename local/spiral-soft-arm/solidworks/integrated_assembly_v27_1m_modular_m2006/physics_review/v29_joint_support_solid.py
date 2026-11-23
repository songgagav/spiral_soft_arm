"""THE SOCKET'S SUPPORT, MEASURED ON THE SOLID.

The analytic profile said the socket's bore is far wider than the
arm's material at the joint. That is a strong claim, so it is
checked on the BUILT SOLID: cut the socket's bore from the
root-ward segment's last drum and see what is left.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cadquery as cq                      # noqa: E402
import v29_arm                             # noqa: E402
import v29_print_segments as ps            # noqa: E402
import _v29_cad as cad                     # noqa: E402
import v29_joints as vj                    # noqa: E402


def main() -> int:
    print("=" * 78)
    print("THE SOCKET'S SUPPORT, MEASURED ON THE SOLID")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    plan, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, plan)

    bad = 0
    for jt in joints:
        x = jt["the_x_mm"]
        seg = [p for p in plan if abs(p.x_end - x) < 1e-6][0]
        last = seg.unit_last
        u = lay.unit(last)

        drum = cad.build_drum(lay, last).val()
        v_before = drum.Volume()

        # the socket's bore, as a tool
        _, bore, _, _ = vj.the_joint_parts(lay, jt)
        after = drum.cut(bore)
        v_after = after.Volume()

        # what is left AT the joint's own station
        bb = after.BoundingBox()
        print("  THE JOINT AT x %.3f" % x)
        print("     the last unit of the root-ward segment: %d" % last)
        print("     the drum's volume before the cut   %10.1f mm^3"
              % v_before)
        print("     the drum's volume after the cut    %10.1f mm^3"
              % v_after)
        print("     the material the bore REMOVED      %10.1f mm^3 "
              "(%.1f %%)" % (v_before - v_after,
                             100.0 * (v_before - v_after) / v_before))
        print("     what is left spans x %.3f..%.3f"
              % (bb.xmin, bb.xmax))
        if v_after < 1.0:
            print("     *** NOTHING IS LEFT. The socket's bore removes the "
                  "segment's end entirely. ***")
            bad += 1
        else:
            print("     -> something is left")
        print()

    print("  THE VERDICT")
    if bad:
        print("     %d of %d JOINTS HAVE NO MATERIAL FOR THEIR SOCKET."
              % (bad, len(joints)))
        print("     The joint's dimensions come from the arm's RADIUS law,")
        print("     but the arm's drums are BARRELS whose skin tapers back")
        print("     to the bore at every end -- so at a joint there is no")
        print("     material out to the arm's radius to cut a socket from.")
        return 1
    print("     EVERY SOCKET HAS MATERIAL TO BE CUT FROM.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
