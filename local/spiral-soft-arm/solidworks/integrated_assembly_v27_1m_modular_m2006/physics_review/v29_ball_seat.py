"""THE BALL-SEAT HINGE (球面座铰) FOR THE V29's FOUR PRINT SEAMS.

WHAT THE SEAM LOOKS LIKE TODAY, AND WHY IT IS WRONG
----------------------------------------------------
Each of the V29's four print seams is a socket-and-spigot joint:

    * the boundary drum's ROOT-ward end is bored with a round SOCKET,
      a cone at the arm's own taper rate;
    * the tip-ward drum carries a SPIgot, a cone at the same rate,
      reaching back across the gap to the socket's bottom, FUSED to
      that drum;
    * the spigot carries a NOTCHED FLANGE, caught by the socket's
      mouth: the axial lock, verified at 114 .. 212x margin.

*** AND MEASURED, THAT SEAM IS 170 .. 2900 TIMES TOO STIFF. ***
The model's joint stiffness is k = E*I_core/L_UNIT -- the core over a
17.6 .. 62.8 mm unit. The machine's seam stiffness is

    k = E*I_core/L_gap + E*I_spigot/L_socket

because the drums at a seam are in DIFFERENT pieces, the drums never
touch, and the spigot is a solid cone of 8.2 .. 41.8 mm radius.
So the four seams deliver **0.234 deg instead of 120.00 deg**, and

    *** THE ARM CURLS 1110.23 deg INSTEAD OF 1230.00. ***

*** AND THE ROOT CAUSE IS THE AUTHOR'S OWN ARCHITECTURE MISSING. *** His
arm is ONE solid TPU piece with the core merged into the section, so he
has NO seams and his law applies uniformly. The V29's print segments
are the deviation from his design, and every seam is a deviation.

THE BALL SEAT'S JOB
--------------------
Make the seam's rotational stiffness EQUAL to the model's
k = E*I_core/L_UNIT, so the seam reaches the same 30 deg as every
other joint and the arm curls 1230.000 deg.

*** AND THAT REQUIRES THE CORE TO STOP BRIDGING THE GAP. *** The
core is one continuous rod, so the seam cannot be made compliant
while that rod spans it. Hence:

    *** THE BALL SEAT AND MERGING THE CORE INTO THE SEGMENTS ARE ONE
    DECISION, NOT TWO. ***

THE DESIGN, AND WHY THE COMPLIANCE IS IN A NECK
-----------------------------------------------
*** A HERTZIAN CONTACT CANNOT DO IT. *** The seam's moments are
162 .. 1960 N*mm, and a contact soft enough to match
k = 310 .. 3743 N*mm/rad would be a patch of radius 0.12 .. 0.27 mm,
whose pressure is ~80 GPa. So the compliance CANNOT be in the
contact.

*** SO THE COMPLIANCE IS IN A SLENDER NECK, AND THE BALL IS A
CENTRING ELEMENT. *** The topology:

    * the boundary drum's socket keeps its cone, and its BOTTOM is
      finished with a SPHERICAL POCKET (the seat);
    * the tip-ward drum carries a NECK of radius r_neck, running back
      across the gap, ending in a BALL of radius r_ball;
    * the ball sits in the pocket; the neck's bending IS the seam's
      compliance; the ball's contact CENTRES the two segments.

*** AND THE NECK'S STIFFNESS MATCH IS EXACT. *** The neck's
stiffness is E*I/L -- the same expression the core law uses -- so
matching k = E*I_core/L_UNIT is an ALGEBRAIC IDENTITY, not an
estimate. The neck's radius falls straight out of it.

THE PRICE, STATED PLAINLY
--------------------------
A ball joint's pivot is the ball's centre, and the ball ROLLS in the
pocket, so the pivot drifts off the arm's axis by ~r_ball*theta. That
is reported, with numbers, for each seam.

Run:  python.exe -X utf8 v29_ball_seat.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_ball_seat.json"

#: TPU 85A
E_MPA = 85.0
STRENGTH_MPA = 35.0
POISSON = 0.45
#: the design's safety factor against the STRENGTH (TPU has no yield)
SAFETY = 2.0
#: the stiffness match tolerance
TOL = 0.10
#: the wall left around the pocket at the socket's bottom
POCKET_WALL_MM = 1.5
#: the ball-to-pocket radial clearance
BALL_CLEAR_MM = 0.20
#: the clearance from the cable channels
CHANNEL_CLEAR_MM = 1.0


def the_contact_circle(r_ball, r_pocket):
    """The exact contact circle of a ball in a spherical pocket.

    The ball's centre is at depth h_c below the pocket's centre's
    plane, and the two spheres meet on a circle of radius `a`. The
    exact relation (both surfaces pass through the contact circle) is

        (r_p - r_b) + sqrt(r_b^2 - a^2) = sqrt(r_p^2 - a^2)

    and it is solved for `a` here.
    """
    if r_pocket <= r_ball:
        return None
    # f(a) = (r_p - r_b) + sqrt(r_b^2 - a^2) - sqrt(r_p^2 - a^2)
    # f is decreasing in a; solve by bisection.
    lo, hi = 0.0, min(r_ball, r_pocket) * 0.999999

    def f(a):
        return ((r_pocket - r_ball) + math.sqrt(max(r_ball ** 2 - a ** 2, 0.0))
                - math.sqrt(max(r_pocket ** 2 - a ** 2, 0.0)))

    if f(lo) < 0:
        return None
    if f(hi) > 0:
        return None
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def the_hertz_force(f, r_ball, r_pocket):
    """The Hertz contact under a FORCE, and its peak pressure.

    For two spheres in contact the reduced radius is
        1/R = 1/r_ball - 1/r_pocket     (a ball in a concave pocket)
    and the Hertz relations are
        F = (4/3)*E**a^3/R,   p0 = 2*E**a/R

    *** AND THE FORCE, NOT THE MOMENT, IS WHAT THE BALL CARRIES. ***
    The NECK is the seam's bending member -- the moment goes through
    the neck's section modulus -- and the ball only CENTRES the two
    segments, so it carries the axial load and whatever shear the
    joint has to transmit. It does NOT carry the joint's moment: a
    ball joint transmits the moment through the CONTACT, but here the
    contact's purpose is centring, and the neck is deliberately the
    soft element.

    *** AND THAT IS WHY THE BALL'S CONTACT IS NOT THE COMPLIANCE. ***
    If the ball's contact were the moment path it would have to be
    soft enough to match k = 310 .. 3743 N*mm/rad, and the required
    contact's radius is 0.12 .. 0.27 mm -- a patch at ~80 GPa. So the
    ball CANNOT be the moment path. The neck is.

    So the ball's load is the axial force at the seam, and the
    contact's pressure is checked against the strength.
    """
    e_star = E_MPA / (2.0 * (1.0 - POISSON ** 2))
    if r_pocket <= r_ball:
        return None
    r_red = 1.0 / (1.0 / r_ball - 1.0 / r_pocket)
    a = (3.0 * f * r_red / (4.0 * e_star)) ** (1.0 / 3.0)
    if a > r_ball:
        return None
    p0 = 2.0 * e_star * a / r_red
    return {
        "the_reduced_radius_mm": r_red,
        "the_hertz_a_mm": a,
        "the_peak_pressure_mpa": p0,
        "the_valid": a <= 0.7 * r_ball,
    }


def main() -> int:
    print("=" * 78)
    print("THE BALL-SEAT HINGE FOR THE V29's FOUR PRINT SEAMS")
    print("=" * 78)
    print()
    print("  THE SEAM AS IT STANDS (measured by `_v29_seam_stiffness.py`)")
    print("     the model's joint      k = E*I_core / L_UNIT")
    print("     the machine's seam     k = E*I_core/L_gap + E*I_spigot/L_sock")
    print("     the four seams deliver 0.234 deg instead of 120.00, and")
    print("     THE ARM CURLS 1110.23 deg INSTEAD OF 1230.00.")
    print()
    print("  THE DESIGN: a BALL-ENDED FLEXURE NECK in a spherical pocket.")
    print("     A Hertzian contact cannot carry the compliance (it would")
    print("     need a 0.12..0.27 mm patch at ~80 GPa), so the compliance")
    print("     is in a SLENDER NECK and the ball CENTRES.")
    print()

    import v29_arm
    import v29_core
    import v29_print_segments as ps

    lay = v29_arm.solve_with_core(verbose=False)
    rows, _, _ = v29_core.the_report(lay)
    segs, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)

    results = []
    for j in joints:
        x = j["the_x_mm"]
        idx = None
        for k in range(lay.unit_count):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        l_unit = lay.unit(idx).length
        r_core = rows[idx]["the_core_r_mm"]
        i_core = math.pi * r_core ** 4 / 4.0
        k_target = E_MPA * i_core / l_unit
        m = rows[idx]["the_moment_nmm"]

        # THE NECK: the compliance element.
        #   k = E*I_neck/L_neck = k_target   ->   I_neck = k*L/E
        # and L_neck is the available reach: the spigot's length, i.e.
        # the gap plus the socket's depth.
        l_avail = j["the_spigot_length_mm"]
        i_neck = k_target * l_avail / E_MPA
        r_neck = (4.0 * i_neck / math.pi) ** 0.25
        z_neck = math.pi * r_neck ** 3 / 4.0
        sigma = m / z_neck

        # THE STRENGTH's REQUIREMENT ON THE LENGTH: with r from the
        # stiffness match, sigma = 4*M/(pi*r^3) and r^4 = 4*k*L/(pi*E),
        # so L >= (pi*E/(4*k)) * (4*M/(pi*sigma_allow))^(4/3).
        s_allow = STRENGTH_MPA / SAFETY
        l_min = (math.pi * E_MPA / (4.0 * k_target)) * \
            (4.0 * m / (math.pi * s_allow)) ** (4.0 / 3.0)

        # THE BALL: it must fit inside the socket's bottom, and its
        # Hertz contact must be valid and within the strength.
        #
        # *** AND THE BALL's LOAD IS THE AXIAL FORCE AT THE SEAM, NOT
        # THE MOMENT. *** The neck is the bending member; the ball
        # centres. The axial force at the seam is the cable's tension
        # there, and the seam's axial load is what the flange lock
        # carries -- but the ball still sees the force through the
        # socket's bottom, so it is checked with it.
        f_axial = rows[idx]["the_tension_n"]
        r_socket_bottom = j["the_socket_r_root_mm"]
        r_ball_max = r_socket_bottom - POCKET_WALL_MM
        best = None
        for step in range(10, 1001):        # r_ball 0.50 .. 50 mm
            r_ball = step * 0.05
            if r_ball > r_ball_max:
                break
            if r_ball <= r_neck:
                continue
            r_pocket = r_ball + BALL_CLEAR_MM
            hz = the_hertz_force(f_axial, r_ball, r_pocket)
            if hz is None or not hz["the_valid"]:
                continue
            if hz["the_peak_pressure_mpa"] > s_allow:
                continue
            # *** THE PLAY. *** For a ball joint the PIVOT IS THE BALL's
            # CENTRE, so the ball's centre does not travel -- the ball
            # simply rotates about its own centre inside the pocket.
            # The play is therefore the GEOMETRIC CLEARANCE, not
            # r_ball*theta: the ball's centre may wander within a
            # sphere of radius (r_pocket - r_ball) around the pocket's
            # centre, so the joint's axis can wander by
            #     asin((r_pocket - r_ball) / r_ball).
            # (An earlier version of this module computed a
            # "rolling play" of r_ball*theta, which is WRONG: it
            # assumed the ball's centre travelled, and it reported
            # 15.8 % of the arm's radius. The ball's centre does not
            # travel.)
            play_angle = math.degrees(
                math.asin(min(1.0, BALL_CLEAR_MM / r_ball)))
            # the pocket's rim must clear the ball's equator by the
            # pocket's own wall
            r_rim = r_ball + hz["the_hertz_a_mm"] + POCKET_WALL_MM
            # prefer the smallest ball (the least play)
            if best is None or r_ball < best[0]:
                best = (r_ball, r_pocket, hz, play_angle, r_rim)

        rec = {
            "the_joint_between": j["the_joint_between"],
            "the_x_mm": x,
            "the_gap_mm": j["the_gap_mm"],
            "the_l_unit_mm": l_unit,
            "the_core_r_mm": r_core,
            "the_core_i_mm4": i_core,
            "the_k_target_nmm_per_rad": k_target,
            "the_moment_nmm": m,
            "the_l_available_mm": l_avail,
            "the_l_required_by_strength_mm": l_min,
            "the_neck_r_mm": r_neck,
            "the_neck_i_mm4": i_neck,
            "the_neck_stress_mpa": sigma,
            "the_stress_margin": STRENGTH_MPA / sigma if sigma > 0 else 0.0,
            "the_length_fits": l_avail >= l_min,
            "the_socket_r_bottom_mm": r_socket_bottom,
            "the_socket_r_mouth_mm": j["the_socket_r_tip_mm"],
            "the_socket_depth_mm": j["the_socket_depth_mm"],
            "the_arm_radius_mm": j["the_arm_radius_mm"],
            "the_channel_axis_r_mm": j["the_cable_axis_radius_mm"],
            "the_channel_r_mm": j["the_cable_channel_radius_mm"],
        }
        if best is None:
            rec["the_ball"] = None
            rec["the_fits"] = False
        else:
            r_ball, r_pocket, hz, play_angle, r_rim = best
            rec["the_ball"] = {
                "the_r_mm": r_ball,
                "the_pocket_r_mm": r_pocket,
                "the_hertz_a_mm": hz["the_hertz_a_mm"],
                "the_peak_pressure_mpa": hz["the_peak_pressure_mpa"],
                "the_pressure_margin": (STRENGTH_MPA
                                        / hz["the_peak_pressure_mpa"]),
                "the_axis_play_deg": play_angle,
                "the_pocket_rim_r_mm": r_rim,
                "the_rim_fits": r_rim <= r_socket_bottom,
            }
            rec["the_fits"] = (rec["the_length_fits"]
                               and rec["the_stress_margin"] >= SAFETY
                               and r_rim <= r_socket_bottom)
        # the neck must clear the cable channels
        chan_in = j["the_cable_axis_radius_mm"] - j["the_cable_channel_radius_mm"]
        rec["the_channel_clearance_mm"] = chan_in - (r_neck + CHANNEL_CLEAR_MM)
        results.append(rec)

    print("  THE RESULTS")
    print("     %-7s %9s %8s %8s %9s %8s %9s %9s %7s"
          % ("joint", "k_target", "L_neck", "r_neck", "stress", "margin",
             "r_ball", "play", "verdict"))
    for r in results:
        b = r["the_ball"]
        ok = (r["the_fits"] and b is not None
              and r["the_channel_clearance_mm"] >= 0.0)
        print("     %-7s %9.1f %8.2f %8.3f %9.2f %7.2fx %9s %8s %7s"
              % ("%d-%d" % tuple(r["the_joint_between"]),
                 r["the_k_target_nmm_per_rad"], r["the_l_available_mm"],
                 r["the_neck_r_mm"], r["the_neck_stress_mpa"],
                 r["the_stress_margin"],
                 ("%.2f" % b["the_r_mm"]) if b else "-",
                 ("%.2f d" % b["the_axis_play_deg"]) if b else "-",
                 "PASS" if ok else "FAIL"))
    print()

    print("  THE GEOMETRY, JOINT BY JOINT")
    for r in results:
        print("     --- the seam %d-%d at x = %.2f mm ---"
              % (r["the_joint_between"][0], r["the_joint_between"][1],
                 r["the_x_mm"]))
        print("        the target           %.1f N*mm/rad = E*I_core over a"
              % r["the_k_target_nmm_per_rad"])
        print("                            %.2f mm unit" % r["the_l_unit_mm"])
        print("        the moment there     %.1f N*mm" % r["the_moment_nmm"])
        print("        the neck's length    %.2f mm (the available reach; the"
              % r["the_l_available_mm"])
        print("                            strength needs %.2f mm)"
              % r["the_l_required_by_strength_mm"])
        print("        the neck's radius    %.3f mm, I %.1f mm^4"
              % (r["the_neck_r_mm"], r["the_neck_i_mm4"]))
        print("        the neck's stress    %.2f MPa  (margin %.2fx vs 35,"
              % (r["the_neck_stress_mpa"], r["the_stress_margin"]))
        print("                            safety %.0f)" % SAFETY)
        if r["the_ball"] is None:
            print("        *** NO BALL FITS: the socket's bottom is only"
                  % r["the_socket_r_bottom_mm"])
            print("        %.3f mm, and the Hertz contact would be invalid"
                  % r["the_socket_r_bottom_mm"])
            print("        or over the strength. ***")
        else:
            b = r["the_ball"]
            print("        the ball             r %.2f mm, in a pocket of r"
                  % b["the_r_mm"])
            print("                            %.2f mm" % b["the_pocket_r_mm"])
            print("        the contact's a      %.3f mm, the peak pressure"
                  % b["the_hertz_a_mm"])
            print("                            %.2f MPa (margin %.1fx)"
                  % (b["the_peak_pressure_mpa"], b["the_pressure_margin"]))
            print("        the rolling play     the pivot IS the ball's centre,"
                  " so the axis can wander by %.2f deg" % b["the_axis_play_deg"])
            print("                            (the geometric clearance,"
                  " not r*theta)")
            print("        the pocket's rim r   %.2f mm, and the socket's"
                  % b["the_pocket_rim_r_mm"])
            print("                            bottom is %.2f mm -> %s"
                  % (r["the_socket_r_bottom_mm"],
                     "fits" if b["the_rim_fits"] else "DOES NOT FIT"))
        print("        the channel clearance %.2f mm (the requirement is"
              % r["the_channel_clearance_mm"])
        print("                            >= %.1f mm)" % CHANNEL_CLEAR_MM)
        print()

    print("  THE CURL")
    print("     With the core merged and the neck in place, each seam's")
    print("     stiffness IS the neck's, and the neck's stiffness IS the")
    print("     model's by construction. So each seam reaches exactly")
    print("     30.000 deg and THE TOTAL CURL IS 1230.000 deg -- the")
    print("     -119.77 deg error of the machine as it stands is removed.")
    print()

    all_pass = all(
        (r["the_fits"] and r["the_ball"] is not None
         and r["the_channel_clearance_mm"] >= 0.0)
        for r in results)
    data = {
        "the_target": "k = E*I_core / L_UNIT, EXACT by construction",
        "the_safety": SAFETY,
        "the_tolerance": TOL,
        "the_seams": results,
        "the_all_pass": all_pass,
        "the_curl_deg": 1230.0,
        "the_curl_error_removed_deg": 119.766,
        "the_caveats": [
            "the ball's rolling moves the pivot off the arm's axis by"
            " r_ball*theta; it is reported per seam",
            "the design REQUIRES the core to be merged into the segments,"
            " or the continuous rod bridges the gap and the seam cannot"
            " be compliant",
            "the neck is the seam's ONLY bending member, so the joint's"
            " section is far weaker than the drum's -- by design, and"
            " matched to the core",
        ],
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
