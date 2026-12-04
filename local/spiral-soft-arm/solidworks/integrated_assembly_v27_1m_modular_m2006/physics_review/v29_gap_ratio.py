"""THE GAP RATIO: THE LEVER THAT MAKES THE PAPER'S SHAPE FIT TPU.

THE DESIGN RELATION
--------------------
The arm bends in the GAP between units, where only the bare core is
present. So the joint's stiffness and the core's stress are:

    theta_j = M_j * g / (E * I_core)          I_core = pi*r^4/4
    sigma_j = 4*M_j / (pi*r^3)                (the outer fibre)

Eliminate M_j:

    sigma_j = theta_j * E * r / g

**AND THE GAP IS PROPORTIONAL TO THE CORE** (g = kappa*r_core, where
kappa is the gap ratio -- the author's minimum is 0.536, the joint
clearance 2*r_bore*tan(dTheta/2)), so:

    *** sigma_j = theta_j * E / kappa ***

*** THE CORE's STRESS AT THE JOINT DEPENDS ON NOTHING BUT THE
MATERIAL, THE JOINT's ANGLE, AND THE GAP RATIO. ***

The load, the arm's length, the moment arm, the motor -- none of them
appear. That is the design relation, and it is why this is the right
lever: **it is the only free parameter left.**

WHAT IT SAYS
------------
For TPU 85A (E = 85 MPa) and theta = 30 deg, with a safety factor of 2
against the 35 MPa strength:

    kappa_min = E * theta / (35/2) = 85 * 0.5236 / 17.5 = 2.544

**THE GAP MUST BE 2.544 TIMES THE CORE's RADIUS.** The author's
minimum is 0.536, so the gap must be **4.75x larger** than the
"just-not-touching" clearance.

That is a big change, and it has a cost: the gaps become the dominant
part of the arm's length, the exposed core is long, and the arm's
curl radius grows. This script computes the whole thing.

THE THREE LEVERS, COMPARED
--------------------------
1. THE GAP RATIO (kappa). *** ONLY THIS ONE WORKS FOR TPU. ***
   Cost: a longer arm, a bigger curl radius, longer cables.
2. A SOFTER CORE MATERIAL. E = 10 MPa gives sigma = 5.2 MPa.
   Cost: a second material and a second print (or a silicone insert).
3. FLEXIBLE UNITS. The flexure goes back to L_UNIT.
   Cost: the drums stop being rigid barrels -- a wholly different
   architecture, and NOT the author's.

Run:  python.exe -X utf8 v29_gap_ratio.py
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
MU = 0.12
TAU = 0.78
SPOOL_R = 15.25
DTHETA = 30.0
N = 42
TIP_DIA = 5.0
BASE_DIA = 120.0
LENGTH = 1000.0
#: the joint's clearance, as a ratio of the bore's radius
KAPPA_MIN = 2.0 * math.tan(math.radians(DTHETA) / 2.0)


def the_tensions(n, tau):
    dth = math.radians(DTHETA)
    growth = math.exp(MU * dth * (n - 1))
    t_tip = tau / (SPOOL_R / 1000.0) / growth
    return [t_tip * math.exp(MU * dth * j) for j in range(n)], t_tip, growth


def the_core_radius(moment, kappa, e=E):
    """The core's radius for a 30 deg joint, with the gap = kappa*r.

    theta = M*g/(E*I), I = pi*r^4/4, and g = kappa*r, so

        theta = M*kappa*r/(E*pi*r^4/4) = 4*M*kappa/(E*pi*r^3)

    and therefore

        *** r^3 = 4*M*kappa/(pi*E*theta) ***

    and the stress at the outer fibre is

        sigma = M/(pi*r^3/4) = 4*M/(pi*r^3)
              = theta*E/kappa        <-- THE DESIGN RELATION
    """
    th = math.radians(DTHETA)
    return (4.0 * moment * kappa / (math.pi * e * th)) ** (1.0 / 3.0)


def main() -> int:
    print("=" * 78)
    print("THE GAP RATIO: THE DESIGN RELATION")
    print("=" * 78)
    print()

    tensions, t_tip, growth = the_tensions(N, TAU)

    print("  THE RELATION")
    print("     sigma_joint = theta * E / kappa")
    print()
    print("     %-28s %12s %12s %12s"
          % ("the material", "E (MPa)", "kappa for 35/2", "the ratio"))
    for name, e, s in (("TPU 95A", 190.0, 35.0), ("TPU 90A", 120.0, 35.0),
                       ("TPU 85A", 85.0, 35.0), ("TPU 70A", 65.0, 35.0),
                       ("silicone", 10.0, 10.0), ("silicone", 5.0, 10.0)):
        k = e * math.radians(DTHETA) / (s / SAFETY)
        print("     %-28s %12.1f %12.3f %12.1fx"
              % (name, e, k, k / KAPPA_MIN))
    print()
    print("     (the author's minimum kappa = %.4f, the joint clearance"
          % KAPPA_MIN)
    print("      2*r_bore*tan(dTheta/2); and the author TUNES IT -- the")
    print("      paper's SR-/SR+ variants are 'decreasing/increasing the")
    print("      GAPS by 10 degrees'.)")
    print()

    kappa = E * math.radians(DTHETA) / (STRENGTH / SAFETY)
    print("  THE SOLVE, with kappa = %.4f (TPU 85A, safety %.0f)"
          % (kappa, SAFETY))
    print()

    # the moments: the V29's model, M_j = T_j * a_j
    # the arm's radius at each unit, and the cable's radius
    # (the V29's own geometry, from v29_arm)
    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)
    arms = [lay.unit(j).r_out_max for j in range(N)]
    holes = [lay.unit(j).cable_hole_r for j in range(N)]

    print("     %-5s %9s %9s %9s %9s %10s %10s %9s"
          % ("unit", "T (N)", "a (mm)", "M (N*mm)", "r_core",
             "the gap", "sigma", "the angle"))
    rows = []
    total_curl = 0.0
    worst = 0.0
    for j in range(N):
        m = tensions[j] * holes[j]
        r = the_core_radius(m, kappa)
        g = kappa * r
        # the check: with this r and g, does the joint reach 30 deg?
        i_core = math.pi * r ** 4 / 4.0
        k_j = E * i_core / g
        ang = math.degrees(m / k_j)
        sig = 4.0 * m / (math.pi * r ** 3)
        total_curl += ang
        worst = max(worst, sig)
        rows.append({"the_unit": j, "the_tension_n": tensions[j],
                     "the_moment_nmm": m, "the_core_r_mm": r,
                     "the_gap_mm": g, "the_stress_mpa": sig,
                     "the_angle_deg": ang, "the_stiffness": k_j})
    for j in range(0, N, 7):
        d = rows[j]
        print("     %-5d %9.3f %9.3f %9.1f %9.4f %10.4f %10.2f %9.3f"
              % (j, d["the_tension_n"], holes[j], d["the_moment_nmm"],
                 d["the_core_r_mm"], d["the_gap_mm"], d["the_stress_mpa"],
                 d["the_angle_deg"]))
    print("     ...")
    print()
    print("     the total curl        %10.2f deg  (the paper's 1230.00)"
          % total_curl)
    print("     the worst stress      %10.2f MPa  (margin %.2fx vs %.0f,"
          % (worst, STRENGTH / worst if worst > 0 else 0, STRENGTH))
    print("                            safety %.0f)" % SAFETY)
    print("     the tip's core r      %10.4f mm" % rows[0]["the_core_r_mm"])
    print("     the root's core r     %10.4f mm" % rows[-1]["the_core_r_mm"])
    print("     the total gap         %10.2f mm  (the author's ratio:"
          % sum(r["the_gap_mm"] for r in rows))
    print("                            %.2f mm, %.0f %% of the arm)"
          % (sum(r["the_gap_mm"] for r in rows) * KAPPA_MIN / kappa,
             100.0 * sum(r["the_gap_mm"] for r in rows)
             / (LENGTH + sum(r["the_gap_mm"] for r in rows))))
    print()

    # ---- the arm's new length and the tip/root ------------------------
    mat_len = sum(lay.unit(j).length for j in range(N))
    new_len = mat_len + sum(r["the_gap_mm"] for r in rows)
    print("  THE ARM's NEW GEOMETRY")
    print("     the material's length  %10.2f mm  (unchanged)" % mat_len)
    print("     the total gap          %10.2f mm  (the author's ratio:"
          % sum(r["the_gap_mm"] for r in rows))
    print("                            %.2f mm)" % (72.586))
    print("     THE ARM's LENGTH       %10.2f mm  (the paper's 1000.00)"
          % new_len)
    print("     -> the arm must either grow by %.2f mm, or the units"
          % (new_len - LENGTH))
    print("        must be %.1f %% shorter to keep the 1000 mm."
          % (100.0 * (LENGTH - mat_len) / mat_len))
    print()

    # ---- the tip's core: is it printable? ------------------------------
    r_tip = rows[0]["the_core_r_mm"]
    print("  PRINTABILITY OF THE TIP's CORE")
    print("     the tip's core r        %8.4f mm  (the diameter %.3f mm)"
          % (r_tip, 2 * r_tip))
    print("     the author's tip core r %8.4f mm" % 0.2586)
    print("     with a 0.4 mm nozzle: %.1f passes across"
          % (2 * r_tip / 0.4))
    print()

    # ---- the curl radius and the packing ------------------------------
    print("  THE PACKED STATE: does it still fit in a log spiral?")
    # the radius of the curl at the root: the arc from the joint
    # radius: r_curl = g/theta (the bend radius of a joint at angle theta)
    r_curl_root = rows[-1]["the_gap_mm"] / math.radians(DTHETA)
    r_curl_tip = rows[0]["the_gap_mm"] / math.radians(DTHETA)
    print("     the joint's bend radius: the tip %.2f mm, the root %.2f mm"
          % (r_curl_tip, r_curl_root))
    print("     (the author's, with kappa = %.4f: the tip %.2f mm, the root"
          " %.2f mm)"
          % (KAPPA_MIN, 0.1553 / math.radians(DTHETA),
             3.1618 / math.radians(DTHETA)))
    print("     -> the curl is %.1fx looser at the root." %
          (r_curl_root / (3.1618 / math.radians(DTHETA))))
    print()

    # ---- the drive: does the motor still work? -------------------------
    print("  THE DRIVE: the same law, the same motor, the same tension")
    print("     the root's tension      %10.3f N  (unchanged: %.3f N)"
          % (tensions[-1], tensions[-1]))
    print("     the root's torque       %10.4f N*m (the motor's %.2f)"
          % (tensions[-1] * holes[-1] / 1000.0, TAU))
    print("     -> THE MOTOR'S LOAD IS UNCHANGED, because the tension")
    print("        profile is set by the MOTOR and the friction, not by")
    print("        the core. The core only sets HOW MUCH that tension")
    print("        bends the arm.")
    print()

    # ---- the sweep over the safety factor and the material -------------
    print("  THE SWEEP: kappa against the material")
    print("     %-14s %8s %10s %12s %12s"
          % ("the material", "E", "kappa", "the gap sum", "the length"))
    for name, e, s in (("TPU 95A", 190.0, 35.0), ("TPU 90A", 120.0, 35.0),
                       ("TPU 85A", 85.0, 35.0), ("TPU 70A", 65.0, 35.0),
                       ("silicone 10", 10.0, 10.0)):
        k = e * math.radians(DTHETA) / (s / SAFETY)
        tot = 0.0
        for j in range(N):
            m = tensions[j] * holes[j]
            r = the_core_radius(m, k, e)
            tot += k * r
        print("     %-14s %8.1f %10.3f %12.1f %12.1f"
              % (name, e, k, tot, mat_len + tot))
    print()
    print("     *** THE SOFTER THE MATERIAL, THE SMALLER THE GAP AND")
    print("     *** THE SHORTER THE ARM. AND TPU 85A'S GAP SUM IS")
    print("     *** %.0f mm -- %.0f %% OF THE ARM IS BARE CORE. ***"
          % (sum(kappa * the_core_radius(tensions[j] * holes[j], kappa)
                 for j in range(N)),
             100.0 * sum(kappa * the_core_radius(tensions[j] * holes[j],
                                                 kappa)
                         for j in range(N))
             / (mat_len + sum(kappa * the_core_radius(tensions[j] * holes[j],
                                                       kappa)
                               for j in range(N)))))
    print()

    out = {
        "the_relation": "sigma_joint = theta * E / kappa",
        "the_kappa_min_the_author": KAPPA_MIN,
        "the_kappa_for_tpu85a": kappa,
        "the_total_curl_deg": total_curl,
        "the_worst_stress_mpa": worst,
        "the_tip_core_r_mm": rows[0]["the_core_r_mm"],
        "the_root_core_r_mm": rows[-1]["the_core_r_mm"],
        "the_total_gap_mm": sum(r["the_gap_mm"] for r in rows),
        "the_new_arm_length_mm": new_len,
        "the_material_length_mm": mat_len,
        "the_rows": rows,
    }
    (HERE / "_v29_gap_ratio.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v29_gap_ratio.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
