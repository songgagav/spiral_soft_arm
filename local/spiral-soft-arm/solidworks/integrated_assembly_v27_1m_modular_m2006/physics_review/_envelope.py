"""THE WORKING ENVELOPE: HOW FAR CAN THE GRIPPER GET, AT WHAT CURL?

*** (2026-12-01) *** The reach at the FULL 1230 deg of curl is only
*** 189 mm for the 30-unit layout, because the arm is a LOG SPIRAL and
*** the tip comes back toward the axis. *** But at a small curl the
*** same arm reaches 992 mm. ***

*** SO THE ARM's WORKING ENVELOPE IS A FAMILY OF POSES, *** and the
*** question "how far can it reach" has no answer until the pose is
*** fixed. *** The gripping work happens at SOME curl between the
*** straight arm and the full spiral. ***

*** AND THE FULLY-CURLED STATE IS NOT THE HARD CASE FOR THE STRUCTURE
*** -- it is the hard case for the CABLE: *** at the full curl the
*** cable has travelled the whole spiral, so its total travel -- and so
*** the spool's capacity -- is the maximum. *** The design must
*** satisfy BOTH: the reach at the working pose, and the travel at the
*** full curl. ***

*** THIS MODULE MEASURES, FOR EACH CANDIDATE: ***
***   - the reach at the FULL curl (the retracted pose), ***
***   - the MAXIMUM reach over the curl (the extended pose), ***
***   - the curl at which that maximum happens, and ***
***   - the reach at a WORKING pose (half the full curl). ***
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v30_spine
import _reach_curve as rc


def the_pose(lay, theta):
    """The spine's pose at a per-joint turn: the root's position and
    the tip-to-root distance."""
    return rc.the_walk(lay, theta)


def the_envelope(lay, n_steps=61):
    rows = []
    dtheta = math.radians(lay.dtheta_deg)
    for i in range(n_steps):
        f = i / float(n_steps - 1.0)
        (_rx, _ry), d = rc.the_walk(lay, dtheta * f)
        rows.append({"the_frac": f, "the_curl_deg": math.degrees(dtheta) * f,
                     "the_reach": d})
    return rows


CANDIDATES = [
    ("A  the shortest", 19, 8.8, 1800),
    ("B  the reach", 18, 6.0, 2000),
    ("C  the margin", 20, 8.8, 2000),
    ("D  the reach+margin", 19, 7.0, 2000),
    ("E  the longest", 19, 8.0, 2100),
]


if __name__ == "__main__":
    print("=" * 86)
    print("THE WORKING ENVELOPE: THE REACH AGAINST THE CURL")
    print("=" * 86)
    print()
    print("  %-22s %7s %10s %10s %10s %10s" %
          ("the candidate", "n", "the full", "the max", "the curl at",
           "the half"))
    print("  %-22s %7s %10s %10s %10s %10s" %
          ("", "", "curl", "reach", "the max", "curl's reach"))
    print()
    rows_out = []
    for name, n, tip, length in CANDIDATES:
        dtheta = vc.TOTAL_CURL / (n - 1)
        lay = vl.the_layout(n_units=n, dtheta_deg=dtheta,
                             tip_dia_mm=tip, length_mm=length)
        env = the_envelope(lay)
        full = env[-1]["the_reach"]
        best = max(env, key=lambda r: r["the_reach"])
        half = env[len(env) // 2]["the_reach"]
        print("  %-22s %7d %10.1f %10.1f %10.1f %10.1f"
              % (name, n, full, best["the_reach"],
                 best["the_curl_deg"], half))
        rows_out.append({"the_name": name, "the_n": n, "the_tip": tip,
                         "the_length": length,
                         "the_reach_full": full,
                         "the_reach_max": best["the_reach"],
                         "the_curl_at_max": best["the_curl_deg"],
                         "the_reach_half": half,
                         "the_curve": env})

    print()
    print("=" * 86)
    print("THE READ-OUT")
    print("=" * 86)
    print()
    print("  *** THE REACH AT THE FULL CURL IS THE RETRACTED POSE, AND IT")
    print("  *** IS SHORT -- THE ARM IS A LOG SPIRAL. *** The reach that")
    print("  *** matters for grasping is the EXTENDED pose, and the")
    print("  *** maximum reach over the curl is what the machine can do. ***")
    print()
    print("  *** AND THE CABLE's TRAVEL IS SET BY THE FULL CURL: *** the")
    print("  *** cable must pay out the whole spiral to get there, so the")
    print("  *** spool's capacity is sized by the MATERIAL LENGTH, not by")
    print("  *** the reach. *** Two different quantities again. ***")
    print()
    with open("_v30_envelope.json", "w", encoding="utf-8") as f:
        json.dump(rows_out, f, indent=1)
    print("  the envelope -> _v30_envelope.json")
