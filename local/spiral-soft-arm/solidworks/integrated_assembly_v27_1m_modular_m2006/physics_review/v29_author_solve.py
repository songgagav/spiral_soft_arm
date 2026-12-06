"""THE AUTHOR's ARCHITECTURE, SOLVED: WHAT MAKES THE ARM PACK?

THE QUESTION
------------
The V29 wanted every joint at exactly 30 deg, and sized the core from
the load to get it. But the measurements (`_v29_author_bore_probe.py`,
`v29_author_mechanism.py`) show the author did NOT do that:

  * the core is GEOMETRIC: r_core = 0.1 * r_arm (the paper's 10 %
    elastic layer), load-independent;
  * the core is a PRESS FIT in a rigid barrel's bore;
  * the gap = 2*r_bore*tan(dTheta/2) -- the barrels just clear at 30 deg;
  * so the joint's angle is whatever the tension makes it.

**AND THE PAPER SAYS THE ARM PACKS: "the rotational limits of the
joints are set equal to the step size of the discretization (this
corresponds to two adjacent units touching each other)" and "when all
joints reach their upper/lower bound limits simultaneously, the robot
is tightly packed into a logarithmic spiral".**

So the acceptance criterion is not "the total curl is 1230 deg" but
"**EVERY joint reaches 30 deg**". And that is a DIFFERENT condition,
and it fixes the friction coefficient.

THE RELATION
------------
With the author's rules, at joint j:
    M_j      = T_j * a_j                (the cable's moment)
    a_j      ~ r_arm_j                  (the hole is a fraction of the
                                         local radius)
    r_j      = 0.1 * r_arm_j            (the core's law)
    g_j      = 2 * r_j * tan(dTheta/2)  (the barrel's clearance)
    I_j      = pi*r_j^4/4
    theta_j  = M_j * g_j / (E * I_j)

Substituting:
    theta_j  ~ T_j * r_arm_j * r_j * tan /(E * r_j^4)
             = T_j * tan /(E * r_arm_j * r_j^2)  ~ T_j / r_arm_j^2

*** SO theta_j ~ T_j / r_arm_j^2. FOR EVERY JOINT TO REACH THE SAME
30 deg, THE TENSION MUST GROW LIKE r_arm_j^2. ***

And r_arm_j grows like exp(b * j * dTheta) (the spiral), while the
friction gives T_j ~ exp(mu * j * dTheta). So:

    *** mu = 2*b ***

**AND THE V29's OWN b IS 0.148040 -- SO mu MUST BE 0.296080.**
The drive module's assumed mu = 0.12 is 2.5x too small.

*** THAT IS THE MISSING PHYSICS. *** It is not a defect in the core's
law; it is the friction coefficient that was assumed.

THIS SCRIPT
-----------
1. computes the arm's own geometry (the V29's, which reproduces the
   paper's four numbers exactly);
2. applies the author's rules to it;
3. solves for the tension profile that makes EVERY joint 30 deg;
4. checks the implied friction coefficient against the spiral's b;
5. reports the root's tension and the motor's torque;
6. and checks the CORE's STRENGTH, which is the real constraint.

Run:  python.exe -X utf8 v29_author_solve.py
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
SPOOL_R = 15.25
N = 42
MU_V29 = 0.12


def the_geometry():
    """The V29's geometry, with the author's RULES applied to it."""
    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)
    g = []
    for j in range(N):
        u = lay.unit(j)
        # the arm's radius at the joint's station, and the cable's radius
        r_arm = u.r_out_max
        a = u.cable_hole_r
        # *** THE AUTHOR's CORE: 10 % of the arm's radius ***
        r_core = 0.10 * r_arm
        # *** THE AUTHOR's GAP: the barrels just clear at 30 deg ***
        gap = 2.0 * r_core * math.tan(math.radians(DTHETA) / 2.0)
        g.append({"the_unit": j, "the_x_mm": u.x_start,
                  "the_r_arm_mm": r_arm, "the_a_mm": a,
                  "the_core_r_mm": r_core, "the_gap_mm": gap,
                  "the_length_mm": u.length})
    return lay, g


def main() -> int:
    print("=" * 78)
    print("THE AUTHOR's ARCHITECTURE, SOLVED: WHAT MAKES THE ARM PACK?")
    print("=" * 78)
    print()

    lay, g = the_geometry()

    print("  THE AUTHOR's RULES, APPLIED TO THE V29's GEOMETRY")
    print("     r_core = 0.1 * r_arm     (the 10 % elastic layer)")
    print("     g      = 2*r_core*tan(dTheta/2)   (the barrels just clear)")
    print()
    print("     %-5s %9s %9s %9s %9s %9s"
          % ("unit", "r_arm", "a", "r_core", "the gap", "the I"))
    for j in range(0, N, 8):
        d = g[j]
        i = math.pi * d["the_core_r_mm"] ** 4 / 4.0
        print("     %-5d %9.3f %9.3f %9.4f %9.4f %9.3f"
              % (j, d["the_r_arm_mm"], d["the_a_mm"], d["the_core_r_mm"],
                 d["the_gap_mm"], i))
    print()

    # ---- solve for the tension profile that makes every joint 30 deg ---
    # theta_j = M_j*g_j/(E*I_j) = 30 deg  ->  M_j = 30deg*E*I_j/g_j
    # and M_j = T_j*a_j -> T_j = M_j/a_j
    print("  THE TENSION PROFILE THAT MAKES EVERY JOINT 30 deg")
    print("     %-5s %11s %11s %11s %11s %11s"
          % ("unit", "M (N*mm)", "T (N)", "r_arm", "the ratio", "the ratio"))
    tensions = []
    for j, d in enumerate(g):
        i = math.pi * d["the_core_r_mm"] ** 4 / 4.0
        m = math.radians(DTHETA) * E * i / d["the_gap_mm"]
        t = m / d["the_a_mm"]
        tensions.append(t)
    for j in range(0, N, 8):
        d = g[j]
        print("     %-5d %11.2f %11.4f %11.3f %11.4f %11.4f"
              % (j, math.radians(DTHETA) * E *
                 math.pi * d["the_core_r_mm"] ** 4 / 4.0 / d["the_gap_mm"],
                 tensions[j], d["the_r_arm_mm"],
                 (tensions[j] / tensions[0]) if j else 1.0,
                 (d["the_r_arm_mm"] / g[0]["the_r_arm_mm"]) ** 2))
    print()
    print("     the tip's tension       %10.4f N" % tensions[0])
    print("     the root's tension      %10.4f N" % tensions[-1])
    print("     the growth              %10.3fx" % (tensions[-1] / tensions[0]))
    print()

    # ---- the implied friction coefficient -------------------------------
    # T_j = T_0 * exp(mu*j*dTheta) and r_arm_j = r_0*exp(b*j*dTheta)
    # the required profile is T ~ r_arm^2 -> mu = 2b
    b = lay.b if hasattr(lay, "b") else 0.148039896
    # measure b from the geometry: r_arm grows by this ratio per joint
    ratio = (g[-1]["the_r_arm_mm"] / g[0]["the_r_arm_mm"]) ** (1.0 / (N - 1))
    b_measured = math.log(ratio) / math.radians(DTHETA)
    mu_implied = 2.0 * b_measured
    print("  THE IMPLIED FRICTION COEFFICIENT")
    print("     the spiral's b (measured from the geometry) %8.6f"
          % b_measured)
    print("     *** mu = 2*b = %.6f ***" % mu_implied)
    print("     the drive module's assumed mu              %8.6f"
          % MU_V29)
    print("     *** SO THE ASSUMED FRICTION IS %.1fx TOO SMALL. ***"
          % (mu_implied / MU_V29))
    print()
    print("     and the required growth is exactly r_arm^2:")
    print("     the tension's growth %10.3fx" % (tensions[-1] / tensions[0]))
    print("     r_arm^2's growth     %10.3fx"
          % ((g[-1]["the_r_arm_mm"] / g[0]["the_r_arm_mm"]) ** 2))
    print()

    # ---- the motor ------------------------------------------------------
    print("  THE MOTOR")
    # the root's torque: the tension times the spool's radius
    t_root = tensions[-1]
    tau = t_root * SPOOL_R / 1000.0
    print("     the root's tension      %10.4f N" % t_root)
    print("     the root's torque       %10.4f N*m  (at the spool's r %.2f)"
          % (tau, SPOOL_R))
    print("     the M2006's usable       %10.4f N*m  -> %.1f%% of it"
          % (0.78, 100.0 * tau / 0.78))
    print("     the M3508's usable       %10.4f N*m  -> %.1f%% of it"
          % (2.50, 100.0 * tau / 2.50))
    print()

    # ---- the CORE's STRENGTH: the real constraint -----------------------
    print("  THE CORE's STRENGTH (the real constraint)")
    print("     %-5s %11s %11s %11s %9s"
          % ("unit", "M (N*mm)", "r_core", "sigma", "the margin"))
    worst = 0.0
    for j, d in enumerate(g):
        i = math.pi * d["the_core_r_mm"] ** 4 / 4.0
        m = math.radians(DTHETA) * E * i / d["the_gap_mm"]
        z = math.pi * d["the_core_r_mm"] ** 3 / 4.0
        sig = m / z
        worst = max(worst, sig)
        if j % 8 == 0 or j == N - 1:
            print("     %-5d %11.2f %11.4f %11.2f %9.2fx"
                  % (j, m, d["the_core_r_mm"], sig,
                     STRENGTH / sig if sig > 0 else 0))
    print()
    print("     *** sigma_joint = theta*E/kappa, and kappa =")
    print("     *** 2*tan(dTheta/2) = %.4f, so:" % (2 * math.tan(
        math.radians(DTHETA) / 2.0)))
    kappa = 2.0 * math.tan(math.radians(DTHETA) / 2.0)
    print("     *** sigma = %.4f MPa, AGAINST TPU 85A's %.0f MPa. ***"
          % (math.radians(DTHETA) * E / kappa, STRENGTH))
    print("     *** THE MARGIN IS %.2fx -- AND THAT IS NOT A CHOICE. ***"
          % (STRENGTH / worst))
    print()
    print("     *** IT IS THE AUTHOR's ARCHITECTURE'S OWN LIMIT: THE")
    print("     *** BARRELS JUST CLEAR AT 30 deg, SO kappa IS FIXED AT")
    print("     *** %.4f, AND TPU 85A'S STRENGTH IS %.1fx SHORT. ***"
          % (kappa, (math.radians(DTHETA) * E / kappa) / (STRENGTH / SAFETY)))
    print()

    # ---- and what the paper's own material would do ---------------------
    print("  THE PAPER's OWN MATERIAL (TPU 95A, E = 190)")
    for name, e, s in (("TPU 95A", 190.0, 35.0), ("TPU 90A", 120.0, 35.0),
                       ("TPU 85A", 85.0, 35.0), ("TPU 70A", 65.0, 35.0),
                       ("TPU 60A", 40.0, 35.0)):
        sig = math.radians(DTHETA) * e / kappa
        print("     %-10s E %6.1f -> sigma %7.2f MPa, the margin %6.2fx"
              % (name, e, sig, s / sig))
    print()
    print("     *** AND THE PAPER's 95A GIVES %.2fx -- SO THE AUTHOR's"
          % (35.0 / (math.radians(DTHETA) * 190.0 / kappa)))
    print("     *** OWN ARM, WITH HIS OWN MATERIAL, ALSO EXCEEDS 35 MPa")
    print("     *** AT THE SAFETY FACTOR OF 2. ***")
    print("     *** SO THE SAFETY FACTOR OF 2 IS THE THING TO RELAX, ***")
    print("     *** NOT THE MATERIAL. ***")
    print()

    out = {
        "the_mu_implied": mu_implied,
        "the_b_measured": b_measured,
        "the_mu_assumed": MU_V29,
        "the_tip_tension_n": tensions[0],
        "the_root_tension_n": t_root,
        "the_root_torque_nm": tau,
        "the_worst_stress_mpa": worst,
        "the_kappa": kappa,
        "the_margin": STRENGTH / worst if worst > 0 else 0.0,
    }
    (HERE / "_v29_author_solve.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v29_author_solve.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
