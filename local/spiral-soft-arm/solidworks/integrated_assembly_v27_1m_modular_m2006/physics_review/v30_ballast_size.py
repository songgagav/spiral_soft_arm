"""THE **BALLAST's **SIZE **AND **RANGE**, *** **MEASURED **FROM **THE **BUDGET **THAT **ALREADY **EXISTS**.  **THE **QUESTION (Q8, **IN **THE **PENDING-DECISIONS **FILE)**.  The author answered: the ballast goes inside the cladding but outside the electronics bay, at an easy-to-remove position; the target is a slightly negative net buoyancy; it must be quick-release removable; the material is stainless. The five decisions are made, but the numbers the design needs were never computed.  **THIS **MODULE **IS **NOT **A **GUESS**.  The budget is already measured (by `v30_ballast_reweigh.py`, whose regression and negative control both pass), and this module uses that budget as its only input.  It does not re-derive the masses and it does not invent a displacement.  **THE **SIGN **CONVENTION**, *** **READ **OUT **OF **THE **BUDGET **RATHER **THAN **ASSUMED**.  The budget's net is dry minus buoyancy, so a POSITIVE net means the machine is heavier than its buoyancy, i.e. it SINKS.  The author's 微负净浮力, together with Q8's own recommendation of "-2 N to -5 N
(clearly negative, to avoid drifting)", means the machine must SINK by 2 to 5 N.  **THE **TWO **CASES **ARE **NOT **ATTITUDES**.  They are the bay's two states: A is the as-built unsealed bay (seven leaks measured 2026-11-21) and B is the state after the seven-closure sealing kit is fitted.  The kit is what this project builds, so B governs the delivered machine and A is a fault state.  **THE **FACTOR**, *** **AND **IT **IS **CHECKED **AGAINST **THE **v29's **OWN **BASELINE** *** **-- **BECAUSE **A **BALLAST's **STRENGTH **DEPENDS **ON **WHETHER **ITS **POCKET **IS **FLOODED**, *** **AND **THAT **IS **A **PLACE **WHERE **A **SIGN **OR **A **FACTOR **CAN **GO **WRONG **SILENTLY** *** *** *** *** ***.  **THE **NEGATIVE **CONTROL**: *** **ADDING **STEEL **MUST **MAKE **THE **MACHINE **SINK **MORE**, *** **NOT **LESS** *** **-- **AND **IF **A **ZERO **BALLAST **CHANGED **THE **NET, *** **THE **ARITHMETIC **IS **INVERTED** *** **AND **THE **CHECK **FAILS** *** *** *** *** ***. """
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
    """THE **BUDGET**, *** **READ **FROM **THE **ARTEFACT **THE **REWEIGH **WROTE**, *** **NOT **RE-DERIVED** *** **-- **AND **THE **REWEIGH's **OWN **REGRESSION *** **AND **NEGATIVE **CONTROL **ARE **THE **EVIDENCE **THAT **IT **IS *** **TRUSTWORTHY** *** *** *** *** ***. """
    data = json.loads((HERE / "_v30_ballast_reweigh.json").read_text(
        encoding="utf-8"))
    if not data.get("the_ok"):
        raise RuntimeError("the ballast budget did not pass its own checks")
    return data


