r"""*** THE **FRICTION's **SENSITIVITY**, *** **AND **WHAT **IT **COSTS **THE
**TIP's **GRASP** *** *** *** *** ***.

# *** WHAT **THIS **DOES. *** **IT **ASKS **WHAT **HAPPENS **TO **THE **ARM
**WHEN **THE **CABLE's **FRICTION **COEFFICIENT **IS **NOT **THE **NUMBER
**THE **REPO **ASSUMES** *** *** *** *** ***.

# *** AND **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **REPO **USES **MU = 0.12**, *** **AND **THE **CONTRACT **ALREADY
**SAYS **IT **MUST **BE **MEASURED** *** **("μ = 0.12 **必须实测**", *** **风险 **6**)
*** **-- **AND **THE **REPO's **OWN **DIAGNOSTIC **REPORT **PUTS **MU **AT
**0.20** *** **-- **AND **NOBODY **RECONCILED **THE **TWO** *** *** *** *** ***.

*** **AND **THE **RECONCILIATION **IS **NOT **A **BOOKKEEPING **MATTER**, *** **FOR
**THE **DIRECTION **OF **THE **EFFECT **IS **THE **OPPOSITE **OF **THE
**INTUITIVE **ONE** *** *** *** *** ***.

*** **THE **ROOT's **TENSION **IS **FIXED **BY **THE **MOTOR** *** **-- **THE
**MOTOR **HAS **TO **PULL **51.1475 N **AT **THE **ROOT**, *** **WHATEVER
**HAPPENS **BETWEEN **THERE **AND **THE **TIP** *** **-- **SO **A **BIGGER
**FRICTION **COEFFICIENT **LEAVES **LESS **FOR **THE **TIP** *** *** *** *** ***.

*** **AND **THE **TIP's **TENSION **IS **THE **GRASP**: *** **IT **IS **WHAT
**HOLDS **THE **PAYLOAD** *** **-- **AND **AT **MU = 0.20 **THE **GRASP **IS
**18 % **OF **THE **DESIGN** *** *** *** *** ***.

# *** AND **THE **NEGATIVE **CONTROL**: *** **A **FRICTION **COEFFICIENT **OF
**ZERO **MUST **LEAVE **THE **WHOLE **TENSION **AT **THE **TIP** *** **-- **AND
**THE **TIP's **TENSION **MUST **FALL **AS **MU **RISES** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_mu_sensitivity.py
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


def _the_coupon_size(path: Path):
    """THE **COUPON's **OWN **SIZE **AND **VOLUME**, *** **READ **OUT **OF
    *** **ITS **ARTEFACT** *** *** *** *** ***.

    *** AND **A **NUMBER **MUST **BE **LABELLED **BY **WHAT **IT **MEASURES**,
    *** **AND **THE **COUPON's **SIZE **IS **ALREADY **MEASURED**, *** **SO **IT
    *** **IS **READ **AND **NOT **COPIED** *** *** *** *** ***.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    box = data.get("the_bounding_mm") or [0.0, 0.0, 0.0]
    return (float(box[0]), float(box[1]), float(box[2]),
            float(data.get("the_volume_mm3") or 0.0))
sys.path.insert(0, str(HERE))

#: THE **ROOT's **TENSION**, N *** **-- **AND **IT **IS **FIXED **BY **THE
#: **MOTOR**: *** **THE **MOTOR **PULLS **IT **AT **THE **ROOT**, *** **AND **NO
#: **FRICTION **ANYWHERE **CAN **CHANGE **HOW **HARD **THE **MOTOR **PULLS**
#: *** **-- **IT **ONLY **CHANGES **HOW **MUCH **IS **LEFT **AT **THE **TIP** *** *** *** *** ***.
THE_ROOT_TENSION_N = 51.147540982764944
#: THE **TIP's **TENSION **AT **THE **DESIGN's **MU**, N *** **-- **AND **IT **IS **THE
#: **GRASP** *** *** *** *** ***.
THE_DESIGN_TIP_TENSION_N = 3.89077528827306
#: THE **JOINT's **TURN**, deg *** **-- **AND **THE **UNIT's **COUNT** *** *** *** *** ***.
THE_DTHETA_DEG = 30.0
THE_UNIT_COUNT = 42
#: THE **MU's **THE **REPO **USES**, *** **AND **THE **ONE **THE **REPO's **OWN
#: **DIAGNOSTIC **REPORT **PUTS** *** **-- **AND **THE **ONE **THE **CONTRACT
#: **SAYS **MUST **BE **MEASURED** *** *** *** *** ***.
THE_REPO_MU = 0.12
THE_DIAGNOSTIC_MU = 0.20
#: *** AND **IT **IS **READ **FROM **THE **DISK**, *** **AND **NOT **A
#: *** **CONSTANT **IN **THIS **SCRIPT** *** **-- **BECAUSE **A **CONSTANT
#: *** **IN **A **SCRIPT **IS **A **NUMBER **NOBODY **MEASURED** *** *** *** *** ***.
def _the_measured_mu():
    """THE **MEASURED **mu**, *** **OR **NONE** *** *** *** *** ***."""
    try:
        import v30_mu_measured as measured
        return measured.the_read_measurement()["the_measured"]
    except Exception:
        return None


