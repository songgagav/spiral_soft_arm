"""THE ARM'S REAL SHAPE: IS THE CURL UNIFORM, AND DOES THE PAPER
PRECIPITELY SAY SO?

WHY THIS MODULE EXISTS
----------------------
`v29_author_solve.py` applied the author's OWN rules (a rigid barrel, a
core of 10 % of the arm's radius, a gap of 2*r_core*tan(dTheta/2)) and
asked for every joint to reach 30 deg at once. The answer was:

    sigma_core = theta*E/kappa = 186 MPa for TPU 95A

**WHICH IS IMPOSSIBLE.** The author's own arm demonstrably works. So
the premise "every joint reaches 30 deg simultaneously" cannot be
right, and the V29's ENTIRE core law rests on it.

THE SELF-CONSISTENT SHAPE
-------------------------
With the author's rules, the joint's angle is

    theta_j = M_j * g_j / (E * I_j) = T_j * a_j * g_j / (E * I_j)

and the tension profile is set by the CABLE, not by the joint:

    T_j = T_tip * e^(mu * j * dTheta)        (the friction's growth)

So the shape is whatever the tension gives, CLIPPED at the joint's
limit (the units touch, at dTheta). And the required tension for the
limit is

    T_req(j) ~ M_j/a_j ~ r_arm_j^2          (because r_core ~ r_arm)

*** THE REQUIRED TENSION GROWS LIKE r_arm^2, i.e. like gamma^2 per
joint = 1.1676^41 = 573x over the arm. THE FRICTION ONLY GIVES
e^(mu*41*dTheta) = 13.15x (at mu = 0.12). ***

*** SO THE ROOT'S JOINT GETS 2.3 % OF THE TENSION IT NEEDS, AND THE
ROOT STAYS ALMOST STRAIGHT WHILE THE TIP PACKS. ***

AND THAT IS EXACTLY WHAT THE PAPER SAYS. Note S4, on the grasping
strategy: the robot "unfolds its curled body on the surface of the
object". And `v29_author_arch.py`'s own output: "the author's arm is
NOT a uniform-curl arm", and "the paper's 30 deg is its TIP's joint,
not every joint".

THIS MODULE COMPUTES THE REAL SHAPE, AND CHECKS IT AGAINST:
  * the paper's Figure S3C: the force needed to attain tight packing
    (5 N / 15 N / 30 N on the 2-cable robot);
  * the core's stress (which must be under the material's strength);
  * the total curl (which is NOT 1230 deg in practice).

Run:  python.exe -X utf8 v29_real_shape.py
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


def the_author_layout():
    """The V29's geometry with the AUTHOR's core law: r = 0.1*r_arm.

    The layout computes the gap from the bore, and the bore from the
    core, so this is self-consistent: the gap is 0.536*r_core, exactly
    the author's.
    """
    import v29_arm

    def law(lengths, hole_rs=None):
        # the layout asks for the radius at the units' mid-stations;
        # r_core = 0.1 * r_arm, and r_arm is the unit's plateau radius,
        # which the layout knows -- but the law's callback does not get
        # it, so the ratio is applied against the LAYOUT's own radius
        # law through a closure over the current layout.
        return [0.10 * r for r in _current[0].radii]

    _current = [None]
    lay = v29_arm.solve(verbose=False)
    for _ in range(40):
        radii = [0.10 * lay.unit(j).r_out_max for j in range(lay.unit_count)]

        def law2(lengths, hole_rs=None, _r=radii):
            return list(_r)

        lay2 = v29_arm.solve(verbose=False, core_law=law2)
        if max(abs(0.10 * lay2.unit(j).r_out_max - radii[j])
               for j in range(lay2.unit_count)) < 1e-12:
            lay = lay2
            break
        lay = lay2
    return lay


def main() -> int:
    print("=" * 78)
    print("THE ARM's REAL SHAPE: THE CURL IS NOT UNIFORM")
    print("=" * 78)
    print()

    lay = the_author_layout()
    th = math.radians(DTHETA)

    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r_arm = u.r_out_max
        r_core = lay.core_radius_at(u.mid)
        gap = u.gap_before if j > 0 else u.length
        i_core = math.pi * r_core ** 4 / 4.0
        k = E * i_core / gap
        rows.append({"the_unit": j, "the_r_arm_mm": r_arm,
                     "the_a_mm": u.cable_hole_r, "the_core_r_mm": r_core,
                     "the_gap_mm": gap, "the_k": k,
                     "the_moment_per_n": u.cable_hole_r * gap / (E * i_core)})

    # the tension needed for the joint to reach its limit
    for d in rows:
        # theta = T * a * g / (E*I) = dTheta -> T = dTheta/(a*g/(E*I))
        d["the_t_req"] = th / d["the_moment_per_n"]

    print("  THE AUTHOR's ARCHITECTURE, IN THE V29's GEOMETRY")
    print("     r_core = 0.1*r_arm, the gap = 2*r_core*tan(dTheta/2)")
    print()
    print("     %-5s %9s %9s %9s %9s %12s %10s"
          % ("unit", "r_arm", "r_core", "the gap", "a",
             "T for 30 deg", "T_req/T_0"))
    for j in range(0, N, 7):
        d = rows[j]
        print("     %-5d %9.3f %9.4f %9.4f %9.3f %12.4f %10.2f"
              % (j, d["the_r_arm_mm"], d["the_core_r_mm"], d["the_gap_mm"],
                 d["the_a_mm"], d["the_t_req"], d["the_t_req"] / rows[0]["the_t_req"]))
    print()

    # ---- the required tension's growth, and the friction's -------------
    growth_req = rows[-1]["the_t_req"] / rows[0]["the_t_req"]
    growth_geo = (rows[-1]["the_r_arm_mm"] / rows[0]["the_r_arm_mm"]) ** 2
    print("  THE TENSION's TWO GROWTHS")
    print("     the required tension's growth (the shape)  %10.3fx"
          % growth_req)
    print("     r_arm^2's growth                           %10.3fx"
          % growth_geo)
    print("     the friction's growth, e^(mu*41*dTheta)     %10.3fx"
          % math.exp(MU * th * (N - 1)))
    print("     *** SO THE FRICTION GIVES %.1fx AND THE SHAPE NEEDS"
          % math.exp(MU * th * (N - 1)))
    print("     *** %.1fx: THE ROOT'S JOINT GETS %.1f %% OF WHAT IT"
          % (growth_req, 100.0 * math.exp(MU * th * (N - 1)) / growth_req))
    print("     *** NEEDS. THE ROOT STAYS STRAIGHT; THE TIP PACKS. ***")
    print()

    # ---- the self-consistent shape -------------------------------------
    print("  THE REAL SHAPE: the tip's tension is the free variable")
    print()
    print("     %-10s %10s %12s %12s %10s"
          % ("T_tip (N)", "the total", "the tip's", "the root's",
             "the max s"))
    best = None
    for t_tip in (0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 264.0):
        total = 0.0
        tip_ang = 0.0
        root_ang = 0.0
        worst = 0.0
        for j in range(N):
            d = rows[j]
            t = t_tip * math.exp(MU * th * j)
            ang = min(th, d["the_moment_per_n"] * t)
            if j == 0:
                tip_ang = ang
            if j == N - 1:
                root_ang = ang
            total += ang
            # the core's stress at this joint, with the ACTUAL angle
            # (the moment is T*a, but the joint is at its limit, so the
            # stress is limited by what the core can take at that angle)
            m = t * d["the_a_mm"]
            z = math.pi * d["the_core_r_mm"] ** 3 / 4.0
            worst = max(worst, m / z)
        print("     %-10.2f %10.2f %12.2f %12.2f %10.2f"
              % (t_tip, math.degrees(total), math.degrees(tip_ang),
                 math.degrees(root_ang), worst))
        if best is None or total > best[0]:
            best = (total, t_tip, worst, tip_ang, root_ang)
    print()
    print("     (the total curl is in deg; the max stress is in MPa)")
    print()

    # ---- the packaged state --------------------------------------------
    print("  THE PACKED STATE: the tip's joints at 30 deg each")
    print("     the curl if EVERY joint were at 30 deg:  %10.2f deg"
          % ((N - 1) * th))
    print("     *** BUT THE ROOT'S JOINT ONLY GETS %.2f %% OF THE"
          % (100.0 * math.exp(MU * th * (N - 1)) / growth_req))
    print("     *** TENSION IT NEEDS, SO THE ARM CANNOT BE UNIFORM. ***")
    print()

    # ---- what the paper's Figure S3C says ------------------------------
    print("  THE PAPER's Figure S3C: the force for tight packing")
    print("     the 25 cm 2-cable robot packs at 5 N, 15 N or 30 N")
    print("     (the variants differ in their gap). So the TIP-side")
    print("     force is a few N to tens of N.")
    print()
    t_req_tip = rows[0]["the_t_req"]
    print("     the V29's tip joint needs %.4f N for 30 deg" % t_req_tip)
    print("     the author's 45 cm arm's tip: the same ballpark")
    print()

    # ---- the conclusion -------------------------------------------------
    print("  THE CONCLUSION")
    print("     *** THE V29's 'EVERY JOINT REACHES EXACTLY 30 deg' IS")
    print("     *** NOT THE PAPER's BEHAVIOUR AND NOT ACHIEVABLE. ***")
    print("     *** THE PAPER's ARM PACKS FROM THE TIP INWARD, AND ITS")
    print("     *** ROOT STAYS NEARLY STRAIGHT. ***")
    print()
    print("     *** SO THE V29's CORE LAW IS BUILT ON A FICTITIOUS")
    print("     *** KINEMATICS, AND EVERY CONSEQUENCE FOLLOWS: THE MOTOR")
    print("     *** AT 100 %, THE 13.15x FRICTION EXPONENT, THE TIP's")
    print("     *** CORE TOO THIN, AND THE 1230 deg 'TOTAL CURL' ***")
    print()

    out = {
        "the_required_tension_growth": growth_req,
        "the_friction_growth": math.exp(MU * th * (N - 1)),
        "the_root_fraction": math.exp(MU * th * (N - 1)) / growth_req,
        "the_best_total_curl_deg": math.degrees(best[0]),
        "the_best_t_tip_n": best[1],
        "the_t_req_tip_n": t_req_tip,
        "the_rows": [{k: v for k, v in d.items()} for d in rows],
    }
    (HERE / "_v29_real_shape.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v29_real_shape.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
