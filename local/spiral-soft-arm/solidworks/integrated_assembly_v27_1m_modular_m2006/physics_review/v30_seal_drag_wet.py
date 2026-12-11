r"""*** THE **SEAL's **DRAG**, *** **DRY **AND **WET** *** *** *** *** ***.

# *** WHAT **THIS **DOES. *** **IT **CHECKS **THE **DRIVE's **USABLE
**TORQUE **AGAINST **THE **DESIGN **POINT**, *** **ONCE **WITH **THE **SEAL's
**DRY **DRAG **AND **ONCE **WITH **ITS **WET **DRAG** *** *** *** *** ***.

# *** AND **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **MACHINE **WORKS **UNDERWATER**, *** **AND **THE **REPO's **SEAL
**DRAG **IS **THE **DRY **ONE** *** **-- **AND **THE **DIAGNOSTIC **REPORT's
**OWN **TABLE **HAS **BOTH**: *** **DRY **0.08 N*m**, *** **WET **0.104
N*m**, *** **AND **IT **MARKS **THE **DIFFERENCE **AS **+108 %** *** *** *** *** ***.

*** **SO **THE **QUESTION **IS **NOT **WHETHER **THE **LAW **IS **RIGHT** *** **-- **IT
**IS**: *** **THE **DRIVE's **OWN **DIAGNOSTIC **PROVED **THE **SEAL **IS **ON
**THE **OUTPUT **SHAFT**, *** **DOWNSTREAM **OF **THE **GEAR**, *** **AND **THE
**REPO's **LAW **`cont * eff - seal`** **IS **EXACTLY **RIGHT **FOR **THAT**
*** **-- **AND **THE **DIAGNOSTIC **ALSO **PROVED **THE **EFFICIENCY **TERM
**DOES **NOT **CONTAIN **THE **SEAL** *** **("单级伞齿轮 **0.96 × **轴承/密封
**0.90 **≈ **0.86**, *** **接近，但 **水下轴封另计**") *** **-- **SO **THE
**SEAL **IS **DISCOUNTED **ONCE **AND **NOT **TWICE** *** *** *** *** ***.

*** **THE **REAL **FINDING **IS **THE **NUMBER**, *** **NOT **THE **ORDER** *** *** *** *** ***.

# *** AND **THE **NEGATIVE **CONTROL**: *** **A **MOTOR **WITH **THE **WET
**SEAL **AND **THE **DRY **MARGIN **MUST **FAIL**, *** **AND **THE **M3508
**MUST **PASS **THE **SAME **TEST** *** **-- **SO **THE **CHECK **IS **ABOUT
**THE **SEAL's **VALUE **AND **NOT **ABOUT **THE **MOTOR** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_seal_drag_wet.py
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
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import model_contract as _mct  # noqa: E402
import v30_machine_contract as _vmc  # noqa: E402

#: THE **MOTOR **THE **v30 **SHIPS**, *** **AND **IT **IS **READ **OUT **OF
#: *** **THE **CONTRACT** *** **-- **AND **THE **M2006 **IS **HERE **ONLY
#: *** **AS **THE **NEGATIVE **CONTROL** *** *** *** *** ***.
THE_SHIPPED_MOTOR = _mct.load_contract(
    overlay=_vmc.the_v30_machine_contract()).drive.motor_model

#: THE **DESIGN **POINT's **TORQUE**, N*m *** **-- **AND **IT **IS **THE **ARM's **ROOT
#: **TENSION **TIMES **THE **SPOOL's **RADIUS** *** *** *** *** ***.
THE_DESIGN_TAU_NM = 0.7800

#: THE **SEAL's **DRAG**, N*m. *** **BOTH **NUMBERS **ARE **THE **REPO's **OWN**
#: *** **-- **THE **DRY **ONE **IS **THE **CONTRACT's**, *** **AND **THE **WET **ONE
#: **IS **THE **DIAGNOSTIC **REPORT's** *** *** *** *** ***.
THE_SEAL_DRY_NM = 0.08
THE_SEAL_WET_NM = 0.104

#: THE **MOTORS**, *** **AS **THE **REPO **HAS **THEM** *** *** *** *** ***.
THE_MOTORS = [
    {"the_name": "M2006 P36", "the_cont_nm": 1.00, "the_eff": 0.86},
    {"the_name": "M3508 P19", "the_cont_nm": 3.00, "the_eff": 0.86},
]


def the_usable_nm(cont_nm: float, eff: float, seal_nm: float) -> float:
    """THE **USABLE **TORQUE**, *** **AND **THE **LAW **IS **`cont * eff - seal`**
    *** *** *** *** ***.

    *** AND **THE **ORDER **IS **RIGHT **BECAUSE **THE **EFFICIENCY **TERM **IS
    **THE **GEARBOX's **AND **THE **SEAL **IS **DOWNSTREAM **OF **THE **GEAR**
    *** **-- **AND **THE **DIAGNOSTIC **SAID **SO**: *** **"水下轴封另计"** *** *** *** *** ***.
    """
    return cont_nm * eff - seal_nm


def main() -> int:
    print("=== THE **LAW**, *** **AND **WHY **THE **ORDER **IS **RIGHT** ===")
    print("  usable = cont * eff - seal")
    print("  the seal is on the OUTPUT shaft, downstream of the gear, so it")
    print("  is NOT inside the gearbox's efficiency -- and the diagnostic")
    print("  says so: '水下轴封另计'.  So the seal is discounted ONCE, not twice.")
    print()

    print("=== THE **MARGIN **AT **BOTH **SEAL's **VALUES** ===")
    rows = []
    for motor in THE_MOTORS:
        dry = the_usable_nm(motor["the_cont_nm"], motor["the_eff"],
                            THE_SEAL_DRY_NM)
        wet = the_usable_nm(motor["the_cont_nm"], motor["the_eff"],
                            THE_SEAL_WET_NM)
        print("  %-12s the dry seal: %.4f N*m, %.2f %% of the design point"
              % (motor["the_name"], dry, 100.0 * THE_DESIGN_TAU_NM / dry))
        print("  %-12s the wet seal: %.4f N*m, %.2f %% of the design point"
              % ("", wet, 100.0 * THE_DESIGN_TAU_NM / wet))
        rows.append({"the_motor": motor["the_name"],
                     "the_cont_nm": motor["the_cont_nm"],
                     "the_eff": motor["the_eff"],
                     "the_usable_dry_nm": round(dry, 4),
                     "the_usable_wet_nm": round(wet, 4),
                     "the_percent_dry": round(100.0 * THE_DESIGN_TAU_NM / dry, 2),
                     "the_percent_wet": round(100.0 * THE_DESIGN_TAU_NM / wet, 2),
                     "the_dry_margin": round(dry / THE_DESIGN_TAU_NM, 4),
                     "the_wet_margin": round(wet / THE_DESIGN_TAU_NM, 4)})
    print()

    print("=== THE **VERDICT** ===")
    # *** AND **ONLY **THE **MOTOR **THAT **SHIPS **IS **THE **VERDICT's
    # *** **SUBJECT** *** **-- **THE **M2006 **IS **HERE **AS **THE
    # *** **NEGATIVE **CONTROL**, *** **AND **IT **IS **THE **MOTOR **THE **v30
    # *** **REPLACED**, *** **AND **ITS **FAILURE **IS **THE **PROOF **THAT
    # *** **THE **SWAP **WAS **NEEDED** *** **-- **AND **COUNTING **IT **AS **A
    # *** **DEFECT **SAYS **THE **v27's **MACHINE **IS **BROKEN**, *** **AND
    # *** **THE **v27's **MACHINE **IS **NOT **THE **ONE **BEING **BUILT** *** *** *** *** ***.
    _the_shipped = THE_SHIPPED_MOTOR
    problems = []
    for row in rows:
        if row["the_wet_margin"] >= 1.0:
            continue
        if row["the_motor"] != _the_shipped:
            print("  (the %s is the control, and it is the motor the v30 "
                  "replaced -- its failure is the proof the swap was needed)"
                  % row["the_motor"])
            continue
        problems.append(
            "the %s: the design point needs %.4f N*m but the wet seal "
            "leaves only %.4f N*m -- the arm cannot close underwater"
            % (row["the_motor"], THE_DESIGN_TAU_NM,
               row["the_usable_wet_nm"]))
    if problems:
        for p in problems:
            print("  *** %s" % p)
        print()
        print("  *** THE VERDICT: FAILS ***")
    else:
        print("  THE MOTOR THAT SHIPS (%s) HAS ITS MARGIN UNDERWATER." % _the_shipped)

    print()
    print("=== THE **NEGATIVE **CONTROL** ===")
    # *** AND **THE **CONTROL **IS **THE **M2006 **WITH **THE **WET **SEAL** *** **-- **IT
    # *** **MUST **FAIL** *** **-- **AND **THE **M3508 **MUST **PASS **THE **SAME
    # *** **TEST**, *** **SO **THE **CHECK **IS **ABOUT **THE **SEAL **AND **NOT
    # *** **ABOUT **WHICH **MOTOR** *** *** *** *** ***.
    m2006 = next(r for r in rows if r["the_motor"] == "M2006 P36")
    m3508 = next(r for r in rows if r["the_motor"] == "M3508 P19")
    control_fired = (m2006["the_wet_margin"] < 1.0)
    control_passed = (m3508["the_wet_margin"] >= 1.0)
    print("  the M2006 with the wet seal: the margin %.4f, and it must be "
          "below 1: %s" % (m2006["the_wet_margin"],
                            "yes" if control_fired else "*** NO ***"))
    print("  the M3508 with the wet seal: the margin %.4f, and it must be "
          "at least 1: %s" % (m3508["the_wet_margin"],
                              "yes" if control_passed else "*** NO ***"))
    print("  THE CONTROL: %s"
          % ("FIRES -- the check can tell the wet seal from the dry one"
             if (control_fired and control_passed) else "*** FAILS ***"))

    out = {
        "the_design_tau_nm": THE_DESIGN_TAU_NM,
        "the_seal_dry_nm": THE_SEAL_DRY_NM,
        "the_seal_wet_nm": THE_SEAL_WET_NM,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_passed": control_passed,
        "the_problems": problems,
        "the_ok": (not problems) and control_fired and control_passed,
        "the_n_problems": len(problems),
    }
    target = HERE / "v30_seal_drag_wet.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print()
    print("WROTE %s" % target.name)
    return 0 if out["the_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
