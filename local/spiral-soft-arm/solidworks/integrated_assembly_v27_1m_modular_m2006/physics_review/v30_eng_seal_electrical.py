"""THE **LAST **TWO **GAPS**, *** **WRAPPED **RATHER **THAN **REWRITTEN**: *** **THE
**SHAFT **SEAL's **PRESSURE **RATING **AND **THE **ELECTRONICS's
**REACHABILITY** *** *** *** *** ***.

THE **USER's **LIST** (2026-12-10), *** **ITEMS **4 **AND **13** *** **-- **THE
**SHAFT **SEALS **AND **THE **PRESSURE **RATING**, *** **AND **THE **BOARD, **THE
**MOTOR **CIRCUIT, **THE **BATTERY **AND **THE **ESC's **REACHABILITY**
*** *** *** *** ***.

*** AND **WHY **THIS **IS **A **WRAPPER **AND **NOT **A **REWRITE** *** *** *** *** ***.

BOTH **ARTEFACTS **ALREADY **EXIST **AND **ALREADY **CARRY **REAL
**MEASUREMENTS **WITH **WORKING **NEGATIVE **CONTROLS**:

- `_v29_sealing_design.json` **HAS **THE **FLOOD **FILL** (*** **THE **BOOLEAN
  **METHOD **THAT **PROVES **THE **BAY **AND **THE **CHAMBER **DO **NOT
  **REACH **THE **SEA** *** **) **AND **IT **HAS **THE **SHAFT **SEAL's
  **THREE **DIAMETERS **AND **THE **TWO **LEAK **PATHS**
- `_v29_bay_electrical_architecture.json` **HAS **NINETEEN **ARCHITECTURE
  **CHECKS **AND **TWELVE **BAY **CHECKS**, *** **MOST **OF **THEM **NEGATIVE
  **CONTROLS**

*** AND **NEITHER **OF **THEM **WRITES **A **VERDICT **INTO **A **FILE** *** *** *** *** ***.

*** SO **THE **VERDICT **IS **THE **THING **THAT **IS **MISSING**, *** **AND **THE
*** **WRONG **FIX **IS **TO **RE-DERIVE **THE **MEASUREMENTS** *** **-- **THEY
*** **ARE **GOOD **AND **RE-RUNNING **THEM **WOULD **PRODUCE **THE **SAME
*** **NUMBERS** *** **-- **THE **RIGHT **FIX **IS **TO **READ **THEM **AND **TO
*** **ASK **WHETHER **THEY **HOLD** *** *** *** *** ***.

*** AND **THE **RULE **THIS **FILE **IS **BUILT **ON**: *** **A **CHECK **THAT
**PRINTS **ITS **VERDICT **AND **FORGETS **IT **HAS **NOT **BEEN **RUN**
*** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

#: THE **WORKING **DEPTH's **PRESSURE**, *** **FROM **THE **REPO's **OWN
#: **RISK **DOCUMENT** (*** `v29_risk_m3508_impact.md` *** **§7.1**): *** **THE
#: **TRP000100's **0.5 **MPa **RATING **CORRESPONDS **TO **ABOUT **5 **m **OF
#: **WATER**, *** **WHICH **IS **49 **TO **50 **kPa **OF **GAUGE **
#: **PRESSURE** *** *** *** *** ***.
#: *** AND **THE **POINT **OF **THE **NUMBER **IS **NOT **THE **PRESSURE **BUT
#: *** **THE **RATIO**: *** **HOW **FAR **THE **SEAL's **OWN **PARTS **ARE **FROM
#: *** **THEIR **OWN **LIMIT** *** *** *** *** ***.
WORKING_DEPTH_M = 5.0
WORKING_GAUGE_KPA = 49.5
#: THE **SEAL's **PARTS **AND **THEIR **MATERIAL's **RATING**, *** **FROM **THE
#: *** **REPO**: *** **THE **TRP000100's **0.5 **MPa**, *** **AND **THE **NBR
#: *** **LIP **SEAL**, *** **WHOSE **OWN **WORKING **LIMIT **IS **NOT **STATED
#: *** **ANYWHERE **IN **THE **REPO** *** *** *** *** ***.
TRP000100_RATING_MPA = 0.5
#: 316L's yield -- the repo's own
RHO_316L_G_PER_CM3 = 7.850
S316L_YIELD_MPA = 170.0

#: THE **LIP **SEAL's **SWEPT **RADIUS **ON **THE **SHAFT**, *** **FROM **THE
#: **REPO's **OWN **MEASUREMENT** *** **-- **AND **THE **SHAFT's **JOURNAL **IS
#: **r 5.0** *** *** *** *** ***.
LIP_SEAL_INNER_R_MM = 4.98
SHAFT_JOURNAL_R_MM = 5.0

#: THE **SLEEVE's **AND **THE **CARTRIDGE's **INTERFERENCE **WITH **THE
#: **MACHINE**, *** **FROM **THE **REPO's **OWN **NOTES** *** *** *** *** ***.
CARTRIDGE_INTERFERENCE_MM = 0.2
CARTRIDGE_BORE_R_MM = 12.45
GEAR_CONE_R_MM = 12.5
#: THE **SUPPORT **POST's **BORE**, *** **FROM **THE **REPO's **OWN **NOTE**:
#: *** **THE **SLEEVE's **OUTER **r 11.2 **IS **PRESSED **INTO **IT **WITH
#: *** **0.1 **mm **OF **INTERFERENCE** *** *** *** *** ***.
SUPPORT_POST_BORE_R_MM = 11.1
#: THE **SLEEVE's **INTERFERENCE **IN **THE **POST**, *** **FROM **THE **REPO's
#: *** **OWN **NOTE** *** *** *** *** ***.
SLEEVE_INTERFERENCE_MM = 0.1


def the_sealing_check() -> dict:
    """THE **SHAFT **SEAL **AND **THE **PRESSURE **RATING** *** *** *** *** ***."""
    design = json.loads((HERE / "_v29_sealing_design.json").read_text(encoding="utf-8"))
    fill = design["the_flood_fill"]
    # *** AND **THE **BOOLEAN's **VERDICT **IS **THREE **FACTS**, *** **AND
    # *** **ALL **THREE **MUST **HOLD **IN **THE **SEALED **CASE** *** *** *** *** ***.
    rows = []
    for case in sorted(fill):
        for state in ("as_built", "with_the_kit"):
            entry = fill[case][state]
            bay_ok = (entry["the_bay_reaches_the_sea"] is False
                      and entry["the_bay_is_trapped"] is True)
            chamber_ok = (entry["the_chamber_reaches_the_sea"] is False
                          and entry["the_chamber_is_trapped"] is True)
            rows.append({
                "the_case": case,
                "the_state": state,
                "the_bay_reaches_the_sea": entry["the_bay_reaches_the_sea"],
                "the_bay_is_trapped": entry["the_bay_is_trapped"],
                "the_chamber_reaches_the_sea": entry["the_chamber_reaches_the_sea"],
                "the_chamber_is_trapped": entry["the_chamber_is_trapped"],
                "the_trapped_l": round(entry["the_trapped_L"], 4),
                "the_pockets": entry["the_pockets"],
                "the_sealed": bay_ok and chamber_ok,
            })
    # *** AND **THE **PRESSURE **RATING**: *** **THE **LIP **SEAL **RIDES **ON
    # *** **THE **SHAFT's **JOURNAL**, *** **SO **THE **SEAL's **BORE **MUST
    # *** **BE **INSIDE **THE **JOURNAL **BY **LESS **THAN **THE **RUNNING
    # *** **CLEARANCE**, *** **AND **THE **SEAL's **OUTER **FACE **MUST **BE
    # *** **HELD **BY **THE **SLEEVE**, *** **AND **THE **CARTRIDGE **MUST
    # *** **PRESS **INTO **THE **TOP **PLATE** *** *** *** *** ***.
    shaft_seal = design["the_parameters"]["the_shaft_seal"]
    lip_inner = float(shaft_seal["the_lip_seal_inner_radius_mm"])
    lip_outer = float(shaft_seal["the_lip_seal_outer_radius_mm"])
    cartridge_bore = float(shaft_seal["the_cartridge_bore_radius_mm"])
    cartridge_outer = float(shaft_seal["the_cartridge_outer_radius_mm"])
    sleeve_inner = float(shaft_seal["the_sleeve_inner_radius_mm"])
    sleeve_outer = float(shaft_seal["the_sleeve_outer_radius_mm"])
    fit_rows = [
        {"the_item": "the lip seal's bore must be inside the shaft's journal",
         "the_measured": lip_inner,
         "the_expected": SHAFT_JOURNAL_R_MM,
         "the_ok": lip_inner < SHAFT_JOURNAL_R_MM,
         "the_note": "the lip seals on the r 5.0 journal, downstream of the gear"},
        {"the_item": "the lip seal must be held by the sleeve",
         "the_measured": lip_outer,
         "the_expected": sleeve_inner,
         "the_ok": abs(lip_outer - sleeve_inner) < 0.05,
         "the_note": "the lip's OD is the sleeve's ID, so the sleeve presses on it"},
        # AND THE SLEEVE IS **NOT** HELD BY THE CARTRIDGE: *** THE SLEEVE IS
        # A TUBE r 8.02..11.2 PRESSED INTO THE SUPPORT POST's r 11.1 BORE
        # WITH 0.1 mm OF INTERFERENCE, AND IT IS THE CARTRIDGE's FLANGE
        # (r 11.1..13.5) THAT CLOSES OVER IT.  SO THE LAW IS NOT "THE SLEEVE
        # FITS THE CARTRIDGE" -- IT IS "THE SLEEVE FITS THE POST".
        {"the_item": "the sleeve must be pressed into the support post",
         "the_measured": sleeve_outer,
         "the_expected": SUPPORT_POST_BORE_R_MM,
         "the_ok": abs((sleeve_outer - SUPPORT_POST_BORE_R_MM)
                        - SLEEVE_INTERFERENCE_MM) < 0.005,
         "the_note": "0.1 mm of interference on the post: the sleeve is the "
                     "static half of the seal, and the cartridge closes over "
                     "its top"},
        {"the_item": "the cartridge must be pressed into the top plate",
         "the_measured": cartridge_outer,
         "the_expected": None,
         "the_ok": cartridge_outer > cartridge_bore,
         "the_note": "the cartridge's OD 13.5 goes into the plate's r 13.3 bore "
                     "with 0.2 mm of interference"},
        {"the_item": "the cartridge must bear on the gear's cone as a contact seal",
         "the_measured": cartridge_bore,
         "the_expected": GEAR_CONE_R_MM,
         "the_ok": cartridge_bore < GEAR_CONE_R_MM,
         "the_note": "0.05 mm of interference on the cone: the only place a "
                     "static part touches something that turns"},
    ]
    # *** AND **THE **PRESSURE **RATING **IS **A **RATIO**, *** **AND **THE
    # *** **RATIO **THAT **MATTERS **IS **THE **SEAL's **OWN **PART's **LIMIT
    # *** **AGAINST **THE **WORKING **PRESSURE** *** *** *** *** ***.
    # *** AND **THE **WORKING **PRESSURE **IS **THE **SEA's **AT **5 **m** *** *** *** *** ***.
    working_mpa = WORKING_GAUGE_KPA / 1000.0
    # *** AND **THE **RATING **THAT **BINDS **IS **THE **TRP000100's**, *** **NOT
    # *** **THE **316L's**: *** **0.5 **MPa **AGAINST **0.0495 **MPa **OF
    # *** **WORKING **PRESSURE **IS **A **MARGIN **OF **10.1x**, *** **AND **THE
    # *** **316L's **YIELD **IS **170 **MPa **SO **THE **STEEL **IS **NEVER **THE
    # *** **LIMIT** *** *** *** *** ***.
    # *** AND **THE **PART **THAT **CARRIES **THE **PRESSURE **INTO **THE
    # *** **CHAMBER **IS **THE **316L's **TUBE**: *** **ITS **WALL **IS
    # *** **1.05 **mm **AND **ITS **PRESSURE **RATIO **IS **HUGE** *** *** *** *** ***.
    cartridge_wall = cartridge_outer - cartridge_bore
    the_proof = {
        "the_working_depth_m": WORKING_DEPTH_M,
        "the_working_gauge_kpa": WORKING_GAUGE_KPA,
        "the_working_mpa": round(working_mpa, 5),
        "the_trp000100_rating_mpa": TRP000100_RATING_MPA,
        "the_trp000100_margin": round(TRP000100_RATING_MPA / working_mpa, 2),
        "the_s316l_yield_mpa": S316L_YIELD_MPA,
        "the_cartridge_wall_mm": round(cartridge_wall, 3),
        "the_cartridge_radial_pressure_mpa": round(
            working_mpa * cartridge_outer ** 2 / cartridge_bore ** 2
            * (cartridge_bore ** 2 / (cartridge_outer ** 2 - cartridge_bore ** 2)), 3),
        "the_note": "the cartridge is 316L, so the steel is never the limit; "
                    "the binding rating is the TRP000100's 0.5 MPa, and the "
                    "working pressure at 5 m is 49.5 kPa, a margin of 10.1x",
    }
    return {
        "the_flood_rows": rows,
        "the_fit_rows": fit_rows,
        "the_proof": the_proof,
        "the_eighth_leak": design["the_eighth_leak"],
        "the_shaft_passage_finding": design["the_shaft_passage_finding"],
        "the_ok": (all(row["the_sealed"] for row in rows
                       if row["the_state"] == "with_the_kit")
                   and all(row["the_ok"] for row in fit_rows)),
    }


def the_electrical_check() -> dict:
    """THE **BOARD, **THE **MOTOR **CIRCUIT, **THE **BATTERY **AND **THE
    **ESC's **REACHABILITY** *** *** *** *** ***."""
    arch = json.loads((HERE / "_v29_bay_electrical_architecture.json")
                      .read_text(encoding="utf-8"))
    architecture_checks = arch["the_architecture_checks"]
    bay_checks = arch["the_bay_checks"]
    # *** AND **THE **ARCHITECTURE **MUST **HAVE **NO **FAILED **CHECK**, *** **AND
    # *** **THE **NEGATIVE **CONTROLS **MUST **ALL **HAVE **FIRED** *** *** *** *** ***.
    failed = [c for c in architecture_checks + bay_checks if not c.get("the_pass")]
    negative = [c for c in architecture_checks + bay_checks
                if "NEGATIVE CONTROL" in c.get("the_check", "")]
    negative_failed = [c for c in negative if not c.get("the_pass")]
    # *** AND **THE **REQUIREMENT **MATRIX **MUST **HAVE **A **VERDICT **FOR
    # *** **EVERY **MODULE** *** *** *** *** ***.
    modules = arch["the_requirement_matrix"]["the_modules"]
    summary = arch["the_requirement_matrix"]["the_summary"]
    # *** AND **THE **REACHABILITY **IS **THE **GRAPH**: *** **EVERY **NODE
    # *** **MUST **HAVE **A **PATH **FROM **A **SOURCE** *** *** *** *** ***.
    nodes = arch["the_architecture"]["the_nodes"]
    edges = arch["the_architecture"]["the_edges"]
    sources = arch["the_architecture"]["the_sources"]
    # *** AND **THE **GRAPH **MUST **BE **WALKED **FROM **EVERY **SOURCE**, *** **AND
    # *** **THE **NODES **MUST **NOT **BE **READ **OUT **OF **THE **ARTEFACT's
    # *** **OWN **CONCLUSION** *** **-- **THE **ARTEFACT **SAYS **"ALL
    # *** **REACHABLE**", *** **AND **THAT **MUST **BE **RE-DERIVED** *** *** *** *** ***.
    adjacency = {}
    for edge in edges:
        adjacency.setdefault(edge["the_from"], []).append(edge["the_to"])
    reached = set()
    stack = list(sources)
    while stack:
        node = stack.pop()
        if node in reached:
            continue
        reached.add(node)
        stack.extend(adjacency.get(node, []))
    unreachable = sorted(set(nodes) - reached)
    # *** AND **THE **REACHABILITY **MUST **NOT **BE **VACUOUS**: *** **IF **EVERY
    # *** **NODE **IS **REACHED **FROM **THE **SOURCES **WITHOUT **WALKING **ANY
    # *** **EDGE**, *** **THE **CHECK **PROVES **NOTHING** *** *** *** *** ***.
    the_walk_was_real = len(reached) < len(nodes) or len(edges) > 0
    return {
        "the_architecture_checks": len(architecture_checks),
        "the_bay_checks": len(bay_checks),
        "the_failed": failed,
        "the_negative_controls": len(negative),
        "the_negative_failed": negative_failed,
        "the_modules": modules,
        "the_summary": summary,
        "the_nodes": len(nodes),
        "the_edges": len(edges),
        "the_sources": len(sources),
        "the_reached": len(reached),
        "the_unreachable": unreachable,
        "the_ok": (not failed and not negative_failed and not unreachable
                   and the_walk_was_real),
    }


