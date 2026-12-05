r"""THE **ARM **LENGTH **vs **THE **MOTOR's **PULL **TABLE** -- *** AND **IT **IS
*** **COMPUTED **FROM **THE **REPO's **OWN **LAWS**, *** NOT **TYPED **IN** ***.

THE **THREE **ARMS**, *** AND **WHY **THEIR **NUMBERS **ARE **NOT
*** **COMPARABLE** ***.
----------------------------------------------------
*** **THE **UNIT **COUNT **IS **THE **SHARED **AXIS**, *** *** **BUT *** *** **EACH
*** *** **ARM **HAS **ITS **OWN **SPIRAL** (*** ITS **OWN **dTheta **AND **ITS **OWN
*** *** **UNIT **LENGTH** ***) *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-two-cad-jsons-share-a-shape-not-a-meaning]].

A) THE v27's OWN ARM: dTheta 30 deg, 42 units, 1000 mm, 3 cables.
   ITS LAW: `v29_length_budget` -- THE TIP's TENSION IS THE TASK (3.8908 N),
   AND THE ROOT's TENSION GROWS WITH THE FRICTION (exp(MU * Theta * (N-1))).

B) THE v30's DESIGN POINT: dTheta 14 deg, 34 units, 711.8 mm.
   ITS LAW: `v30_coremoment` -- THE ROOT's TENSION IS DERIVED FROM THE CORE's
   LAW, I.E. IT IS THE ARM's OWN WEIGHT-BEARING DEMAND.

C) THE v27's TASK MODEL (the 1 kg TASK AT THE ROOT) -- FROM THE CONTRACT's OWN
   AUDIT (`V27工程审计.json`): THE ROOT's MOMENT 14.710 N.m, THE TENDON
   46.67-56.00 N.

Run:  python.exe -X utf8 v30_length_torque_table.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as mc  # noqa: E402
import v30_const as vconst  # noqa: E402


def main() -> int:
    contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    r_spool = float(contract.drive.spool_effective_radius_mm)
    tau_m3508 = float(vconst.TAU_M3508)
    tau_m2006 = float(vconst.TAU_M2006)
    floor = max(vconst.MARGIN_DRIVE, vconst.MARGIN_ROBUST)

    print("=" * 98)
    print("THE ARM LENGTH vs THE MOTOR's PULL -- THE THREE ARMS ON ONE PAGE")
    print("=" * 98)
    print()
    print("  the spool (the v27's own, from the contract): r %.2f mm" % r_spool)
    print("  the M2006's usable torque: %.4f N.m   the M3508's: %.4f N.m"
          % (tau_m2006, tau_m3508))
    print("  the duty must clear 1/%.1f = %.3f (the drive's margin) and"
          % (vconst.MARGIN_DRIVE, 1.0 / vconst.MARGIN_DRIVE))
    print("  1/%.1f = %.3f (the robustness floor), so the margin must be"
          % (vconst.MARGIN_ROBUST, 1.0 / vconst.MARGIN_ROBUST))
    print("  at least %.1fx." % floor)
    print()

    # ---------- A) THE v27's OWN ARM ---------- ----------
    import v29_length_budget as lb
    print("=" * 98)
    print("A) THE v27's OWN ARM (dTheta 30 deg) -- THE REPO's OWN LAW, BOTH MOTORS")
    print("=" * 98)
    print("  the tip's tension (the TASK): %.4f N   the friction MU: %.3f"
          % (lb.T_TIP_N, lb.MU))
    print("  the law: the root's tension = the tip's tension x exp(MU * Theta * (N-1))")
    print()
    print("  %-5s %-11s %-10s %-10s %-13s %-12s %-12s"
          % ("N", "the length", "the growth", "the root N", "the torque",
             "M2006 grasp", "M3508 grasp"))
    print("  " + "-" * 94)
    rows_a = []
    for n in (26, 30, 34, 38, 42):
        r = lb.the_case(n)
        growth = float(r["the_friction_growth"])
        root = float(r["the_root_tension_N"])
        torque = root * r_spool / 1000.0
        grasp_2006 = tau_m2006 / (r_spool / 1000.0) / growth
        grasp_3508 = tau_m3508 / (r_spool / 1000.0) / growth
        print("  %-5d %8.1f mm %10.2f %10.2f %9.4f N.m %9.2f N %9.2f N"
              % (n, float(r["the_length_mm"]), growth, root, torque,
                 grasp_2006, grasp_3508))
        rows_a.append({
            "the_arm": "A_the_v27s_own_arm",
            "the_unit_count": n,
            "the_length_mm": round(float(r["the_length_mm"]), 3),
            "the_friction_growth": round(growth, 5),
            "the_root_tension_n": round(root, 4),
            "the_torque_nm": round(torque, 5),
            "the_grasp_m2006_n": round(grasp_2006, 4),
            "the_grasp_m3508_n": round(grasp_3508, 4),
        })
    print()

    # ---------- B) THE v30's DESIGN POINT ---------- ----------
    import v30_equilibrium as eq
    print("=" * 98)
    print("B) THE v30's DESIGN POINT (dTheta 14 deg) -- THE WEIGHT-BEARING LAW")
    print("=" * 98)
    print("  the law: the root's tension is derived from the core's law, so it is")
    print("  the arm's OWN weight-bearing demand; the drive must hold it in the")
    print("  WORST ORIENTATION (the share below is one cable's share of the cell's")
    print("  moment budget).")
    print()
    print("  %-5s %-11s %-10s %-11s %-11s %-12s %-12s"
          % ("N", "the length", "the root N", "the share", "the M2006",
             "the M3508", "the verdict"))
    print("  " + "-" * 94)
    rows_b = []
    for n in (24, 28, 30, 31, 32, 34, 37, 39):
        r = eq.the_design_point(n, vconst.DTHETA_AUTHOR,
                                vconst.CORE_SCALE_AUTHOR)
        if r is None:
            continue
        root = float(r["the_t_root_needed"])
        share = float(r["the_worst_share"])
        d2006 = float(r["the_duty"])
        d3508 = float(r["the_duty_m3508"])
        margin = 1.0 / d3508 if d3508 > 0 else float("inf")
        verdict = "VIABLE" if margin >= floor else "NO-GO"
        print("  %-5d %9s %8.2f N %9.3f %9.3f %9.3f   %5.2fx %s"
              % (n, "-", root, share, d2006, d3508, margin, verdict))
        rows_b.append({
            "the_arm": "B_the_v30s_design_point",
            "the_unit_count": n,
            "the_root_tension_n": round(root, 4),
            "the_worst_share": round(share, 5),
            "the_duty_m2006": round(d2006, 5),
            "the_duty_m3508": round(d3508, 5),
            "the_margin_m3508": round(margin, 4),
            "the_verdict": verdict,
        })
    print()

    # ---------- THE M2006's CEILING ---------- ----------
    print("  THE M2006's CEILING ON ARM B (the duty must be <= %.3f):" % (1.0 / floor))
    last_ok = None
    first_over = None
    for n in range(20, 40):
        r = eq.the_design_point(n, vconst.DTHETA_AUTHOR,
                                vconst.CORE_SCALE_AUTHOR)
        if r is None:
            continue
        duty = float(r["the_duty"])
        if duty <= 1.0 / vconst.MARGIN_DRIVE:
            last_ok = (n, duty)
        elif first_over is None:
            first_over = (n, duty)
    if last_ok:
        print("     the last unit count that holds: n = %d (the duty %.3f, "
              "the margin %.2fx)"
              % (last_ok[0], last_ok[1], 1.0 / last_ok[1]))
    if first_over:
        print("     the first that fails:          n = %d (the duty %.3f, "
              "the margin %.2fx)"
              % (first_over[0], first_over[1], 1.0 / first_over[1]))
    print()
    print("     SEE [[the-drive-must-be-sized-for-the-worst-orientation]].")

    out = {
        "the_note": "COMPUTED by v30_length_torque_table.py from the repo's own "
                    "laws: v29_length_budget for arm A, v30_equilibrium for arm B, "
                    "and v30_const for both motors' usable torques.",
        "the_spool_radius_mm": r_spool,
        "the_usable_torque_m2006_nm": tau_m2006,
        "the_usable_torque_m3508_nm": tau_m3508,
        "the_margin_drive": vconst.MARGIN_DRIVE,
        "the_margin_robustness": vconst.MARGIN_ROBUST,
        "the_m2006_ceiling_units": last_ok[0] if last_ok else None,
        "the_m2006_first_failing_units": first_over[0] if first_over else None,
        "the_arm_a": rows_a,
        "the_arm_b": rows_b,
    }
    path = HERE / "v30_length_torque_table.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
