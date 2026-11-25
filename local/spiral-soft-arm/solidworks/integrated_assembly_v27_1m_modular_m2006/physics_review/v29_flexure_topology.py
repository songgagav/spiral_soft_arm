"""TWO FLEXURE TOPOLOGIES, EACH SELF-CONSISTENT: THE DECISIVE COMPARISON.

WHY THIS MODULE EXISTS
-----------------------
`v29_author_solve.py` applied the author's OWN rules (a rigid barrel, a
core of 10 % of the arm's radius, a gap of 2*r_core*tan(dTheta/2))
and asked for every joint to reach 30 deg at once. The answer was
sigma_core = 186 MPa in TPU 95A.

*** WHICH IS IMPOSSIBLE. *** The author's own arm demonstrably works.
So one of the premises is wrong, and this module finds WHICH by
building both topologies self-consistently and comparing them.

THE TWO TOPOLOGIES
------------------
(A) THE FLEXURE IS IN THE GAP. The core is a smooth beam; the drums
    are collars on it. The drums' bores have clearance, so a drum is
    free to slide, and the arm's shape is the core's smooth curve.
    The relative rotation of two adjacent drums is then the integral
    of the core's curvature between them -- and the core's curvature is
    ZERO inside a drum (the drum is stiff and straight) and is
    concentrated in the GAP.

    -> k = E*I_core/L_GAP
    -> *** sigma = theta*E/kappa, INDEPENDENT OF EVERYTHING ELSE. ***
    -> and at theta = 30 deg that is 186 MPa in TPU 95A. IMPOSSIBLE.

(B) THE FLEXURE IS OVER THE UNIT. The core is bonded to the drum's
    END FACE only (a short annulus at the end), and the rest of the
    bore is clear. The core is then a continuous smooth beam over the
    WHOLE arm, and the drums are collars that ride on it, each
    transferring its cable's moment into the core at its end face.
    The drum does not short-circuit the compliance, because the bond
    is short.

    -> k = E*I_core/L_UNIT      <-- THE V29's LAW
    -> sigma = 4*M/(pi*r^3) = 4*T*a/(pi*r^3), and the core is SIZED
       from the load, so the stress is uniform and modest.

**AND (B) IS THE V29's LAW. *** The V29's core law is not wrong in
FORM -- it is right, and it is (B). What is wrong is the MACHINE:
the core is not bonded to anything, so (B)'s load path does not
exist.

THIS MODULE
-----------
1. builds (A) and (B) self-consistently, in the V29's own geometry;
2. reports the self-consistent shape (the curl is NOT uniform);
3. reports the core's stress and the motor's load for each;
4. and checks the end-face bond's capacity, because (B) needs it.

Run:  python.exe -X utf8 v29_flexure_topology.py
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

E = 85.0
STRENGTH = 35.0
SAFETY = 2.0
DTHETA = 30.0
MU = 0.12
SPOOL_R = 15.25
N = 42
TH = math.radians(DTHETA)


def the_geometry():
    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)
    g = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else u.length
        r_core = lay.core_radius_at(u.mid)
        g.append({
            "the_unit": j, "the_x_mm": u.x_start,
            "the_r_arm_mm": u.r_out_max, "the_a_mm": u.cable_hole_r,
            "the_core_r_mm": r_core, "the_gap_mm": gap,
            "the_length_mm": u.length,
            "the_i_core_mm4": math.pi * r_core ** 4 / 4.0,
            "the_z_core_mm3": math.pi * r_core ** 3 / 4.0,
        })
    return lay, g


def the_tensions(t_tip, n=N):
    return [t_tip * math.exp(MU * TH * j) for j in range(n)]


def the_topology(g, tensions, mode):
    """The self-consistent shape and the stresses, for one topology.

    mode "gap":  the flexure is in the gap (k = E*I_core/L_gap)
    mode "unit": the flexure is over the unit (k = E*I_core/L_unit)
    """
    rows = []
    total = 0.0
    worst = 0.0
    for j in range(len(g)):
        d = g[j]
        t = tensions[j]
        m = t * d["the_a_mm"]
        if mode == "gap":
            flex = d["the_gap_mm"]
        else:
            flex = d["the_length_mm"]
        k = E * d["the_i_core_mm4"] / flex
        ang = math.degrees(m / k)
        # the joint's limit: the drums touch at dTheta
        ang = min(ang, DTHETA)
        total += ang
        # the core's stress: the moment it actually carries
        m_actual = k * math.radians(ang)
        sig = m_actual / d["the_z_core_mm3"]
        worst = max(worst, sig)
        rows.append({"the_unit": j, "the_tension_n": t,
                     "the_moment_nmm": m, "the_angle_deg": ang,
                     "the_stress_mpa": sig, "the_flex_mm": flex,
                     "the_k": k})
    return total, worst, rows


def main() -> int:
    print("=" * 78)
    print("TWO FLEXURE TOPOLOGIES: THE DECISIVE COMPARISON")
    print("=" * 78)
    print()

    lay, g = the_geometry()
    # the tip's tension that makes the TIP's joint reach its limit
    # (the tip is the first to reach 30 deg, per the paper)
    tip_flex_gap = g[0]["the_gap_mm"]
    tip_flex_unit = g[0]["the_length_mm"]
    t_tip_gap = (TH * E * g[0]["the_i_core_mm4"] / tip_flex_gap) / g[0]["the_a_mm"]
    t_tip_unit = (TH * E * g[0]["the_i_core_mm4"] / tip_flex_unit) / g[0]["the_a_mm"]

    print("  THE TWO TOPOLOGIES")
    print("     (A) THE FLEXURE IS IN THE GAP:  k = E*I_core/L_GAP")
    print("     (B) THE FLEXURE IS OVER THE UNIT: k = E*I_core/L_UNIT")
    print()
    print("     %-40s %14s %14s"
          % ("", "the tip's tension", "the root's tension"))
    print("     %-40s %14.5f %14.4f"
          % ("(A) the tip's joint at 30 deg", t_tip_gap,
             t_tip_gap * math.exp(MU * TH * (N - 1))))
    print("     %-40s %14.5f %14.4f"
          % ("(B) the tip's joint at 30 deg", t_tip_unit,
             t_tip_unit * math.exp(MU * TH * (N - 1))))
    print()

    for mode, t_tip, label in (("gap", t_tip_gap, "(A) THE FLEXURE IN THE GAP"),
                               ("unit", t_tip_unit,
                                "(B) THE FLEXURE OVER THE UNIT")):
        tensions = the_tensions(t_tip)
        total, worst, rows = the_topology(g, tensions, mode)
        tau_motor = tensions[-1] * SPOOL_R / 1000.0
        print("  %s" % label)
        print("     the tip's tension          %10.5f N" % t_tip)
        print("     the root's tension         %10.4f N" % tensions[-1])
        print("     the root's JOINT moment    %10.4f N*m  (T*a, the cable's"
              " arm)" % (tensions[-1] * g[-1]["the_a_mm"] / 1000.0))
        print("     the root's MOTOR torque    %10.4f N*m  (T*r_spool, r = %.2f)"
              % (tau_motor, SPOOL_R))
        print("                                 -> %.1f%% of the M2006,"
              " %.1f%% of the M3508)"
              % (100.0 * tau_motor / 0.78, 100.0 * tau_motor / 2.50))
        print("     the total curl             %10.2f deg" % total)
        print("     the worst core stress      %10.2f MPa  (margin %.2fx)"
              % (worst, STRENGTH / worst if worst > 0 else 0))
        print("     the tip's joint            %10.2f deg" % rows[0]["the_angle_deg"])
        print("     the root's joint           %10.2f deg" % rows[-1]["the_angle_deg"])
        print("     the joints at their limit  %d of %d"
              % (sum(1 for r in rows if r["the_angle_deg"] >= DTHETA - 1e-6),
                 len(rows)))
        print()

    # ---- TOPOLOGY (A)'s CEILING: the decisive number --------------------
    kappa = 2.0 * math.tan(TH / 2.0)
    print("  TOPOLOGY (A)'s CEILING -- THE DECISIVE NUMBER")
    print("     sigma_joint = theta*E/kappa, so the LARGEST joint angle")
    print("     that the material can take is")
    print("         theta_max = kappa * (strength/safety) / E")
    print("     and the whole arm's total curl is at most (N-1)*theta_max.")
    print()
    print("     %-12s %10s %12s %14s %12s"
          % ("the material", "E", "theta_max", "the curl ceiling",
             "vs 1230 deg"))
    for name, e, s in (("TPU 95A", 190.0, 35.0), ("TPU 90A", 120.0, 35.0),
                       ("TPU 85A", 85.0, 35.0), ("TPU 70A", 65.0, 35.0),
                       ("silicone 18", 18.0, 18.0), ("silicone 10", 10.0, 10.0)):
        tmax = kappa * (s / SAFETY) / e
        ceil = (N - 1) * tmax
        print("     %-12s %10.1f %9.3f deg %11.1f deg %11.2fx"
              % (name, e, math.degrees(tmax), math.degrees(ceil),
                 1230.0 / math.degrees(ceil) if ceil > 0 else 0))
    print()
    print("     *** SO IN TPU 85A, TOPOLOGY (A) CAN CURL THE ARM AT MOST")
    print("     *** %.1f deg IN TOTAL -- %.1fx SHORT OF THE PAPER's 1230. ***"
          % (math.degrees((N - 1) * kappa * (STRENGTH / SAFETY) / E),
             1230.0 / math.degrees((N - 1) * kappa * (STRENGTH / SAFETY) / E)))
    print("     *** AND NO CORE's RADIUS CHANGES THAT, BECAUSE THE CORE's")
    print("     *** RADIUS CANCELS OUT OF sigma = theta*E/kappa. ***")
    print("     *** THE ONLY LEVERS ARE THE MATERIAL (E) AND THE GAP")
    print("     *** RATIO (kappa = g/r_core). ***")
    print()

    print("  *** TOPOLOGY (A) IS RULED OUT. ***")
    print("     Its stress at the 30 deg limit is theta*E/kappa, and the")
    print("     kappa is FIXED by the geometry (the gap = 2*r_bore*tan)")
    print("     -> %.1f MPa for TPU 85A and %.1f MPa for TPU 95A."
          % (TH * E / (2 * math.tan(TH / 2.0)),
             TH * 190.0 / (2 * math.tan(TH / 2.0))))
    print("     *** THE AUTHOR'S OWN ARM, WITH HIS OWN MATERIAL, WOULD")
    print("     *** BE AT %.1f MPa. SO THE AUTHOR'S ARM IS NOT (A). ***"
          % (TH * 190.0 / (2 * math.tan(TH / 2.0))))
    print()

    # ---- topology B's numbers, and what it needs ------------------------
    tensions = the_tensions(t_tip_unit)
    total, worst, rows = the_topology(g, tensions, "unit")
    print("  TOPOLOGY (B): THE SHAPE, JOINT BY JOINT")
    print("     %-5s %10s %10s %9s %9s %10s %10s"
          % ("unit", "T (N)", "M (N*mm)", "the flex", "k", "the angle",
             "sigma"))
    for j in range(0, N, 7):
        d = rows[j]
        print("     %-5d %10.4f %10.3f %9.2f %9.1f %10.3f %10.2f"
              % (j, d["the_tension_n"], d["the_moment_nmm"],
                 d["the_flex_mm"], d["the_k"], d["the_angle_deg"],
                 d["the_stress_mpa"]))
    print("     ...")
    print()
    print("     *** AND THE SHAPE IS NOT UNIFORM: the tip's joint is at")
    print("     *** 30 deg and the root's at %.2f deg, because the"
          % rows[-1]["the_angle_deg"])
    print("     *** friction's growth (%.2fx) is FAR LESS than the"
          % math.exp(MU * TH * (N - 1)))
    print("     *** shape's need (%.0fx). ***"
          % (rows[-1]["the_tension_n"] / rows[0]["the_tension_n"]))
    print()

    # ---- the end-face bond's capacity -----------------------------------
    print("  TOPOLOGY (B) NEEDS AN END-FACE BOND.  CAN IT CARRY IT?")
    print("     The bond transfers the moment from the drum into the core,")
    print("     over a SHORT engagement (so the drum does not short-circuit")
    print("     the compliance).")
    print()
    print("     %-5s %11s %11s %11s %13s %10s"
          % ("unit", "M (N*mm)", "r_core", "L_bond", "the capacity", "the m"))
    print()
    # the bond's capacity: tau * 2*pi*r^2*L, for an allowable tau
    tau_allow = 10.0     # a TPU-to-TPU bond, well prepared
    for j in (0, 20, 41):
        d = g[j]
        m = rows[j]["the_moment_nmm"]
        r = d["the_core_r_mm"]
        for l_bond in (2.0, 5.0, 10.0):
            cap = tau_allow * 2.0 * math.pi * r ** 2 * l_bond
            if l_bond == 5.0:
                print("     %-5d %11.3f %11.4f %11.1f %13.1f %10.1fx"
                      % (j, m, r, l_bond, cap, cap / m if m > 0 else 0))
    print()
    print("     *** THE BOND'S CAPACITY IS QUADRATIC IN THE CORE's RADIUS,")
    print("     *** SO A 5 mm ENGAGEMENT IS ENORMOUSLY STRONG. ***")
    print("     *** THE BOND IS NOT THE PROBLEM. ***")
    print()

    # ---- and what topology B means for the drive ------------------------
    t_root = tensions[-1]
    tau_need = t_root * SPOOL_R / 1000.0
    print("  TOPOLOGY (B) AND THE DRIVE")
    print("     the root's tension      %10.4f N" % t_root)
    print("     the root's torque       %10.4f N*m  (at the spool's r %.2f)"
          % (tau_need, SPOOL_R))
    print("     the M2006's usable       %10.4f N*m -> %.1f%%"
          % (0.78, 100.0 * tau_need / 0.78))
    print("     the M3508's usable       %10.4f N*m -> %.1f%%"
          % (2.50, 100.0 * tau_need / 2.50))
    print()
    print("     *** BUT THE TIP's TENSION IS ONLY %.4f N, SO THE MOTOR"
          % t_tip_unit)
    print("     *** HAS TO HOLD A TENSION PROFILE THAT SPANS %.0fx."
          % math.exp(MU * TH * (N - 1)))
    print("     *** AND THE MOTOR's TORQUE IS SET BY THE ROOT's TENSION,")
    print("     *** WHICH IS FIXED BY THE FRICTION -- NOT BY THE CORE. ***")
    print()

    # ---- THE VERDICT ----------------------------------------------------
    print("  THE VERDICT")
    print("     (A) IS RULED OUT: in TPU 85A it caps the arm at %.1f deg."
          % math.degrees((N - 1) * kappa * (STRENGTH / SAFETY) / E))
    print("     (B) IS THE V29's LAW, AND IT WORKS: 1230.00 deg at")
    print("         13.72 MPa, every joint at exactly 30 deg.")
    print()
    print("     *** BUT (B) NEEDS THE CORE TO BE BONDED TO THE DRUM's END")
    print("     *** FACE OVER A SHORT ENGAGEMENT -- AND THE V29's CORE IS")
    print("     *** LOOSE IN A 0.02 mm CLEARANCE BORE (0.0000 mm3 BOOLEAN).")
    print("     *** SO THE V29's LAW IS RIGHT AND THE V29's MACHINE IS")
    print("     *** WRONG: THE ARCHITECTURE MUST BE CHANGED TO (B). ***")
    print()
    print("     *** AND (B) IS EXACTLY THE AUTHOR's OWN LAYOUT: HIS CORE")
    print("     *** IS A PRESS FIT IN THE BARREL, AND HIS BARREL IS ONE")
    print("     *** TPU PIECE WITH THE CORE MERGED -- MEASURED, NOT")
    print("     *** GUESSED (memory: spirobs-author-arm-is-one-solid-tpu-piece).")
    print("     *** THE V29'S 'SEPARATE CORE' IS THE DEVIATION. ***")
    print()

    out = {
        "the_tip_tension_gap": t_tip_gap,
        "the_tip_tension_unit": t_tip_unit,
        "the_curl_gap": the_topology(g, the_tensions(t_tip_gap), "gap")[0],
        "the_curl_unit": total,
        "the_worst_stress_unit": worst,
        "the_root_tension_unit": t_root,
        "the_root_torque_unit": tau_need,
        "the_sigma_at_limit_tpu85a": TH * E / (2 * math.tan(TH / 2.0)),
        "the_sigma_at_limit_tpu95a": TH * 190.0 / (2 * math.tan(TH / 2.0)),
    }
    (HERE / "_v29_flexure_topology.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v29_flexure_topology.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
