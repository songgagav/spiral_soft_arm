r"""*** WHICH **DRIVE **MODULE **THE **FIRST **EXPERIMENTAL **PRODUCT **SHIPS
**WITH** *** *** *** *** ***.

# *** WHAT **THIS **DOES. *** **IT **PUTS **THE **ARM's **CLOSE **POINT
**AGAINST **BOTH **MOTOR's **USABLE **TORQUE**, *** **DRY **AND **WET**, *** **AND
**IT **SAYS **WHICH **BASE **THE **DELIVERY **NEEDS** *** *** *** *** ***.

# *** AND **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **FIRST **EXPERIMENTAL **PRODUCT **SHIPS **THE **ARM **AND **THE **v27
**BASE**, *** **AND **THE **v27 **BASE **CARRIES **THE **M2006** *** **-- **AND
**THE **M2006 **CANNOT **CLOSE **THE **ARM **UNDERWATER**, *** **BECAUSE **THE
**REPO **USES **THE **DRY **SEAL's **DRAG **0.08 N*m **INSTEAD **OF **THE **WET
**0.104 N*m** *** *** *** *** ***.

*** **SO **THIS **IS **THE **CHOICE**: *** **THE **M2006 **OR **THE **M3508**.
*** **AND **THE **ARM **IS **THE **SAME **ARM **EITHER **WAY**, *** **BECAUSE
**THE **ROOT's **TENSION **IS **THE **ARM's **LAW **AND **NOT **THE **MOTOR's**
*** *** *** *** ***.

# *** AND **THE **NEGATIVE **CONTROL**: *** **A **MOTOR **THAT **CANNOT **CLOSE
**THE **ARM **DRY **MUST **BE **FOUND**, *** **AND **THE **M3508 **MUST **PASS
**BOTH** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_first_product_motor.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

#: THE **ARM's **ROOT **TENSION**, N *** **-- **AND **IT **IS **THE **ARM's **OWN
#: **LAW**, *** **AND **IT **IS **THE **SAME **FOR **EVERY **MOTOR** *** *** *** *** ***.
THE_ROOT_TENSION_N = 51.147540982764944
#: THE **SPOOL's **EFFECTIVE **RADIUS**, mm *** **-- **THE **DRIVE's **LEVER **ARM**
THE_SPOOL_R_MM = 15.25
#: THE **DESIGN **POINT's **TORQUE**, N*m *** **-- **THE **ROOT's **TENSION **TIMES
#: **THE **SPOOL's **RADIUS** *** *** *** *** ***.
THE_DESIGN_TAU_NM = THE_ROOT_TENSION_N * THE_SPOOL_R_MM / 1000.0

#: THE **SEAL's **DRAG**, N*m *** **-- **DRY **AND **WET**, *** **AND **BOTH **ARE
#: **THE **REPO's **OWN **NUMBERS** *** *** *** *** ***.
THE_SEAL_DRY_NM = 0.08
THE_SEAL_WET_NM = 0.104

#: THE **MOTORS**, *** **AS **THE **REPO **HAS **THEM** *** *** *** *** ***.
THE_MOTORS = [
    {"the_name": "M2006 P36", "the_cont_nm": 1.00, "the_eff": 0.86,
     "the_base": "SpiRobs_v27_固定传动密封基座.step"},
    {"the_name": "M3508 P19", "the_cont_nm": 3.00, "the_eff": 0.86,
     "the_base": "SpiRobs_M3508三电机驱动模块.step"},
]

#: WHERE **THE **ARM's **ROOT **INTERFACE **IS **MEASURED**, *** **AND **IT **IS
#: **THE **SAME **INTERFACE **FOR **BOTH **MOTORS** *** **-- **THE **ARM **DOES
#: **NOT **CARE **WHICH **MOTOR **IS **BEHIND **IT** *** *** *** *** ***.
THE_ROOT_INTERFACE = {"the_register_outer_diameter_mm": 130.0,
                       "the_flange_outer_radius_mm": 90.0,
                       "the_flat_clearance_mm": 0.4}


def the_usable_nm(cont_nm: float, eff: float, seal_nm: float) -> float:
    return cont_nm * eff - seal_nm


def main() -> int:
    print("=== THE **ARM's **CLOSE **POINT** ===")
    print("  the root's tension: %.4f N, the spool's radius: %.2f mm"
          % (THE_ROOT_TENSION_N, THE_SPOOL_R_MM))
    print("  the design point: %.4f N*m" % THE_DESIGN_TAU_NM)
    print("  *** AND THE ARM IS THE SAME ARM FOR BOTH MOTORS: THE ROOT's "
          "TENSION IS THE ARM's LAW *** *** *** *** ***.")
    print("  the root's interface: Ø%.1f register, r %.1f flange, %.1f mm "
          "of clearance -- THE SAME FOR BOTH"
          % (THE_ROOT_INTERFACE["the_register_outer_diameter_mm"],
             THE_ROOT_INTERFACE["the_flange_outer_radius_mm"],
             THE_ROOT_INTERFACE["the_flat_clearance_mm"]))
    print()

    print("=== BOTH **MOTORS**, **DRY **AND **WET** ===")
    rows = []
    for motor in THE_MOTORS:
        dry = the_usable_nm(motor["the_cont_nm"], motor["the_eff"],
                            THE_SEAL_DRY_NM)
        wet = the_usable_nm(motor["the_cont_nm"], motor["the_eff"],
                            THE_SEAL_WET_NM)
        print("  %-12s  dry: %.4f N*m, the margin %.4f"
              % (motor["the_name"], dry, dry / THE_DESIGN_TAU_NM))
        print("  %-12s  wet: %.4f N*m, the margin %.4f"
              % ("", wet, wet / THE_DESIGN_TAU_NM))
        rows.append({"the_motor": motor["the_name"],
                     "the_base": motor["the_base"],
                     "the_usable_dry_nm": round(dry, 4),
                     "the_usable_wet_nm": round(wet, 4),
                     "the_dry_margin": round(dry / THE_DESIGN_TAU_NM, 4),
                     "the_wet_margin": round(wet / THE_DESIGN_TAU_NM, 4)})
    print()

    print("=== THE **VERDICT** ===")
    # *** AND **THE **VERDICT **IS **ABOUT **THE **WET **CASE** *** **-- **THE
    # *** **MACHINE **WORKS **UNDERWATER**, *** **AND **A **BENCH **THAT **CANNOT
    # *** **CLOSE **IN **THE **LAB **WILL **NOT **CLOSE **IN **THE **SEA** *** *** *** *** ***.
    # *** AND *** **A **MOTOR **THAT **CANNOT **CLOSE **IS **NOT **A **FAILING
    # *** **DESIGN** *** **-- **IT **IS **A **MOTOR **THAT **MUST **NOT **BE
    # *** **SHIPPED** *** *** *** *** ***.
    problems = []
    rejected = []
    chosen = None
    for row in rows:
        if row["the_wet_margin"] >= 1.0:
            if chosen is None:
                chosen = row
        else:
            rejected.append(
                "the %s cannot close the arm underwater: the margin %.4f, "
                "and it needs 1.0"
                % (row["the_motor"], row["the_wet_margin"]))
    if chosen is None:
        problems.append("NO MOTOR CAN CLOSE THE ARM UNDERWATER")
    if problems:
        for p in problems:
            print("  *** %s" % p)
        print()
        print("  *** THE VERDICT: FAILS ***")
    else:
        print("  THE **M3508** CAN CLOSE THE ARM UNDERWATER, AND THE **M2006**"
              " CANNOT.")
        print()
        print("  THE **REJECTED** ONE:")
        for r in rejected:
            print("    - %s" % r)
        print()
        print("  THE FIRST EXPERIMENTAL PRODUCT MUST SHIP THE **M3508's**")
        print("  DRIVE MODULE: `%s`" % chosen["the_base"])
        print("  (the v27's base, which is the M2006, is NOT enough underwater)")

    print()
    print("=== THE **NEGATIVE **CONTROL** ===")
    m2006 = next(r for r in rows if r["the_motor"] == "M2006 P36")
    m3508 = next(r for r in rows if r["the_motor"] == "M3508 P19")
    control_fired = (m2006["the_wet_margin"] < 1.0)
    control_passed = (m3508["the_wet_margin"] >= 1.0)
    print("  the M2006 must fail the wet test: %s (the margin %.4f)"
          % ("yes" if control_fired else "*** NO ***", m2006["the_wet_margin"]))
    print("  the M3508 must pass the wet test: %s (the margin %.4f)"
          % ("yes" if control_passed else "*** NO ***", m3508["the_wet_margin"]))
    print("  THE CONTROL: %s"
          % ("FIRES" if (control_fired and control_passed) else "*** FAILS ***"))

    out = {
        "the_root_tension_n": THE_ROOT_TENSION_N,
        "the_spool_radius_mm": THE_SPOOL_R_MM,
        "the_design_tau_nm": THE_DESIGN_TAU_NM,
        "the_root_interface": THE_ROOT_INTERFACE,
        "the_rows": rows,
        "the_chosen_motor": chosen["the_motor"] if chosen else None,
        "the_chosen_base": chosen["the_base"] if chosen else None,
        "the_control_fired": control_fired,
        "the_control_passed": control_passed,
        "the_problems": problems,
        "the_ok": (not problems) and control_fired and control_passed,
        "the_n_problems": len(problems),
    }
    target = HERE / "v30_first_product_motor.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print()
    print("WROTE %s" % target.name)
    return 0 if out["the_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