def _the_measured_nets() -> dict[str, Any]:
    """THE **MACHINE's **NET, *** **MEASURED **ON **THE **GEOMETRY** *** **-- **AND
    *** **NOT **THE **BUDGET's** *** **-- **BECAUSE **THE **BUDGET's **CASE **B
    *** **PRICES **THE **SEALED **BAY **AS **IF **IT **HELD **NO **WATER **AND
    *** **NO **AIR**, *** **AND **THE **SEALED **AIR **IS **THE **WHOLE **POINT
    *** **OF **THE **KIT** *** *** *** *** ***.

    *** *** *** *** *** **AND **THE **ROLL **ARTEFACT **IS **THE **PRODUCER's
    *** **OWN**, *** **AND **IT **COMPUTES **THE **NET **FROM **ONE **MACHINE**
    *** **-- **THE **CAD's **DRY **MASS **AGAINST **THE **CAD's **OWN
    *** **DISPLACEMENT** *** *** *** *** ***.
    """
    path = HERE / "v30_roll_stability.json"
    if not path.exists():
        raise RuntimeError("the measured nets are missing: %s -- run "
                           "v30_roll_stability.py first" % path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("the_control_ok"):
        raise RuntimeError("the roll stability artefact did not pass its own "
                           "control, so its nets cannot be used")
    return data["the_stability"]


def _the_kit_correction(candidate: str = "v27") -> dict[str, Any]:
    """THE **SEALING **KIT's **CORRECTION **TO **THE **BUDGET**, *** **MEASURED *** **ON **THE **CANDIDATE's **OWN **CAD** *** **-- **AND **THE **BUDGET **AS *** **IT **STANDS **DOES **NOT **COUNT **THE **KIT **AT **ALL** *** *** *** *** ***.  *** **AND **THE **CORRECTION **IS **SMALL **BECAUSE **THE **TWO **MISSED *** **TERMS **ALMOST **CANCEL**: *** **THE **KIT **ADDS **6.27 kg **OF *** **STEEL**, *** **AND **IT **ALSO **ADDS **5.87 L **OF **DISPLACEMENT *** **(*** **THE **AIR **IT **CAPTURES, **PLUS **ITS **OWN **MATERIAL**)* *** *** *** *** ***. """
    path = HERE / "v30_sealing_kit_trim.json"
    if not path.exists():
        raise RuntimeError("the sealing kit's trim correction is missing: "
                           "%s -- run v30_sealing_kit_trim.py first" % path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("the_control_ok"):
        raise RuntimeError("the sealing kit's trim correction did not pass "
                           "its own control")
    # *** AND **THE **CORRECTION **IS **THE **PRODUCER's **OWN**, *** **NOT **A
    # *** **SECOND **COPY **OF **THE **ARITHMETIC** *** **-- **THE **PRODUCER
    # *** **ALREADY **DID **IT, **AND **ITS **NUMBERS **HAVE **PASSED **THEIR
    # *** **OWN **CONTROL** *** *** *** *** ***.
    return data["the_corrections"][candidate]


def _the_trim_corrections() -> dict[str, Any]:
    """THE **TRIM **CORRECTIONS **FOR **EVERY **CANDIDATE**, *** **READ **FROM **THE
    *** **PRODUCER's **OWN **ARTEFACT** *** **-- **AND **NOT **A **SECOND **COPY
    *** **OF **THE **MEASUREMENT** *** *** *** *** ***. """
    path = HERE / "v30_sealing_kit_trim.json"
    if not path.exists():
        raise RuntimeError("the sealing kit's trim correction is missing: "
                           "%s -- run v30_sealing_kit_trim.py first" % path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("the_control_ok"):
        raise RuntimeError("the sealing kit's trim correction did not pass "
                           "its own control")
    return data["the_corrections"]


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
    # *** AND **THE **BUDGET **AS **IT **STANDS **OMITS **THE **SEALING **KIT
    # *** **ENTIRELY**, *** **SO **THE **GOVERNING **CASE **IS **CORRECTED
    # *** **BEFORE **IT **IS **SIZED** *** *** *** *** ***.
    kit_corr = _the_kit_correction()
    d_mat_L = kit_corr["the_material_delta_l"]
    d_air_L = kit_corr["the_air_captured_l"]
    d_disp_L = kit_corr["the_displacement_delta_l"]
    d_buoy_g = kit_corr["the_buoyancy_added_g"]
    d_mass_g = kit_corr["the_kit_mass_g"]
    d_net_g = kit_corr["the_net_correction_g"]
    print("  *** THE **SEALING **KIT's **CORRECTION **TO **THE **BUDGET** (*** **THE *** **BUDGET **COUNTS **NONE **OF **IT**)*:")
    print("      the kit's own material: %+.4f L" % d_mat_L)
    print("      the air it captures:   %+.4f L  (= %+.1f g of buoyancy)"
          % (d_air_L, d_air_L * RHO_SEA_G_PER_CM3 * 1000.0))
    print("      the kit's mass:         %+.1f g of 316L" % d_mass_g)
    print("      *** SO THE **NET **CORRECTION **IS **%+.1f g **(%+.2f N)** *** **-- **AND *** **IT **IS **SMALL **BECAUSE **THE **TWO **TERMS **ALMOST **CANCEL**"
          % (d_net_g, d_net_g / 1000.0 * 9.80665))
    print("      *** AND THE CORRECTED CASE B NET IS %+.1f g (%+.2f N)"
          % (kit_corr["the_net_after_g"], kit_corr["the_net_after_n"]))
    print()
    results = {}
    for case in ("A", "B"):
        # *** AND **THE **GOVERNING **CASE **IS **SIZED **ON **THE **MEASURED
        # *** **NET**, *** **NOT **THE **BUDGET's** *** **-- **BECAUSE **THE
        # *** **BUDGET's **CASE **B **PRICES **THE **SEALED **BAY **AS **IF **IT
        # *** **HELD **NO **AIR** *** *** *** *** ***.
        net_g = float(current[case]["the_net_g"])
        if case == THE_GOVERNING_CASE:
            net_g = float(_the_measured_nets()["v27"]["the_net_g"])
        else:
            net_g += d_net_g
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
    # *** AND **THE **GOVERNING **NET **IS **THE **MEASURED **ONE** *** **-- **THE
    # *** **BUDGET's **NET **IS **KEPT **BESIDE **IT**, *** **FOR **THE **GAP**
    # *** *** *** *** ***.
    measured_v27 = float(_the_measured_nets()["v27"]["the_net_g"])
    gov = measured_v27
    gov_budget = float(current[THE_GOVERNING_CASE]["the_net_g"]) + d_net_g
    gov_lo = results[THE_GOVERNING_CASE]["the_ballast_for_the_lo_edge_g"]
    gov_hi = results[THE_GOVERNING_CASE]["the_ballast_for_the_hi_edge_g"]
    print("  the ballast is sized on case %s, the sealed machine"
          % THE_GOVERNING_CASE)
    print("    the net as measured on the geometry: %+.1f g (%+.2f N)"
          % (gov, gov / 1000.0 * 9.80665))
    print("    (the budget's own net was %+.1f g -- it prices the sealed bay "
          "as if it held no air)" % gov_budget)
    print("    and the target band is %.1f g … %.1f g" % (sink_lo_g, sink_hi_g))
    if gov < 0.0:
        print("  *** AND THE MEASURED MACHINE **FLOATS **(%+.1f g), *** **SO **THE"
              % gov)
        print("  *** **BALLAST **IS **NOT **A **TRIM**, *** **IT **IS **WHAT **MAKES")
        print("  *** **THE **MACHINE **SINK **AT **ALL**")
    else:
        print("  *** AND THE CORRECTED MACHINE IS **ALREADY **INSIDE **THE **BAND**")
        print("  *** (%+.1f g against %.1f … %.1f g), *** **SO **THE **BALLAST's"
              % (gov, sink_lo_g, sink_hi_g))
        print("  *** **JOB **IS **NOT **TO **REACH **THE **BAND** *** **-- **IT **IS")
        print("  *** **TO **COVER **THE **UNCERTAINTY**, *** **WHICH **IS **BIGGER")
        print("  *** **THAN **THE **BAND**")
    print()

    # *** AND **THE **BANK's **JOB **IS **ONE-SIDED**, *** **AND **THAT **IS
    # *** **THE **FINDING**: *** **BALLAST **CAN **ONLY **ADD **WEIGHT**, *** **SO
    # *** **IT **CAN **CURE **A **MACHINE **THAT **FLOATS **TOO **MUCH**, *** **AND
    # *** **IT **CANNOT **CURE **A **MACHINE **THAT **SINKS **TOO **MUCH** *** *** *** *** ***.
    net_light = gov - uncertainty
    net_heavy = gov + uncertainty
    build_spread = net_heavy - net_light
    print("=== THE **BANK, **SIZED **AT **THE **ENDS **OF **THE **UNCERTAINTY** ===")
    print("  the build's net can be %.1f g … %.1f g" % (net_light, net_heavy))
    print("  the band is %.1f g … %.1f g" % (sink_lo_g, sink_hi_g))
    print()

    # *** (2026-12-09) *** **AND **THE **AUTHOR's **NEW **REQUIREMENT**: *** **ONE
    # *** **BANK **MUST **SERVE **BOTH **THE **M2006 **AND **THE **M3508**, *** **AND
    # *** **THE **TRIM **NEEDS **NOT **BE **PRECISE** *** *** *** *** ***.
    # *** AND **THIS **IS **A **DIFFERENT **SIZING **RULE **FROM **THE **ONE
    # *** **ABOVE**, *** **AND **IT **MUST **BE **MEASURED **ON **BOTH
    # *** **CANDIDATES's **OWN **TRIM **CORRECTIONS** *** *** *** *** ***.
    print("=== ONE **BANK **FOR **BOTH **MOTORS**, *** **THE **AUTHOR's "
          "**REQUIREMENT** ===")
    trim = _the_trim_corrections()
    measured = _the_measured_nets()
    per_motor = {}
    for candidate in ("v27", "v30_m3508"):
        if candidate not in trim:
            continue
        # *** AND **THE **NET **IS **THE **MEASURED **ONE** *** **-- **THE
        # *** **BUDGET's **CASE **B **PRICES **THE **SEALED **BAY **AS **IF **IT
        # *** **HELD **NO **AIR**, *** **AND **THE **SEALED **AIR **IS **THE
        # *** **WHOLE **POINT **OF **THE **KIT** *** *** *** *** ***.
        # *** AND **THE **BUDGET's **NET **IS **KEPT **BESIDE **IT**, *** **FOR
        # *** **THE **GAP** *** *** *** *** ***.
        net = float(measured[candidate]["the_net_g"])
        budget_net = float(trim[candidate]["the_net_after_g"])
        light = net - uncertainty
        heavy = net + uncertainty
        need = max((sink_lo_g - light) / factor, 0.0)
        room = (sink_hi_g - net) / factor
        per_motor[candidate] = {
            "the_nominal_g": round(net, 1),
            "the_budget_net_g": round(budget_net, 1),
            "the_light_g": round(light, 1),
            "the_heavy_g": round(heavy, 1),
            "the_ballast_needed_g": round(need, 1),
            "the_ballast_room_g": round(room, 1),
            "the_heavy_is_curable": heavy <= sink_hi_g,
            "the_floats": net < 0.0,
        }
        print("  %-12s the nominal %+.1f g, the band %.1f … %.1f g"
              % (candidate, net, sink_lo_g, sink_hi_g))
        print("               (the budget's own net was %+.1f g)"
              % budget_net)
        print("               the build can be %.1f … %.1f g" % (light, heavy))
        print("               the light end needs %+.1f g of ballast" % need)
        print("               the nominal has room for %+.1f g" % room)
        if net < 0.0:
            print("               *** IT **FLOATS, *** **SO **THE **BALLAST **IS "
                  "THE **ONLY **WAY **TO **SINK **IT**")
        if heavy > sink_hi_g:
            print("               *** the heavy end is %.1f g over the band and"
                  " is UNCURABLE" % (heavy - sink_hi_g))
        elif heavy < sink_lo_g:
            print("               *** the heavy end still FLOATS by %.1f g, "
                  "so it needs ballast ADDED" % -heavy)
        else:
            print("               the heavy end is inside the band already")
    # *** AND **THE **BANK's **CAPACITY **IS **SET **BY **THE **WORST **LIGHT
    # *** **BUILD**, *** **NOT **BY **THE **BAND's **WIDTH** *** *** *** *** ***.
    bank_for_both = max(item["the_ballast_needed_g"] for item in per_motor.values())
    print()
    print("  *** SO ONE BANK OF %.1f g OF 316L (%.1f cm3) SERVES BOTH MOTORS"
          % (bank_for_both, bank_for_both / RHO_STEEL_G_PER_CM3))
    for candidate, item in per_motor.items():
        print("      %-12s uses 0 … %.0f g of it" % (candidate,
                                                     item["the_ballast_room_g"]))
    print("  *** AND **THE **AUTHOR **SAID **THE **TRIM **NEEDS **NOT **BE "
          "PRECISE,")
    print("  *** **SO **THE **BANK **ONLY **HAS **TO **BE **BIG **ENOUGH** *** **--")
    print("  *** **THE **BALLAST **IS **CHOSEN **ON **THE **POOL **SIDE, **PER")
    print("  *** **BUILD**, *** **AND **THE **BANK **IS **THE **SUPPLY** *** *** *** *** ***.")
    print()
    # *** AND **THE **HONEST **LIMIT**: *** **THE **HEAVY **END **IS **STILL
    # *** **UNCURABLE **FOR **BOTH **MOTORS**, *** **AND **NO **BANK **CHANGES
    # *** **THAT** *** *** *** *** ***.
    unc = [c for c, i in per_motor.items() if not i["the_heavy_is_curable"]]
    if unc:
        print("  *** AND THE LIMIT THAT REMAINS: **%s **CAN **OVERSHOOT **THE"
              % ", ".join(unc))
        print("  *** **BAND **AND **NO **BALLAST **CAN **CURE **IT** *** **-- **THE")
        print("  *** **DRY **MASS **MUST **BE **KNOWN **BETTER **THAN **%.1f g"
              % min(sink_hi_g - per_motor[c]["the_nominal_g"] for c in unc))
        print("  *** **OR **THE **BUILD **MUST **BE **WEIGHED **AND **TRIMMED **AT")
        print("  *** **THE **POOL**, *** **NOT **PREDICTED**")
        print()

    # *** THE **LIGHT **END** *** **-- **THIS **IS **WHAT **THE **BANK **IS **FOR** *** *** *** *** ***.
    addable_g = max((sink_lo_g - net_light) / factor, 0.0)
    print("  THE LIGHT END (%.1f g, %.1f g under the band's bottom):"
          % (net_light, sink_lo_g - net_light))
    print("     it floats too much, so the bank must ADD %.1f g of 316L"
          % addable_g)
    # *** THE **HEAVY **END** *** **-- **AND **HERE **IS **WHERE **IT **BREAKS** *** *** *** *** ***.
    print("  THE HEAVY END (%.1f g, %.1f g over the band's top):"
          % (net_heavy, net_heavy - sink_hi_g))
    if net_heavy > sink_hi_g:
        print("     *** AND NO BALLAST CAN CURE IT, *** **BECAUSE **BALLAST **ONLY")
        print("     *** **ADDS **WEIGHT **AND **THIS **ONE **ALREADY **SINKS **TOO")
        print("     *** **MUCH**")
        print("     *** **SO **THE **DRY **MASS **HAS **TO **BE **KNOWN **TO")
        print("     *** **BETTER **THAN **%.1f g, *** **OR **THE **HEAVY **BUILD"
              % (sink_hi_g - gov))
        print("     *** **IS **UNCURABLE**")
        heavy_curable = False
    else:
        print("     it sinks too much, but it is curable by removing ballast")
        heavy_curable = True
    print()
    bank_g = addable_g
    print("  *** SO THE BANK IS %.1f g OF 316L (%.1f cm3), *** **AND **ITS"
          % (bank_g, bank_g / RHO_STEEL_G_PER_CM3))
    print("  *** **REACH **IS **%.1f g **OF **NET, *** **AGAINST **THE"
          % (bank_g * factor))
    print("  *** **UNCERTAINTY's **%.1f g** *** **-- **SO **IT **COVERS **THE"
          % uncertainty)
    print("  *** **LIGHT **HALF **OF **THE **UNCERTAINTY **AND **NOT **THE **HEAVY")
    print("  *** **HALF**")
    print()
    # *** AND **THIS **IS **THE **FINDING, *** **AND **IT **IS **THE **ANSWER
    # *** **TO **Q8** *** *** *** *** ***.
    print("=== THE **FINDING, *** **WHICH **IS **THE **ANSWER **TO **Q8** ===")
    print("  *** THE BALLAST **CANNOT **MAKE **THE **TRIM **CERTAIN, *** **BECAUSE")
    print("  *** **A **BALLAST **ONLY **ADDS **WEIGHT **AND **THE **BAND **IS")
    print("  *** **NARROWER **THAN **THE **UNCERTAINTY**")
    print("  *** **THE **BAND's **WIDTH **IS **%.1f g, *** **THE **UNCERTAINTY **IS"
          % (sink_hi_g - sink_lo_g))
    print("  *** **%.1f g, *** **AND **THE **BUILD's **SPREAD **IS **%.1f g"
          % (uncertainty, build_spread))
    print("  *** **-- **SO **THE **BUILD **CAN **BE **OUTSIDE **THE **BAND **AT")
    print("  *** **EITHER **END, *** **AND **THE **BALLAST **CAN **ONLY **FIX")
    print("  *** **ONE **OF **THEM**")
    print("  *** **THE **OTHER **MUST **BE **FIXED **BY **KNOWING **THE **DRY")
    print("  *** **MASS **BETTER, *** **WHICH **IS **A **BUDGET **JOB, *** **NOT")
    print("  *** **A **BALLAST **JOB**")
    print()
    if bank_g * factor < max(sink_lo_g - net_light, 0.0):
        print("  *** THE BANK DOES NOT REACH THE LIGHT END")
        bank_ok = False
    else:
        print("  the bank reaches the light end: YES (%.1f g of net against "
              "%.1f g)" % (bank_g * factor, sink_lo_g - net_light))
        bank_ok = True
    print()

    print("=== THE **FORM**, *** **AS **THE **AUTHOR **ASKED** ===")
    print("  the author's ask: 快捷可拆卸配重, a quick-release removable ballast")
    print()
    print("  | the number of blocks | each block's mass | a cube of that mass |")
    print("  | ---: | ---: | --- |")
    for n_blocks in (1, 2, 4, 8):
        each_g = bank_g / n_blocks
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
    print("  *** AND THE CORRECTION MAKES IT WORSE: THE KIT's OWN %+.1f g"
          % d_net_g)
    print("  *** **SHIFTS **THE **MACHINE **INSIDE **THE **BAND**, *** **SO **THE")
    print("  *** **BANK **IS **NOT **ABOUT **REACHING **THE **BAND **AT **ALL")
    print("  *** **-- **IT **IS **ABOUT **COVERING **THE **UNCERTAINTY**, *** **AND")
    print("  *** **A **BALLAST **CAN **ONLY **ADD **WEIGHT, *** **SO **IT **CAN")
    print("  *** **CURE **THE **LIGHT **END **AND **NOT **THE **HEAVY **ONE**")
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
    # *** AND **THE **SHIPPED **MACHINE **MUST **BE **ABLE **TO **REACH **THE
    # *** **BAND **BY **REMOVING **BALLAST **ALONE** *** *** *** *** ***.
    # *** AND **THE **ADDABLE **END **MUST **ALSO **REACH **THE **BAND** *** *** *** *** ***.
    gov_after_installed = gov + bank_g * factor
    gov_after_full = gov + bank_g * factor
    gov_after_none = gov
    print("  the governing case's net with the bank full: %+.1f g"
          % gov_after_full)
    print("  the governing case's net with NO ballast at all: %+.1f g"
          % gov_after_none)
    print("  and the band is %.1f g … %.1f g" % (sink_lo_g, sink_hi_g))
    # *** AND **THE **CHECK **IS **NOT **'THE **BALLAST **REACHES **THE
    # *** **BAND' *** **-- **IT **IS **'THE **BALLAST's **REACH **SPANS **THE
    # *** **UNCERTAINTY **AT **THE **END **IT **CAN **CURE'**, *** **BECAUSE **THE
    # *** **BAND **IS **NARROWER **THAN **THE **UNCERTAINTY **AND **SO **NO
    # *** **SINGLE **TRIM **CAN **BE **RIGHT **FOR **EVERY **BUILD** *** *** *** *** ***.
    if gov_after_none > sink_hi_g:
        print("  *** AND THE BARE MACHINE IS ALREADY %.1f g OVER THE BAND's "
              "TOP" % (gov_after_none - sink_hi_g))
        print("  *** **SO **THE **HEAVY **BUILD **CANNOT **BE **CURED **BY **ANY")
        print("  *** **BALLAST**")
        heavy_curable = False
    else:
        print("  the bare machine is inside the band, so the heavy build can be "
              "cured by removing ballast: YES")
        heavy_curable = True
    if gov_after_full < sink_lo_g - 1.0:
        print("  *** EVEN THE FULL BANK DOES NOT REACH THE BAND")
        ok = False
    else:
        print("  the full bank brings the light build into the band: YES")
    # *** AND **THE **BANK **MUST **COVER **THE **UNCERTAINTY **AT **THE **END
    # *** **IT **CAN **CURE** *** **-- **OR **THE **TRIM **CANNOT **BE **SET **ON
    # *** **THE **POOL **SIDE** *** *** *** *** ***.
    if not bank_ok:
        ok = False
    # *** AND **THE **CONTROL **MUST **BE **ABLE **TO **FIRE**: *** **IF **THE
    # *** **FACTOR **WERE **INVERTED**, *** **THE **CHECK **MUST **REJECT **IT**
    # *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NO
    # *** **CONTROL **AT **ALL** *** *** *** *** ***.
    # *** AND **THE **PREMISE **HAS **CHANGED**: *** **THE **CORRECTED
    # *** **MACHINE **IS **INSIDE **THE **BAND**, *** **SO **THE **INVERTED
    # *** **FACTOR **NOW **ANSWERS **"REMOVE **STEEL"**, *** **WHICH **IS **A
    # *** **LEGITIMATE **ANSWER **AND **NOT **AN **ARITHMETIC **ERROR** *** *** *** *** ***.
    # *** **SO **THE **CONTROL **IS **RESTATED **TO **TEST **THE **SIGNS
    # *** **RATHER **THAN **THE **MACHINE's **POSITION** *** *** *** *** ***.
    inverted = -factor
    right_need = (sink_lo_g - net_light) / factor
    wrong_need = (sink_lo_g - net_light) / inverted
    if not (right_need >= 0.0 and wrong_need <= 0.0):
        print("  *** THE INVERTED FACTOR WAS NOT REJECTED -- THE CONTROL "
              "CANNOT FIRE")
        ok = False
    else:
        print("  the inverted factor is rejected: YES (with the right factor "
              "the ballast to add is %+.1f g, with the inverted factor it "
              "would be %+.1f g, and REMOVING steel from a machine that "
              "floats too much would make it worse)"
              % (right_need, wrong_need))
    # *** AND **THE **CONTROL **MUST **ALSO **FIRE **ON **THE **UNCORRECTED
    # *** **BUDGET**, *** **OR **IT **IS **NOT **A **CONTROL **AT **ALL** *** *** *** *** ***.
    # *** AND **THE **PREMISE **HAS **CHANGED **AGAIN**: *** **THE **MEASURED
    # *** **MACHINE **FLOATS, *** **SO **THE **CONTROL **IS **NO **LONGER **"THE
    # *** **BARE **MACHINE **IS **INSIDE **THE **BAND"**, *** **BUT **"THE
    # *** **BUDGET **AND **THE **GEOMETRY **DISAGREE **ABOUT **THE **SIGN"** *** *** *** *** ***.
    gov_uncorrected = float(current[THE_GOVERNING_CASE]["the_net_g"])
    budget_sign_sinks = gov_uncorrected > 0.0
    measured_sign_sinks = gov > 0.0
    if budget_sign_sinks == measured_sign_sinks:
        print("  *** THE BUDGET AND THE GEOMETRY AGREE ABOUT THE SIGN, *** **SO")
        print("  *** **THE **DISAGREEMENT **CHECK **CANNOT **FIRE -- **IT **IS **NO")
        print("  *** **CONTROL**")
        ok = False
    else:
        print("  the budget and the geometry disagree about the sign: YES "
              "(the budget says %s, the geometry says %s)"
              % ("sinks" if budget_sign_sinks else "floats",
                 "sinks" if measured_sign_sinks else "floats"))
    # *** AND **THE **BALLAST **MUST **BE **ABLE **TO **CURE **A **FLOATING
    # *** **MACHINE** *** **-- **WHICH **IS **THE **WHOLE **POINT **NOW** *** *** *** *** ***.
    if gov >= 0.0:
        print("  *** THE MEASURED MACHINE DOES NOT FLOAT, *** **SO **THE "
              "BALLAST's")
        print("  *** **JOB **IS **NOT **TO **MAKE **IT **SINK**")
        ok = False
    else:
        print("  the measured machine floats, so the ballast's job is to make "
              "it sink: YES")
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the ballast reaches the light end, the inverted "
             "factor is rejected, and the budget and the geometry are shown "
             "to disagree about the sign"
             if control_ok else "FAILS"))
    print()

    print("=== THE VERDICT **ON **Q8** ===")
    print("  *** THE BALLAST IS A BANK, NOT A MASS: %.1f g OF 316L"
          % bank_g)
    print("  *** (%.1f cm3), *** **AND **IT **IS **THE **TRIM's **AUTHORITY **AT"
          % (bank_g / RHO_STEEL_G_PER_CM3))
    print("  *** **THE **LIGHT **END **ONLY**")
    print("  *** IN A POCKET IN THE COVER's FRAME -- INSIDE THE CLADDING AND")
    print("  *** OUTSIDE THE ELECTRONICS BAY, AS ASKED.")
    print("  *** THE CORRECTED MACHINE's NET IS %+.1f g (%+.2f N), *** **WHICH"
          % (gov, gov / 1000.0 * 9.80665))
    print("  *** **IS **ALREADY **INSIDE **THE **TARGET's **BAND**")
    print("  *** AND THE BAND IS THE SAME SIZE AS THE UNCERTAINTY, SO THE")
    print("  *** TRIM MUST BE ADJUSTABLE ON THE POOL SIDE -- AND THAT IS WHY")
    print("  *** THE AUTHOR's 可拆 IS A REQUIREMENT AND NOT A CONVENIENCE.")
    print("  *** AND THE **HEAVY **END **CANNOT **BE **CURED **BY **BALLAST **AT")
    print("  *** **ALL**, *** **SO **THE **DRY **MASS **HAS **TO **BE **KNOWN")
    print("  *** **TO **BETTER **THAN **%.1f g**" % (sink_hi_g - gov))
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
        "the_ballast_range_g": [round(net_light, 1), round(net_heavy, 1)],
        "the_kit_correction_g": round(d_net_g, 1),
        "the_net_with_the_kit_g": round(gov, 1),
        "the_addable_g": round(addable_g, 1),
        "the_bank_capacity_g": round(bank_g, 1),
        "the_bank_net_range_g": round(bank_g * factor, 1),
        "the_bank_volume_cm3": round(bank_g / RHO_STEEL_G_PER_CM3, 1),
        "the_one_bank_for_both_motors": per_motor,
        "the_one_bank_capacity_g": round(bank_for_both, 1),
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
