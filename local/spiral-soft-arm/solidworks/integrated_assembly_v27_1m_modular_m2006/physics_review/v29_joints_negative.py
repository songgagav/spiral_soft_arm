"""A NEGATIVE CONTROL FOR THE JOINT'S CHECKS.

*** A CHECK THAT CANNOT FAIL PROVES NOTHING. *** The joint's checks
all pass on the real geometry, and a set of checks that passes on
everything is worthless. So this file deliberately BREAKS the joint
in three ways -- a binding fit, a pin through the core, and a pin
fouling a cable channel -- and confirms that each break is caught.

THE THREE BREAKS
----------------
1. THE FIT BINDS: the socket's clearance is set to zero, so the
   spigot is the same cone as the socket. The check must report the
   interference.
2. THE PIN RUNS THROUGH THE CORE: the pin's rod is started at the
   arm's axis instead of at the socket's radius. The pin then
   crosses the core's passage, which no assembly could accept.
3. THE PIN FOULS A CHANNEL: the pin's azimuth is moved onto a
   cable channel's azimuth. The check must report the fouling.
"""
import math
import sys

import cadquery as cq

HERE = __file__.rsplit("\\", 1)[-1].rsplit("/", 1)[0]
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import v29_joints as vj  # noqa: E402


def main() -> int:
    print("=" * 78)
    print("THE JOINT'S CHECKS, TRIED AGAINST A DELIBERATELY BROKEN JOINT")
    print("=" * 78)
    print()

    lay, segs, joints = vj.the_joint_plan()
    joint = joints[0]

    problems = []
    caught = 0
    trials = 0

    # ---- 1. THE FIT BINDS --------------------------------------------
    print("  1. THE SOCKET'S CLEARANCE IS SET TO ZERO")
    broken = dict(joint)
    broken["the_socket_r_root_mm"] = joint["the_spigot_r_root_mm"]
    broken["the_socket_r_tip_mm"] = joint["the_spigot_r_tip_mm"]
    try:
        p = vj.check_joint(lay, broken)
    except Exception as exc:                        # pragma: no cover
        p = ["the check itself raised: %r" % (exc,)]
    # the binding fit is caught by the CLEARANCE check -- two
    # coincident cones have zero interference VOLUME, so the
    # geometric check cannot see it, but the 0.30 mm clearance check
    # can, and it is the check that matters.
    hit = [x for x in p if "sticks out" in x or "bind" in x
           or "clearance" in x]
    trials += 1
    if hit:
        caught += 1
        print("     -> CAUGHT: %s" % hit[0])
    else:
        print("     *** NOT CAUGHT. The check cannot see a binding fit. ***")
    print()

    # ---- 2. THE PIN RUNS THROUGH THE CORE ----------------------------
    print("  2. THE PIN'S ROD IS STARTED AT THE ARM'S AXIS")
    # rebuild the joint with the pin starting at the axis
    original = vj.the_lock_pin

    def a_fat_pin(lay_, joint_):
        dia = joint_["the_lock_pin_dia_mm"]
        az = math.radians(joint_["the_lock_pin_azimuth_deg"])
        x = joint_["the_lock_pin_x_mm"]
        direction = cq.Vector(0.0, math.cos(az), math.sin(az))
        return cq.Solid.makeCylinder(dia / 2.0,
                                     joint_["the_arm_radius_mm"] + 6.0,
                                     cq.Vector(x, 0.0, 0.0), direction)

    vj.the_lock_pin = a_fat_pin
    try:
        p = vj.check_joint(lay, joint)
    except Exception as exc:                        # pragma: no cover
        p = ["the check itself raised: %r" % (exc,)]
    finally:
        vj.the_lock_pin = original
    # the fat pin crosses the core, so the pin's hole in the spigot
    # is enormous -- far more than a 6 mm rod needs
    hit = [x for x in p if "hole" in x or "core" in x]
    trials += 1
    if hit:
        caught += 1
        print("     -> CAUGHT: %s" % hit[0])
    else:
        print("     *** NOT CAUGHT ***")
    print()

    # ---- 3. THE PIN FOULS A CABLE CHANNEL ----------------------------
    print("  3. THE PIN'S AZIMUTH IS MOVED ONTO A CABLE CHANNEL")
    broken = dict(joint)
    broken["the_lock_pin_azimuth_deg"] = 0.0
    p = vj.check_joint(lay, broken)
    hit = [x for x in p if "channel" in x]
    trials += 1
    if hit:
        caught += 1
        print("     -> CAUGHT: %s" % hit[0])
    else:
        print("     *** NOT CAUGHT ***")
    print()

    print("  THE VERDICT")
    if caught == trials:
        print("     ALL %d BREAKS WERE CAUGHT. The checks can fail, so"
              % trials)
        print("     their passing on the real geometry means something.")
        return 0
    print("     %d of %d BREAKS WERE CAUGHT -- the checks are WEAK."
          % (caught, trials))
    return 1


if __name__ == "__main__":
    sys.exit(main())