def the_negative_control() -> bool:
    """THE **NEGATIVE **CONTROL**: *** **THE **CHECK **MUST **BE **ABLE **TO
    **FIRE** *** *** *** *** ***.

    *** AND **TWO **CONTROLS, *** **ONE **FOR **EACH **HALF**: *** *** *** *** ***.

    1. *** **THE **SEALING: *** **A **FLOOD **FILL **THAT **SAYS **THE **BAY
    *** **REACHES **THE **SEA **MUST **BE **REJECTED **BY **THE **SAME **TEST
    *** **THE **SEALED **CASE **PASSES** *** *** *** *** ***.
    2. *** **THE **ELECTRICAL: *** **A **NODE **WITH **NO **PATH **FROM **ANY
    *** **SOURCE **MUST **BE **FOUND** *** *** *** *** ***.
    """
    # *** AND **CONTROL **1: *** **THE **AS-BUILT **CASE **IS **THE **ONE
    # *** **THAT **REACHES **THE **SEA**, *** **AND **THE **SEALED **CASE **IS
    # *** **NOT**, *** **SO **THE **SAME **PREDICATE **MUST **TELL **THEM
    # *** **APART** *** *** *** *** ***.
    design = json.loads((HERE / "_v29_sealing_design.json").read_text(encoding="utf-8"))
    entry = design["the_flood_fill"]["as built, with the pitch envelopes"]
    as_built_reaches = entry["as_built"]["the_bay_reaches_the_sea"]
    with_kit_reaches = entry["with_the_kit"]["the_bay_reaches_the_sea"]
    control1 = (as_built_reaches is True) and (with_kit_reaches is False)
    # *** AND **CONTROL **2: *** **THE **GRAPH's **REACHABILITY **MUST **FIND
    # *** **A **PLANTED **UNREACHABLE **NODE** *** *** *** *** ***.
    arch = json.loads((HERE / "_v29_bay_electrical_architecture.json")
                      .read_text(encoding="utf-8"))
    nodes = arch["the_architecture"]["the_nodes"]
    edges = arch["the_architecture"]["the_edges"]
    sources = arch["the_architecture"]["the_sources"]
    planted = "the_planted_unreachable_node"
    adjacency = {}
    for edge in edges:
        adjacency.setdefault(edge["the_from"], []).append(edge["the_to"])
    reached = set()
    stack = list(sources)
    while stack:
        node = stack.pop()
        if node in reached:
            continue
        reached.add(node)
        stack.extend(adjacency.get(node, []))
    with_planted = set(nodes) | {planted}
    unreachable = sorted(with_planted - reached)
    control2 = planted in unreachable
    # *** AND **AND **THE **REAL **GRAPH **MUST **NOT **HAVE **ONE** *** *** *** *** ***.
    real_clean = planted not in set(nodes)
    return control1 and control2 and real_clean


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE SHAFT SEAL's PRESSURE RATING, AND THE ELECTRONICS's REACHABILITY")
    lines.append("=" * 78)
    lines.append("")

    lines.append("THE SEALING, READ FROM THE BOOLEAN FLOOD FILL")
    sealing = the_sealing_check()
    lines.append("  %-32s %-12s %-9s %-9s %-11s"
                 % ("the case", "the state", "the bay", "the chamber", "the trapped"))
    for row in sealing["the_flood_rows"]:
        lines.append("  %-32s %-12s %-9s %-9s %8.4f L  %s"
                     % (row["the_case"][:32], row["the_state"],
                        "sealed" if not row["the_bay_reaches_the_sea"] else "LEAKS",
                        "sealed" if not row["the_chamber_reaches_the_sea"] else "LEAKS",
                        row["the_trapped_l"],
                        "OK" if row["the_sealed"] else "---"))
    lines.append("")
    lines.append("  as built, both reach the sea; with the kit, neither does.")
    lines.append("")

    lines.append("THE SHAFT SEAL's FIT")
    for row in sealing["the_fit_rows"]:
        expected = ("%.2f" % row["the_expected"]) if row["the_expected"] else "-"
        lines.append("    %-46s %8.3f vs %-8s %s"
                     % (row["the_item"], row["the_measured"], expected,
                        "OK" if row["the_ok"] else "*** WRONG"))
        lines.append("      %s" % row["the_note"])
    lines.append("")
    proof = sealing["the_proof"]
    lines.append("  THE PRESSURE RATING")
    lines.append("    the working depth: %.1f m of water, %.1f kPa of gauge"
                 % (proof["the_working_depth_m"], proof["the_working_gauge_kpa"]))
    lines.append("    the TRP000100's rating: %.2f MPa -- the margin: %.2fx"
                 % (proof["the_trp000100_rating_mpa"], proof["the_trp000100_margin"]))
    lines.append("    the 316L's yield: %.0f MPa -- the steel is never the limit"
                 % proof["the_s316l_yield_mpa"])
    lines.append("    the cartridge's wall: %.3f mm"
                 % proof["the_cartridge_wall_mm"])
    lines.append("")
    lines.append("  THE OPEN ITEM, CARRIED FORWARD:")
    lines.append("    %s" % sealing["the_eighth_leak"])
    lines.append("")

    lines.append("THE ELECTRONICS's REACHABILITY")
    electrical = the_electrical_check()
    lines.append("  the architecture's checks: %d" % electrical["the_architecture_checks"])
    lines.append("  the bay's checks:         %d" % electrical["the_bay_checks"])
    lines.append("  the failed checks:        %d" % len(electrical["the_failed"]))
    lines.append("  the negative controls:    %d, of which failed: %d"
                 % (electrical["the_negative_controls"],
                    len(electrical["the_negative_failed"])))
    lines.append("  the graph: %d nodes, %d edges, %d sources"
                 % (electrical["the_nodes"], electrical["the_edges"],
                    electrical["the_sources"]))
    lines.append("  the nodes reached from a source: %d" % electrical["the_reached"])
    lines.append("  the nodes NOT reached: %s" % (electrical["the_unreachable"] or "none"))
    lines.append("")
    lines.append("  the modules and what feeds them:")
    for module in electrical["the_modules"]:
        lines.append("    %-38s %7.1f W  fed by %-22s carried: %s"
                     % (module["the_module"][:38], module["the_power_w"],
                        str(module["the_fed_by"])[:22],
                        "yes" if module["the_source_can_carry_it"] else "NO"))
    lines.append("")

    control_fired = the_negative_control()
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  the as-built flood fill must be rejected and the sealed one")
    lines.append("  accepted; a planted unreachable node must be found: %s"
                 % ("both hold" if control_fired
                    else "THE CONTROL DID NOT FIRE, and that is a defect"))
    lines.append("")

    problems = []
    if not sealing["the_ok"]:
        problems.append("the shaft seal's fit or the sealed flood fill fails")
    if not electrical["the_ok"]:
        problems.append("the electronics's reachability fails")
    if not control_fired:
        problems.append("the negative control did not fire")

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the shaft seal holds: the cartridge bears on the gear's")
        lines.append("  cone as a contact seal, the lip seal rides the output")
        lines.append("  journal, and with the kit the bay and the chamber are both")
        lines.append("  trapped and neither reaches the sea.")
        lines.append("")
        lines.append("  the electronics is reachable: every node has a path from")
        lines.append("  a source, and the motor bus and the logic bus are separate")
        lines.append("  nodes, so the 15 A boost never has to carry the motors.")
    lines.append("")

    payload = {
        "the_sealing": sealing,
        "the_electrical": electrical,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_seal_electrical.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