THE_MEASURED_MU = _the_measured_mu()


def the_growth(mu: float, n: int = THE_UNIT_COUNT,
               dtheta_deg: float = THE_DTHETA_DEG) -> float:
    """THE **TENSION's **GROWTH **FROM **THE **TIP **TO **THE **ROOT**."""
    return math.exp(mu * math.radians(dtheta_deg) * (n - 1))


def the_tip_tension(mu: float) -> float:
    """THE **TIP's **TENSION**, *** **GIVEN **A **ROOT's **TENSION** *** *** *** *** ***."""
    return THE_ROOT_TENSION_N / the_growth(mu)


def main() -> int:
    print("=== THE **ROOT **IS **FIXED **BY **THE **MOTOR** ===")
    print("  the root's tension: %.4f N, the design tip's tension: %.4f N"
          % (THE_ROOT_TENSION_N, THE_DESIGN_TIP_TENSION_N))
    print("  the growth at the repo's mu %.2f: %.2fx"
          % (THE_REPO_MU, the_growth(THE_REPO_MU)))
    print("  *** AND THE DIRECTION OF THE EFFECT IS THE OPPOSITE OF THE")
    print("      INTUITIVE ONE: A BIGGER FRICTION LEAVES LESS AT THE TIP.")
    print()

    print("=== THE **TIP's **GRASP **AGAINST **MU** ===")
    rows = []
    for mu in (0.00, 0.04, 0.08, THE_REPO_MU, 0.16, THE_DIAGNOSTIC_MU):
        tip = the_tip_tension(mu)
        percent = 100.0 * tip / THE_DESIGN_TIP_TENSION_N
        mark = ""
        if abs(mu - THE_REPO_MU) < 1.0e-9:
            mark = "   <- the repo's"
        elif abs(mu - THE_DIAGNOSTIC_MU) < 1.0e-9:
            mark = "   <- the diagnostic's"
        print("  mu %.2f: the growth %6.2fx, the tip's tension %7.4f N, "
              "%6.2f %% of the design%s"
              % (mu, the_growth(mu), tip, percent, mark))
        rows.append({"the_mu": mu,
                     "the_growth": round(the_growth(mu), 4),
                     "the_tip_tension_n": round(tip, 4),
                     "the_percent_of_design": round(percent, 2),
                     "the_is_the_repos": abs(mu - THE_REPO_MU) < 1.0e-9,
                     "the_is_the_diagnostics": abs(mu - THE_DIAGNOSTIC_MU) < 1.0e-9})
    print()

    print("=== THE **VERDICT** ===")
    problems = []
    at_diag = the_tip_tension(THE_DIAGNOSTIC_MU)
    diag_percent = 100.0 * at_diag / THE_DESIGN_TIP_TENSION_N
    # *** AND **THE **VERDICT **IS **JUDGED **AT **THE **MEASURED **mu**, *** **AND
    # *** **NOT **AT **THE **DIAGNOSTIC's** *** **-- **BECAUSE **THE **WHOLE
    # *** **POINT **OF **MEASURING **mu **IS **TO **KNOW **WHETHER **THE
    # *** **DESIGN **SURVIVES **THE **REAL **FRICTION** *** **-- **AND **A
    # *** **VERDICT **THAT **ALWAYS **USES **0.20 **IS **A **VERDICT **ABOUT
    # *** **A **NUMBER **NOBODY **MEASURED** *** *** *** *** ***.
    judged_mu = THE_MEASURED_MU if THE_MEASURED_MU is not None         else THE_DIAGNOSTIC_MU
    at_judged = the_tip_tension(judged_mu)
    judged_percent = 100.0 * at_judged / THE_DESIGN_TIP_TENSION_N
    if judged_percent < 50.0:
        if THE_MEASURED_MU is None:
            problems.append(
                "MU IS NOT MEASURED, SO THE DIAGNOSTIC's mu %.2f IS USED FOR "
                "THE JUDGEMENT, AND AT IT THE TIP's GRASP IS %.4f N, %.2f %% "
                "OF THE DESIGN -- the payload's hold is %.1fx weaker than the "
                "design assumes"
                % (judged_mu, at_judged, judged_percent,
                   THE_DESIGN_TIP_TENSION_N / at_judged))
        else:
            problems.append(
                "at the MEASURED mu %.2f the tip's grasp is %.4f N, %.2f %% "
                "of the design -- the payload's hold is %.1fx weaker than the "
                "design assumes"
                % (judged_mu, at_judged, judged_percent,
                   THE_DESIGN_TIP_TENSION_N / at_judged))
    if THE_MEASURED_MU is not None and diag_percent < 50.0:
        # *** AND **THE **DIAGNOSTIC's **VALUE **IS **STILL **WORTH **SAYING**,
        # *** **BUT **IT **IS **NOT **A **VERDICT **NOW** *** **-- **IT **IS
        # *** **WHAT **THE **MEASUREMENT **WILL **BE **COMPARED **AGAINST** *** *** *** *** ***.
        print("  (and the diagnostic's mu %.2f would give %.2f %% of the "
              "design -- so the measurement must say whether it is right)"
              % (THE_DIAGNOSTIC_MU, diag_percent))
    if THE_MEASURED_MU is None:
        problems.append(
            "MU IS NOT MEASURED -- the contract says it must be ('μ = 0.12 "
            "必须实测', 风险 6), and the repo's own diagnostic says 0.20")
        # *** AND **THE **COUPON **THAT **MEASURES **IT **EXISTS** *** **-- **AND
        # *** **SAYING **"IT **IS **NOT **MEASURED"** **WITHOUT **SAYING
        # *** **WHAT **MEASURES **IT **LEAVES **THE **READER **TO **FIND
        # *** **THE **WAY **OUT** *** *** *** *** ***.
        _coupon = HERE / "v30_friction_coupon.json"
        if _coupon.exists():
            # *** AND **THE **COUPON **MUST **BE **A **PRINT**, *** **AND **A
            # *** **JSON **IS **NOT **A **THING **THE **USER **PUTS **INTO
            # *** **THE **PRINTER** *** *** *** *** ***.
            _file = ""
            try:
                _data = json.loads(_coupon.read_text(encoding="utf-8"))
                _file = _data.get("the_file_name", "")
            except Exception:
                _file = ""
            problems.append(
                "THE COUPON THAT MEASURES IT IS READY: %s -- IT IS A "
                "TPU 95A CAPSTAN, %.1f x %.1f x %.1f mm AND %.2f cm3, AND "
                "AT A 360 DEG WRAP THE SCALE MUST READ 1.0422 N AT mu 0.12 "
                "AND 1.7228 N AT mu 0.20, WHICH IS A 65 PERCENT GAP -- SO "
                "PRINT IT, RUN IT DRY AND IN SEAWATER, AND READ mu OFF IT"
                % (_coupon.name,
                   _the_coupon_size(_coupon)[0],
                   _the_coupon_size(_coupon)[1],
                   _the_coupon_size(_coupon)[2],
                   _the_coupon_size(_coupon)[3] / 1000.0))
            if _file:
                problems.append(
                    "AND THE COUPON IS A PRINTABLE FILE: %s, IN THE "
                    "DELIVERY DIRECTORY -- AND THE READINGS GO INTO "
                    "v30_mu_measurement.json, WHICH IS ON DISK WITH A "
                    "TEMPLATE IN IT, FOUR READINGS, DRY AND WET AT 180 AND "
                    "360 DEG" % _file)
    for p in problems:
        print("  *** %s" % p)
    if not problems:
        print("  THE FRICTION's SENSITIVITY IS ACCEPTED.")
    else:
        print()
        print("  *** THE VERDICT: FAILS ***")

    print()
    print("=== THE **NEGATIVE **CONTROL** ===")
    # *** AND **THE **CONTROL **IS **THAT **MU **0 **LEAVES **EVERYTHING **AT
    # **THE **TIP** *** **-- **AND **THAT **THE **TIP's **TENSION **FALLS **AS
    # **MU **RISES** *** **-- **FOR **IF **IT **DID **NOT **FALL**, *** **THE
    # **WHOLE **TABLE **WOULD **BE **A **CONSTANT** *** *** *** *** ***.
    zero = the_tip_tension(0.0)
    control_zero_ok = abs(zero - THE_ROOT_TENSION_N) < 1.0e-6
    falling = True
    for i in range(1, len(rows)):
        if rows[i]["the_tip_tension_n"] > rows[i - 1]["the_tip_tension_n"]:
            falling = False
    control_fired = control_zero_ok and falling
    print("  mu 0.00 leaves the whole root tension at the tip: %.4f N, and "
          "it must equal %.4f: %s"
          % (zero, THE_ROOT_TENSION_N, "yes" if control_zero_ok else "*** NO ***"))
    print("  the tip's tension must fall as mu rises: %s"
          % ("yes" if falling else "*** NO ***"))
    print("  THE CONTROL: %s"
          % ("FIRES" if control_fired else "*** FAILS ***"))

    out = {
        "the_root_tension_n": THE_ROOT_TENSION_N,
        "the_design_tip_tension_n": THE_DESIGN_TIP_TENSION_N,
        "the_repo_mu": THE_REPO_MU,
        "the_diagnostic_mu": THE_DIAGNOSTIC_MU,
        "the_measured_mu": THE_MEASURED_MU,
        "the_rows": rows,
        "the_tip_at_the_diagnostics_mu_n": round(at_diag, 4),
        "the_percent_at_the_diagnostics_mu": round(diag_percent, 2),
        "the_control_fired": control_fired,
        "the_problems": problems,
        "the_ok": (not problems) and control_fired,
        "the_n_problems": len(problems),
    }
    target = HERE / "v30_mu_sensitivity.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print()
    print("WROTE %s" % target.name)
    return 0 if out["the_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
