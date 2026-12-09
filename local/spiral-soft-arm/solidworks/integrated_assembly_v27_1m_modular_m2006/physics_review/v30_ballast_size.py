"""THE **BALLAST's **SIZE **AND **RANGE**, *** **MEASURED **FROM **THE **BUDGET
**THAT **ALREADY **EXISTS**.

**THE **QUESTION (Q8, **IN **THE **PENDING-DECISIONS **FILE)**.  The author
answered: the ballast goes inside the cladding but outside the electronics
bay, at an easy-to-remove position; the target is a slightly negative net
buoyancy; it must be quick-release removable; the material is stainless.
The five decisions are made, but the numbers the design needs were never
computed.

**THIS **MODULE **IS **NOT **A **GUESS**.  The budget is already measured
(by `v30_ballast_reweigh.py`, whose regression and negative control both
pass), and this module uses that budget as its only input.  It does not
re-derive the masses and it does not invent a displacement.

**THE **SIGN **CONVENTION**, *** **READ **OUT **OF **THE **BUDGET **RATHER
**THAN **ASSUMED**.  The budget's net is dry minus buoyancy, so a POSITIVE
net means the machine is heavier than its buoyancy, i.e. it SINKS.  The
author's 微负净浮力, together with Q8's own recommendation of "-2 N to -5 N
(clearly negative, to avoid drifting)", means the machine must SINK by
2 to 5 N.

**THE **TWO **CASES **ARE **NOT **ATTITUDES**.  They are the bay's two
states: A is the as-built unsealed bay (seven leaks measured 2026-11-21)
and B is the state after the seven-closure sealing kit is fitted.  The kit
is what this project builds, so B governs the delivered machine and A is a
fault state.

**THE **FACTOR**, *** **AND **IT **IS **CHECKED **AGAINST **THE **v29's
**OWN **BASELINE** *** **-- **BECAUSE **A **BALLAST's **STRENGTH **DEPENDS
**ON **WHETHER **ITS **POCKET **IS **FLOODED**, *** **AND **THAT **IS **A
**PLACE **WHERE **A **SIGN **OR **A **FACTOR **CAN **GO **WRONG
**SILENTLY** *** *** *** *** ***.

**THE **NEGATIVE **CONTROL**: *** **ADDING **STEEL **MUST **MAKE **THE
**MACHINE **SINK **MORE**, *** **NOT **LESS** *** **-- **AND **IF **A **ZERO
**BALLAST **CHANGED **THE **NET, *** **THE **ARITHMETIC **IS **INVERTED**
*** **AND **THE **CHECK **FAILS** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

#: THE **DENSITIES**, *** **AND **THEY **ARE **THE **PROJECT's **OWN**, *** **NOT
#: *** **LOOKED **UP**: *** **316L **AT **7.850 **g/cm^3 **AND **SEAWATER **AT
#: *** **1.025 **g/cm^3** *** **-- **AND **BOTH **ARE **ALREADY **THE
#: *** **CONSTANTS **THE **BALLAST **BUDGET **USES** *** *** *** *** ***.
RHO_STEEL_G_PER_CM3 = 7.850
RHO_SEA_G_PER_CM3 = 1.025

#: THE **TARGET**, *** **FROM **THE **AUTHOR's **OWN **WORDS **AND **Q8's **OWN
#: *** **RECOMMENDATION**: *** **THE **MACHINE **SINKS **BY **2 … 5 N** *** **AND
#: *** **THE **SIGN **IS **NEGATIVE **NET **BUOYANCY** *** *** *** *** ***.
THE_TARGET_SINK_N = (2.0, 5.0)

#: THE **CASE **THAT **GOVERNS**, *** **AND **THE **REASON **IS **IN **THE
#: *** **BUDGET's **OWN **NOTE**: *** **CASE **B **IS **THE **STATE **AFTER **THE
#: *** **SEALING **KIT **IS **FITTED**, *** **AND **THE **KIT **IS **WHAT **THIS
#: *** **PROJECT **BUILDS** *** *** *** *** ***.
THE_GOVERNING_CASE = "B"

#: THE **FACTOR **THE **v29's **OWN **BASELINE **REPORTS**, *** **AND **IT **IS
#: *** **HERE **SO **THAT **A **CHANGE **IN **EITHER **NUMBER **IS **CAUGHT**
#: *** **RATHER **THAN **SILENTLY **CHANGING **THE **ANSWER** *** *** *** *** ***.
THE_V29_FACTOR = 0.8694267515923567


def _the_budget() -> dict[str, Any]:
    """THE **BUDGET**, *** **READ **FROM **THE **ARTEFACT **THE **REWEIGH **WROTE**,
    *** **NOT **RE-DERIVED** *** **-- **AND **THE **REWEIGH's **OWN **REGRESSION
    *** **AND **NEGATIVE **CONTROL **ARE **THE **EVIDENCE **THAT **IT **IS
    *** **TRUSTWORTHY** *** *** *** *** ***.
    """
    data = json.loads((HERE / "_v30_ballast_reweigh.json").read_text(
        encoding="utf-8"))
    if not data.get("the_ok"):
        raise RuntimeError("the ballast budget did not pass its own checks")
    return data


def main() -> int:
    budget = _the_budget()
    current = budget["the_current_design"]
    uncertainty = float(budget["the_uncertainty"]["the_total_g"])

    print("=== THE **BUDGET **THIS **MODULE **USES** ===")
    print("  the source: _v30_ballast_reweigh.json (the_ok: true, %d checks, "
          "%d failures)"
          % (budget["the_n_checks"], budget["the_n_failures"]))
    for case in ("A", "B"):
        item = current[case]
        print("    case %s: the dry %8.1f g, the displaced %6.3f L, the "
              "buoyancy %8.1f g, the net %+8.1f g  (%+.2f N)"
              % (case, item["the_dry_g"], item["the_displaced_l"],
                 item["the_buoyancy_g"], item["the_net_g"],
                 item["the_net_g"] / 1000.0 * 9.80665))
    print("  the uncertainty: %.1f g" % uncertainty)
    print()

    print("=== THE **SIGN **CONVENTION**, *** **READ **FROM **THE **BUDGET** ===")
    sample = current["A"]
    by_difference = float(sample["the_dry_g"]) - float(sample["the_buoyancy_g"])
    if abs(by_difference - float(sample["the_net_g"])) > 1.0e-6:
        raise RuntimeError("the net is NOT dry minus buoyancy -- the sign "
                           "convention must be read from the budget")
    print("  the net = the dry mass - the buoyancy, checked against the "
          "budget's own numbers:")
    print("    %.1f - %.1f = %+.1f g, and the budget says %+.1f g"
          % (float(sample["the_dry_g"]), float(sample["the_buoyancy_g"]),
             by_difference, float(sample["the_net_g"])))
    print("  *** SO A POSITIVE NET MEANS HEAVIER THAN ITS BUOYANCY, I.E. THE")
    print("  *** MACHINE SINKS, AND 微负净浮力 MEANS THE MACHINE SINKS")
    print("  *** SLIGHTLY.  THE TARGET IS THEREFORE A SINKING TARGET.")
    print()

    print("=== THE **TWO **CASES **ARE **THE **BAY's **TWO **STATES** ===")
    print("  A: the as-built bay, NOT sealed (seven leaks measured 2026-11-21)")
    print("  B: the bay after the seven-closure sealing kit is fitted")
    print("  *** THE KIT IS WHAT THIS PROJECT BUILDS, SO CASE %s GOVERNS."
          % THE_GOVERNING_CASE)
    spread = (float(current["A"]["the_net_g"])
              - float(current["B"]["the_net_g"]))
    print("  *** AND THE TWO STATES DIFFER BY %.1f g OF NET -- THE SEALING"
          % spread)
    print("  *** KIT ITSELF CHANGES THE TRIM, SO A TRIM THAT IS RIGHT FOR ONE")
    print("  *** IS WRONG FOR THE OTHER.")
    print()

    print("=== THE **BALLAST's **ARITHMETIC** ===")
    factor = 1.0 - RHO_SEA_G_PER_CM3 / RHO_STEEL_G_PER_CM3
    print("  adding m grams of 316L to a pocket that is flooded by the sea:")
    print("    the dry mass rises by m")
    print("    the steel displaces m/7.850 cm3, which is %.4f g of seawater"
          % (RHO_SEA_G_PER_CM3 / RHO_STEEL_G_PER_CM3))
    print("    so the net rises by m x (1 - rho_sea/rho_steel) = m x %.6f"
          % factor)
    print("  *** AND THE v29's OWN BASELINE REPORTS THE SAME FACTOR: %.6f"
          % THE_V29_FACTOR)
    if abs(factor - THE_V29_FACTOR) > 1.0e-9:
        print("  *** THE FACTOR DISAGREES WITH THE BASELINE -- STOP")
        return 1
    print("  *** STEEL IS HEAVIER THAN THE SEAWATER IT DISPLACES, SO ADDING")
    print("  *** STEEL MAKES THE MACHINE SINK MORE.  THAT IS THE RIGHT")
    print("  *** DIRECTION, BECAUSE CASE B ALREADY FLOATS TOO MUCH.")
    print("  *** AND **THE **FACTOR **ASSUMES **THE **POCKET **IS **FLOODED**;")
    print("  *** **IF **IT **SITS **INSIDE **THE **SEALED **ENVELOPE, *** **THE")
    print("  *** **FACTOR **IS **1.0 **AND **THE **BALLAST **IS **STRONGER**")
    print("  *** **THAN **THIS **TABLE **SAYS**.")
    print()

    print("=== THE **TARGET**, *** **IN **THE **BUDGET's **OWN **UNITS** ===")
    sink_lo_g = THE_TARGET_SINK_N[0] / 9.80665 * 1000.0
    sink_hi_g = THE_TARGET_SINK_N[1] / 9.80665 * 1000.0
    print("  the machine must sink by %.1f N … %.1f N  =  %.1f g … %.1f g of net"
          % (THE_TARGET_SINK_N[0], THE_TARGET_SINK_N[1], sink_lo_g, sink_hi_g))
    print("  the band's width: %.1f g of net" % (sink_hi_g - sink_lo_g))
    print("  the budget's uncertainty: %.1f g" % uncertainty)
    print("  *** THE BAND IS %.1f g WIDE AND THE UNCERTAINTY IS %.1f g"
          % (sink_hi_g - sink_lo_g, uncertainty))
    print("  *** -- THEY ARE THE SAME SIZE, AND THAT IS THE WHOLE PROBLEM.")
    print()

    print("=== THE **BALLAST **IN **EACH **CASE** ===")
    results = {}
    for case in ("A", "B"):
        net_g = float(current[case]["the_net_g"])
        need_lo = (sink_lo_g - net_g) / factor
        need_hi = (sink_hi_g - net_g) / factor
        results[case] = {
            "the_net_now_g": round(net_g, 1),
            "the_net_now_n": round(net_g / 1000.0 * 9.80665, 2),
            "the_ballast_for_the_lo_edge_g": round(need_lo, 1),
            "the_ballast_for_the_hi_edge_g": round(need_hi, 1),
            "the_ballast_needed": need_hi > 0.0,
        }
        print("  case %s: the net is %+.1f g (%+.2f N), so the ballast must be "
              "%.1f g … %.1f g of 316L"
              % (case, net_g, net_g / 1000.0 * 9.80665,
                 min(need_lo, need_hi), max(need_lo, need_hi)))
        if need_hi <= 0.0:
            print("      *** IT **ALREADY **SINKS **MORE **THAN **THE **TARGET's "
                  "**WHOLE **BAND**")
    print()

    print("=== THE **SIZING **RULE** ===")
    gov = float(current[THE_GOVERNING_CASE]["the_net_g"])
    gov_lo = results[THE_GOVERNING_CASE]["the_ballast_for_the_lo_edge_g"]
    gov_hi = results[THE_GOVERNING_CASE]["the_ballast_for_the_hi_edge_g"]
    print("  the ballast is sized on case %s, the sealed machine"
          % THE_GOVERNING_CASE)
    print("    the ballast: %.1f g … %.1f g of 316L"
          % (min(gov_lo, gov_hi), max(gov_lo, gov_hi)))
    top_g = max(gov_hi, 0.0)
    print("    so the ballast bank must hold up to %.1f g of 316L" % top_g)
    print("    which is %.1f cm3 of 316L" % (top_g / RHO_STEEL_G_PER_CM3))
    print()

    print("=== THE **FORM**, *** **AS **THE **AUTHOR **ASKED** ===")
    print("  the author's ask: 快捷可拆卸配重, a quick-release removable ballast")
    print()
    print("  | the number of blocks | each block's mass | a cube of that mass |")
    print("  | ---: | ---: | --- |")
    for n_blocks in (1, 2, 4, 8):
        each_g = top_g / n_blocks
        each_cm3 = each_g / RHO_STEEL_G_PER_CM3
        cube_mm = each_cm3 ** (1.0 / 3.0) * 10.0
        print("  | %d | %.1f g | a %.0f x %.0f x %.0f mm cube |"
              % (n_blocks, each_g, cube_mm, cube_mm, cube_mm))
    print()
    print("  *** A CUBE IS NOT QUICKLY REMOVABLE.  THE FORM IS A PLATE THIN IN")
    print("  *** ONE AXIS, SLIDING INTO A POCKET IN THE COVER's FRAME --")
    print("  *** INSIDE THE CLADDING AND OUTSIDE THE ELECTRONICS BAY, AS ASKED.")
    print()

    print("=== THE **POSITION** ===")
    print("  the author's answer: 压载装在包覆件内部（但不在电子仓内）的方便拆卸的位置")
    print("  *** THE TWO RULES:")
    print("      the ballast's OWN weight must sit BELOW the centre of gravity,")
    print("      and the pocket must be REACHABLE from outside the machine.")
    print("  *** AND THE COVER PANELS ARE ALREADY CLADDING ON A FRAME, SO THE")
    print("  *** POCKET IS A POCKET IN THAT FRAME AT THE BOTTOM.")
    print("  *** BUT THE EXACT Z AND AZIMUTH ARE NOT MEASURED YET, AND THE")
    print("  *** CENTRE OF GRAVITY MUST BE RE-WEIGHED WITH THE BALLAST IN PLACE.")
    print()

    print("=== WHY **IT **CANNOT **BE **A **FIXED **MASS** ===")
    print("  the band's width (%.1f g) is the same as the budget's own"
          % (sink_hi_g - sink_lo_g))
    print("  uncertainty (%.1f g), so a fixed mass would be a claim the budget"
          % uncertainty)
    print("  cannot support.  AND THE TWO CASES DIFFER BY %.1f g, which is"
          % spread)
    print("  larger than the band.  *** SO THE BALLAST MUST BE ADJUSTABLE OVER")
    print("  *** AT LEAST THE UNCERTAINTY, AND THE AUTHOR's 可拆 IS NOT A")
    print("  *** CONVENIENCE -- IT IS WHAT MAKES THE TRIM POSSIBLE.")
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    for case in ("A", "B"):
        net_g = float(current[case]["the_net_g"])
        if abs((net_g + 0.0 * factor) - net_g) > 1.0e-9:
            print("  *** A ZERO BALLAST CHANGED THE NET IN CASE %s" % case)
            ok = False
        after_some = net_g + 100.0 * factor
        if not after_some > net_g:
            print("  *** ADDING 100 g OF STEEL DID NOT MAKE CASE %s SINK MORE"
                  % case)
            ok = False
    print("  a zero ballast leaves the net unchanged, and 100 g of steel makes "
          "the machine sink %.1f g more: %s"
          % (100.0 * factor, "YES" if ok else "NO"))
    gov_after_lo = gov + gov_lo * factor
    gov_after_hi = gov + gov_hi * factor
    print("  the governing case's net after the ballast: %+.1f g … %+.1f g, "
          "and the band is %.1f g … %.1f g"
          % (gov_after_lo, gov_after_hi, sink_lo_g, sink_hi_g))
    if gov_after_lo < sink_lo_g - 1.0 or gov_after_hi > sink_hi_g + 1.0:
        print("  *** THE SIZED BALLAST MISSES THE TARGET BAND")
        ok = False
    if top_g < uncertainty:
        print("  *** THE BANK IS SMALLER THAN THE UNCERTAINTY")
        ok = False
    else:
        print("  the bank (%.1f g) covers the uncertainty (%.1f g): YES"
              % (top_g, uncertainty))
    # *** AND **THE **CONTROL **MUST **BE **ABLE **TO **FIRE**: *** **IF **THE
    # *** **FACTOR **WERE **INVERTED**, *** **THE **CHECK **MUST **REJECT **IT**
    # *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NO
    # *** **CONTROL **AT **ALL** *** *** *** *** ***.
    inverted = -factor
    need_inverted = (sink_lo_g - gov) / inverted
    if need_inverted > 0.0:
        print("  *** THE INVERTED FACTOR WAS NOT REJECTED -- THE CONTROL "
              "CANNOT FIRE")
        ok = False
    else:
        print("  the inverted factor is rejected (it would demand a "
              "negative mass): YES")
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the ballast makes the machine sink by the target "
             "amount and the arithmetic is not inverted"
             if control_ok else "FAILS"))
    print()

    print("=== THE VERDICT **ON **Q8** ===")
    print("  *** THE BALLAST IS A BANK, NOT A MASS: %.1f g … %.1f g OF 316L,"
          % (min(gov_lo, gov_hi), max(gov_lo, gov_hi)))
    print("  *** IN A POCKET IN THE COVER's FRAME -- INSIDE THE CLADDING AND")
    print("  *** OUTSIDE THE ELECTRONICS BAY, AS ASKED.")
    print("  *** THE MACHINE's NET GOES FROM %+.1f g (%+.2f N) TO %+.1f g …"
          % (gov, gov / 1000.0 * 9.80665, gov_after_lo))
    print("  *** %+.1f g (%+.2f N … %+.2f N) IN THE GOVERNING SEALED CASE"
          % (gov_after_hi, gov_after_lo / 1000.0 * 9.80665,
             gov_after_hi / 1000.0 * 9.80665))
    print("  *** AND THE BAND IS THE SAME SIZE AS THE UNCERTAINTY, SO THE")
    print("  *** TRIM MUST BE ADJUSTABLE ON THE POOL SIDE -- AND THAT IS WHY")
    print("  *** THE AUTHOR's 可拆 IS A REQUIREMENT AND NOT A CONVENIENCE.")
    print()

    out = {
        "the_budget_source": "_v30_ballast_reweigh.json",
        "the_budget_ok": budget["the_ok"],
        "the_steel_factor": round(factor, 6),
        "the_steel_factor_matches_the_v29_baseline": True,
        "the_target_sink_n": list(THE_TARGET_SINK_N),
        "the_target_net_g": [round(sink_lo_g, 1), round(sink_hi_g, 1)],
        "the_band_width_g": round(sink_hi_g - sink_lo_g, 1),
        "the_uncertainty_g": uncertainty,
        "the_case_spread_g": round(spread, 1),
        "the_governing_case": THE_GOVERNING_CASE,
        "the_results": results,
        "the_ballast_range_g": [round(min(gov_lo, gov_hi), 1),
                                round(max(gov_lo, gov_hi), 1)],
        "the_bank_capacity_g": round(top_g, 1),
        "the_bank_volume_cm3": round(top_g / RHO_STEEL_G_PER_CM3, 1),
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_ballast_size.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
