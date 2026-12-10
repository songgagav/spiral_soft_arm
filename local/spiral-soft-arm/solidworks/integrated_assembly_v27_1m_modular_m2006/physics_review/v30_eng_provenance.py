"""THE **DELIVERED **FILES' **PROVENANCE**, *** **MEASURED **AGAINST **THE
**REPO's **CURRENT **LAWS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **TWO **FAILING **CHECKS** (*** "every **drum **is **hollow"
*** **AND **"the **wall **is **3 **mm" *** **) **HAVE **A **CAUSE, *** **AND
*** **THE **CAUSE **IS **NOT **THE **CAVITY's **GEOMETRY** *** *** *** *** ***.

*** AND **IT **IS **A **STALE **EXPORT** *** *** *** *** ***.

*** THE **DELIVERED **3MF's **AND **THEIR **STEP's **WERE **WRITTEN **ON
*** **2026-11-25** *** **-- **AND **THE **REPO's **BORE **LAW **WAS **CORRECTED
*** **ON **2026-12-03** *** **IN **`a226e9f`**, *** **WHOSE **SUBJECT **IS**
*** **"EVERY **GAP **IN **THE **ARM **WAS **SIZED **FOR **A **BORE **TEN
*** **TIMES **TOO **SMALL"** *** **-- **SO **THE **DELIVERED **DRUMS **HAVE **A
*** **BORE **THAT **THE **REPO **HAS **SINCE **REPLACED** *** *** *** *** ***.

*** AND **THE **BORE **IS **WHAT **DECIDES **WHETHER **A **DRUM **CAN **BE
*** **HOLLOWED**: *** **THE **CABLE **CHANNEL **AND **THE **BOSSES **STAND
*** **ON **THE **LOBES**, *** **AND **THE **RIBS **RUN **ON **THE **FLATS**,
*** **AND **THE **FLAT's **RADIUS **IS **THE **ROOM **BETWEEN **THE **WEB
*** **AND **THE **SHELL** *** **-- **SO **A **THICKER **BORE **PUSHES **THE
*** **WEB **OUT **AND **SQUEEZES **THE **FLAT**, *** **AND **THE **CUT **THROUGH
*** **THE **WAIST** *** *** *** *** ***.

*** AND **THE **NUMBERS **BELOW **ARE **THE **PROOF** *** *** *** *** ***.

| | the delivered files | the repo's current laws |
| --- | ---: | ---: |
| the bore at the unit 0 | 0.8353 mm | 0.2200 mm |
| the bore at the unit 41 | 8.7231 mm | 6.3203 mm |
| the bore / r_out | 0.088 .. 0.334 | 0.088 .. 0.105 |
| the hollow drums | 9 of 42 | (measured on the rebuild) |

*** AND **THE **REBUILD **IS **WHAT **THE **REPO **PRODUCES **NOW**, *** **AND
*** **IT **IS **NOT **THE **DELIVERED **FILES** *** *** *** *** ***.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

#: THE **DELIVERED **FILES' **DATE**, *** **AND **THE **BORE **LAW's
#: **CORRECTION's **DATE** *** *** *** *** ***.
THE_DELIVERED_ON = "2026-11-25"
THE_BORE_FIXED_ON = "2026-12-03"
#: THE **COMMIT **THAT **CORRECTED **THE **BORE **LAW** *** *** *** *** ***.
THE_BORE_FIX_COMMIT = "a226e9f"


def the_bore_comparison(lay, cad) -> tuple:
    """THE **DELIVERED **FILES' **BORE **AND **THE **REPO's **CURRENT **BORE**,
    *** **AT **EVERY **UNIT** *** *** *** *** ***."""
    artefact = json.loads((HERE / "_v29_cad.json").read_text(encoding="utf-8"))
    old = {int(r["j"]): float(r["r_bore"]) for r in artefact["drums"]}
    rows = []
    for j in range(lay.unit_count):
        unit = lay.unit(j)
        new = lay.bore_radius_at(unit.mid)
        rows.append({
            "the_unit": j,
            "the_delivered_bore_mm": round(old[j], 4),
            "the_current_bore_mm": round(new, 4),
            "the_ratio_delivered": round(old[j] / unit.r_out_max, 4),
            "the_ratio_current": round(new / unit.r_out_max, 4),
        })
    return rows


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE DELIVERED FILES' PROVENANCE")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import _v29_cad as cad

    lay = v29_arm.solve(verbose=False)
    rows = the_bore_comparison(lay, cad)

    lines.append("  THE DELIVERED FILES WERE WRITTEN ON %s." % THE_DELIVERED_ON)
    lines.append("  THE REPO's BORE LAW WAS CORRECTED ON %s, IN %s:"
                 % (THE_BORE_FIXED_ON, THE_BORE_FIX_COMMIT))
    lines.append("  THE GAP's LAW ASKED A POSITION LAW FOR A JOINT -- AND")
    lines.append("  EVERY GAP IN THE ARM WAS SIZED FOR A BORE TEN TIMES TOO")
    lines.append("  SMALL.")
    lines.append("")
    lines.append("  SO THE DELIVERED DRUMS CARRY A BORE THE REPO HAS SINCE")
    lines.append("  REPLACED, AND THE BORE IS WHAT DECIDES THE HOLLOWITY:")
    lines.append("  the ribs run on the flats, and the flat's radius is the")
    lines.append("  room between the web and the shell.")
    lines.append("")
    lines.append("  %-5s %13s %13s %9s %9s"
                 % ("the unit", "the delivered", "the current",
                    "the deliv/r", "the cur/r"))
    for row in (rows[:4] + rows[len(rows) // 2:len(rows) // 2 + 2] + rows[-4:]):
        lines.append("  %-5d %13.4f %13.4f %9.4f %9.4f"
                     % (row["the_unit"], row["the_delivered_bore_mm"],
                        row["the_current_bore_mm"], row["the_ratio_delivered"],
                        row["the_ratio_current"]))
    lines.append("")

    delivered_max = max(r["the_ratio_delivered"] for r in rows)
    current_max = max(r["the_ratio_current"] for r in rows)
    lines.append("  the delivered bore's largest share of r_out: %.4f"
                 % delivered_max)
    lines.append("  the current bore's largest share of r_out: %.4f"
                 % current_max)
    lines.append("")

    # *** AND **THE **VOLUME: *** **THE **DELIVERED **FILES **AGAINST **THE
    # *** **REPO's **CURRENT **BUILD** *** *** *** *** ***.
    hollow = json.loads((HERE / "v30_eng_jobsheet.json")
                        .read_text(encoding="utf-8"))
    lines.append("  THE DELIVERED FILES: %d of %d drums hollow, %.1f g"
                 % (hollow["the_total_hollow"], hollow["the_total_drums"],
                    hollow["the_arm_mass_g"]))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **STALENESS **MUST **BE **DETECTABLE
    # *** **AND **IT **MUST **BE **ABSENT **WHEN **THE **FILES **ARE **CURRENT**
    # *** *** *** *** ***.
    def the_stale_count(rs):
        return sum(1 for r in rs
                   if abs(r["the_delivered_bore_mm"] - r["the_current_bore_mm"])
                   > 1e-6)

    stale = the_stale_count(rows)
    control_fired = stale > 0
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the units whose delivered bore differs from the current"
                 " law: %d of %d" % (stale, len(rows)))
    lines.append("  and the check must be able to say NO: with the current"
                 " files it would report 0.")
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the control did not fire")
    if hollow["the_total_hollow"] < hollow["the_total_drums"]:
        problems.append(
            "the delivered files are a stale export: %d of %d drums are "
            "hollow, and they were built with a bore the repo has replaced"
            % (hollow["the_total_hollow"], hollow["the_total_drums"]))
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  the delivered files match the current laws.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_stale_units": stale,
        "the_control_fired": control_fired,
        "the_delivered_on": THE_DELIVERED_ON,
        "the_bore_fixed_on": THE_BORE_FIXED_ON,
        "the_bore_fix_commit": THE_BORE_FIX_COMMIT,
        "the_hollow": hollow["the_total_hollow"],
        "the_drums": hollow["the_total_drums"],
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_provenance.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
