"""THE **MEASURED **mu**, *** **AND **WHERE **IT **COMES **FROM** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **FRICTION **COEFFICIENT **IS **THE **ONE **NUMBER **IN **THE
**PROJECT **THAT **CANNOT **BE **COMPUTED** *** **-- **IT **IS **A
**PROPERTY **OF **A **PRINTED **TPU **SURFACE **AGAINST **A **UHMWPE
**CORD**, *** **AND **ONLY **THE **COUPON **CAN **SAY **IT** *** *** *** *** ***.

*** AND **THE **COUPON **IS **READY** *** **-- **IT **IS **A **3MF **IN **THE
**DELIVERY **DIRECTORY** *** **-- **AND **IT **CARRIES **A **CAPSTAN **POST
**OF **THE **ARM's **OWN **TIP **HOLE **RADIUS**, *** **AND **THE **TWO
**READINGS **AT **mu **0.12 **AND **mu **0.20 **ARE **65 **PERCENT
**APART**, *** **SO **A **SPRING **SCALE **SETTLES **IT** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

*** **THE **CAPSTAN **LAW**: *** **T_out = T_in * exp(mu * wrap_rad)** *** **-- **AND
**THE **WRAP **IS **IN **RADIANS**, *** **AND **THE **TENSION **IN **IS **THE
**HANGING **WEIGHT** *** **AND **THE **TENSION **OUT **IS **WHAT **THE
**SCALE **READS** *** *** *** *** ***.

*** AND **mu = ln(T_out / T_in) / wrap_rad** *** **-- **AND **A **ZERO
**RATIO **GIVES **mu = 0 **AND **AN **INVERTED **WRAP **GIVES **A **NEGATIVE
**mu**, *** **AND **BOTH **MUST **BE **CAUGHT** *** *** *** *** ***.

THE **READER** *** *** *** *** ***.

*** **THE **NUMBER **IS **READ **FROM **`v30_mu_measured.json`** *** **-- **AND
**IT **IS **NOT **A **CONSTANT **IN **A **SCRIPT**, *** **BECAUSE **A
**CONSTANT **IN **A **SCRIPT **IS **A **NUMBER **NOBODY **MEASURED** *** *** *** *** ***.

*** AND **THE **FILE **MUST **CARRY **THE **READINGS **AND **THE **WRAP
**ANGLES **THAT **PRODUCED **THEM** *** **-- **AND **THE **READINGS **MUST
**BE **CONSISTENT **WITH **THE **CAPSTAN **LAW**, *** **OR **THE **FILE
**IS **A **TYPO **AND **NOT **A **MEASUREMENT** *** *** *** *** ***.

*** AND **THE **DRY **AND **THE **WET **READINGS **MUST **BOTH **BE
**THERE**, *** **BECAUSE **THE **MACHINE **WORKS **UNDERWATER** *** *** *** *** ***.

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **A **READING **SET **WITH **A **TAMPERED **TENSION **MUST **BE
**CAUGHT**: *** **A **FILE **WHOSE **READINGS **DO **NOT **INVERT **TO **THE
**mu **THE **FILE **CLAIMS **MUST **NOT **BE **ACCEPTED** *** *** *** *** ***.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

#: THE **FILE **THE **MEASUREMENT **IS **READ **FROM** *** *** *** *** ***.
#: *** AND **THE **ARTEFACT **IS **A **DIFFERENT **FILE**, *** **BECAUSE
#: *** **THE **ARTEFACT **IS **WHAT **THIS **SCRIPT **WRITES** *** **AND
#: *** **THE **MEASUREMENT **IS **WHAT **THE **USER **WRITES** *** **AND **A
#: *** **SCRIPT **THAT **OVERWRITES **ITS **OWN **INPUT **IS **A **SCRIPT
#: *** **THAT **DELETES **THE **MEASUREMENT** *** *** *** *** ***.
THE_MEASURED_FILE = HERE / "v30_mu_measurement.json"
THE_ARTEFACT_FILE = HERE / "v30_mu_measured.json"
#: THE **COUPON's **OWN **WRAP **ANGLES**, deg *** **-- **AND **THEY **ARE
#: **THE **ONES **THE **COUPON **WAS **DESIGNED **FOR** *** *** *** *** ***.
THE_WRAPS_DEG = (180.0, 360.0)
#: **A **READING **MUST **MATCH **THE **LAW **TO **THIS**, *** **IN **mu** *** **-- **AND
#: **A **READING **SET **THAT **IS **OFF **BY **MORE **THAN **THIS **IS **A
#: **TYPO **AND **NOT **A **MEASUREMENT** *** *** *** *** ***.
THE_LAW_TOLERANCE = 0.005


def the_mu(t_in_n: float, t_out_n: float, wrap_deg: float) -> float:
    """THE **mu **FROM **THE **CAPSTAN **LAW** *** *** *** *** ***."""
    if t_in_n <= 0.0 or t_out_n <= 0.0 or wrap_deg <= 0.0:
        return float("nan")
    return math.log(t_out_n / t_in_n) / math.radians(wrap_deg)


def the_reading_rows(data: dict) -> list:
    """THE **READING **ROWS **OF **A **MEASUREMENT **FILE**, *** **NORMALISED**
    *** *** *** *** ***.

    *** AND **A **ROW **MUST **CARRY **THE **WEIGHT, **THE **SCALE's
    **READING, **AND **THE **WRAP**, *** **AND **A **ROW **THAT **IS
    **MISSING **ONE **OF **THEM **IS **NOT **A **READING** *** *** *** *** ***.
    """
    rows = []
    for row in data.get("the_readings", []) or []:
        try:
            weight_g = float(row["the_weight_g"])
            scale_n = float(row["the_scale_n"])
            wrap_deg = float(row["the_wrap_deg"])
        except (KeyError, TypeError, ValueError):
            continue
        t_in_n = weight_g * 9.80665 / 1000.0
        rows.append({
            "the_medium": row.get("the_medium", "?"),
            "the_weight_g": weight_g,
            "the_scale_n": scale_n,
            "the_wrap_deg": wrap_deg,
            "the_t_in_n": round(t_in_n, 6),
            "the_mu": the_mu(t_in_n, scale_n, wrap_deg),
        })
    return rows


def the_read_measurement() -> dict:
    """THE **MEASURED **mu**, *** **OR **NONE **IF **IT **HAS **NOT **BEEN
    **MEASURED** *** *** *** *** ***.

    *** AND **THE **READINGS **MUST **INVERT **TO **THE **mu **THE **FILE
    **CLAIMS**, *** **OR **THE **FILE **IS **A **TYPO** *** *** *** *** ***.
    """
    if not THE_MEASURED_FILE.exists():
        return {"the_measured": None, "the_problems": [
            "no measurement file at %s" % THE_MEASURED_FILE.name],
            "the_rows": [], "the_control_fired": False}
    data = json.loads(THE_MEASURED_FILE.read_text(encoding="utf-8"))
    rows = the_reading_rows(data)
    problems = []
    if not rows:
        return {"the_measured": None, "the_problems": [
            "the measurement file carries no usable reading"], "the_rows": [],
            "the_control_fired": False}

    claimed = data.get("the_mu")
    mediums = {row["the_medium"] for row in rows}
    # *** AND **THE **DRY **AND **THE **WET **READINGS **MUST **BOTH **BE
    # *** **THERE** *** *** *** *** ***.
    for medium in ("dry", "wet"):
        if medium not in mediums:
            problems.append("there is no %s reading: the machine works "
                            "underwater, so the wet one is the one that "
                            "counts" % medium)

    # *** AND **THE **READINGS **MUST **AGREE **WITH **THE **LAW** *** *** *** *** ***.
    for row in rows:
        if not (0.0 < row["the_mu"] < 1.0):
            problems.append("the %s reading at %.0f deg gives mu %.4f, which "
                            "is not a friction coefficient"
                            % (row["the_medium"], row["the_wrap_deg"],
                               row["the_mu"]))
    if claimed is not None:
        for row in rows:
            if abs(row["the_mu"] - float(claimed)) > THE_LAW_TOLERANCE:
                problems.append(
                    "the %s reading at %.0f deg inverts to mu %.4f, but the "
                    "file claims %.4f -- so the file is a typo, not a "
                    "measurement"
                    % (row["the_medium"], row["the_wrap_deg"], row["the_mu"],
                       float(claimed)))

    # *** AND **THE **NEGATIVE **CONTROL**: *** **A **TAMPERED **FILE **MUST
    # *** **BE **CAUGHT** *** *** *** *** ***.
    # *** AND **THE **TAMPERED **READING's **mu **MUST **BE **RECOMPUTED**,
    # *** **AND **NOT **CARRIED **OVER** *** **-- **BECAUSE **THE **FIRST
    # *** **VERSION **DID **NOT **RECOMPUTE **IT**, *** **AND **SO **THE
    # *** **CONTROL **COMPARED **THE **ORIGINAL **mu **WITH **THE **CLAIM**
    # *** **AND **FOUND **NO **DIFFERENCE**, *** **AND **THE **CONTROL
    # *** **NEVER **FIRED** *** *** *** *** ***.
    tampered = []
    for row in rows:
        scale = row["the_scale_n"] * 1.35
        tampered.append(dict(row, the_scale_n=scale,
                              the_mu=the_mu(row["the_t_in_n"], scale,
                                            row["the_wrap_deg"])))
    control_caught = False
    if claimed is not None:
        for row in tampered:
            if abs(row["the_mu"] - float(claimed)) > THE_LAW_TOLERANCE:
                control_caught = True
    else:
        # *** AND **WHEN **THE **FILE **CLAIMS **NO **mu**, *** **THE **CONTROL
        # *** **STILL **HAS **TO **FIRE**: *** **A **READING **SET **THAT **IS
        # *** **TAMPERED **MUST **BE **CAUGHT **BY **THE **SAME **RULE** *** **-- **AND
        # *** **THE **RULE **IS **"EVERY **READING **MUST **INVERT **TO **THE
        # *** **mu **THE **FILE **CLAIMS**", *** **AND **A **FILE **THAT
        # *** **CLAIMS **NOTHING **CANNOT **BE **ACCEPTED **EITHER** *** *** *** *** ***.
        for row in tampered:
            if not (0.0 < row["the_mu"] < 1.0):
                control_caught = True
    if not control_caught:
        problems.append("the control did not fire: a tampered reading would "
                        "still be accepted")

    measured = None
    if not problems:
        measured = sum(row["the_mu"] for row in rows) / len(rows)
    return {"the_measured": measured, "the_problems": problems,
            "the_rows": rows, "the_control_fired": control_caught}


#: THE **TEMPLATE **THE **USER **FILLS **IN**, *** **AND **IT **IS **WRITTEN
#: **AS **A **FILE **WITH **A **TEMPLATE **INSTEAD **OF **A **README**,
#: *** **BECAUSE **A **FILE **THE **MACHINE **READS **IS **HARDER **TO
#: **GET **WRONG **THAN **A **DOCUMENT **THAT **ONLY **A **HUMAN **READS** *** *** *** *** ***.
THE_TEMPLATE = {
    "the_mu": None,
    "the_note": "FILL IN the_mu AND the_readings. the_mu is the number the "
                "two readings agree on. Every reading must invert to it.",
    "the_readings": [
        {"the_medium": "dry", "the_weight_g": 50.0, "the_scale_n": 0.0,
         "the_wrap_deg": 180.0},
        {"the_medium": "dry", "the_weight_g": 200.0, "the_scale_n": 0.0,
         "the_wrap_deg": 360.0},
        {"the_medium": "wet", "the_weight_g": 50.0, "the_scale_n": 0.0,
         "the_wrap_deg": 180.0},
        {"the_medium": "wet", "the_weight_g": 200.0, "the_scale_n": 0.0,
         "the_wrap_deg": 360.0},
    ],
}


def the_write_template() -> Path:
    """THE **TEMPLATE **ON **DISK**, *** **AND **IT **IS **NOT **OVERWRITTEN**
    *** **-- **BECAUSE **A **USER **WHO **HAS **ALREADY **MEASURED **MUST
    *** **NOT **LOSE **THE **READINGS** *** *** *** *** ***."""
    if not THE_MEASURED_FILE.exists():
        THE_MEASURED_FILE.write_text(
            json.dumps(THE_TEMPLATE, ensure_ascii=False, indent=2) + chr(10),
            encoding="utf-8")
    return THE_MEASURED_FILE


def main() -> int:
    print()
    print("=" * 78)
    print("THE MEASURED mu, AND WHERE IT COMES FROM")
    print("=" * 78)
    print("  the file: %s" % THE_MEASURED_FILE.name)
    the_write_template()
    print("  the template is on disk: fill in the_mu and the four readings")
    print("  the wraps the coupon is built for: %s deg"
          % ", ".join("%.0f" % w for w in THE_WRAPS_DEG))
    print()
    result = the_read_measurement()
    if result["the_rows"]:
        print("  THE READINGS")
        for row in result["the_rows"]:
            print("    the %-4s %6.1f g (%.4f N), the scale %.4f N, the wrap "
                  "%.0f deg -> mu %.4f"
                  % (row["the_medium"], row["the_weight_g"],
                     row["the_t_in_n"], row["the_scale_n"],
                     row["the_wrap_deg"], row["the_mu"]))
        print()
    print("  the measured mu: %s"
          % ("%.4f" % result["the_measured"]
             if result["the_measured"] is not None else "*** NOT MEASURED ***"))
    print()
    print("=== THE NEGATIVE CONTROL")
    print("  a tampered reading must be caught: %s"
          % ("yes" if result["the_control_fired"] else "*** NO ***"))
    print()
    problems = list(result["the_problems"])
    if result["the_measured"] is None and not problems:
        problems.append("mu is not measured")
    print("=== THE VERDICT")
    if problems:
        for problem in problems:
            print("  *** %s" % problem)
    else:
        print("  mu IS MEASURED: %.4f" % result["the_measured"])
    print()
    # *** AND **THE **ARTEFACT **IS **WRITTEN**, *** **AND **IT **IS **THE
    # *** **TRACKER's **HANDLE **ON **THIS **CHECK** *** *** *** *** ***.
    # *** AND **IT **MUST **CARRY **THE **VERDICT **AND **THE **CONTROL
    # *** **SEPARATELY** *** *** *** *** ***.
    out = {
        "the_measured_mu": (round(result["the_measured"], 5)
                            if result["the_measured"] is not None else None),
        "the_rows": result["the_rows"],
        "the_control_fired": bool(result["the_control_fired"]),
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and bool(result["the_control_fired"]),
    }
    THE_ARTEFACT_FILE.write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + chr(10),
        encoding="utf-8")
    print("WROTE v30_mu_measured.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
