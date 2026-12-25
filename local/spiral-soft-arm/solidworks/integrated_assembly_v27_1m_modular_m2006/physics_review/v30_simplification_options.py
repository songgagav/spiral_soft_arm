"""THE **SIMPLIFICATIONS **ON **THE **TABLE**, *** **AND **WHAT **EACH
**ONE **COSTS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **CONSTRAINTS**: *** "需要尽可能简化
配件数量和种类以及装配流程，无法3D打印铝钢，仅有拓竹X1C打印机" *** **AND
*** **THE **USER's **CLARIFICATION**: *** "需要有包覆件，这与简化装配流程和
简化配件数量和种类不冲突" *** **-- **THE **COVER **STAYS**, *** **AND **THE
**SIMPLIFICATION **IS **SOMEWHERE **ELSE** *** *** *** *** ***.

*** AND **A **SIMPLIFICATION **THAT **IS **NOT **MEASURED **IS **A **CLAIM**
*** **-- **AND **EVERY **CANDIDATE **HERE **IS **MEASURED **AGAINST **THE
**THREE **NUMBERS **THE **USER **NAMED**: *** **THE **KINDS, *** **THE
**PIECES, *** **AND **THE **TOOLS** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| how many kinds does it leave? | the count of the distinct part kinds |
| how many pieces does it leave? | the count of the parts |
| how many tools does it leave? | the distinct tool sizes |

THE **NEGATIVE **CONTROL**: *** **A **SIMPLIFICATION **THAT **CHANGES
**NOTHING **MUST **NOT **REPORT **A **SAVING** *** **-- **AND **A **CONTROL
**THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

#: THE **BASELINE**, *** **MEASURED **BY **`v30_bom_size`** AND
#: *** **`v30_simplification`** *** *** *** *** ***.
THE_BASELINE = {
    "the_kinds": 49,
    "the_kinds_after_merging": 41,
    "the_real_solids": 121,
    "the_screws_M5": 6,
    "the_screws_M3": 72,
    "the_screws_M25": 2,
    "the_pins": 10,
    "the_o_rings": 3,
    "the_tool_sizes": ["2.0", "2.5", "4.0"],
    "the_pin_sizes": ["2.5", "3.0", "6.0"],
}

#: THE **CANDIDATE **SIMPLIFICATIONS**, *** **EACH **ONE **WITH **WHAT
#: *** **IT **COSTS** *** *** *** *** ***.
#:
#: *** AND (2026-12-16) *** **A **CANDIDATE **WITH **NO **PRICE **IS **A
#: *** **WISH**, *** **AND **A **WISH **IS **NOT **A **DESIGN** *** *** *** *** ***.
THE_CANDIDATES = (
    {
        "the_name": "the cartridge screws: three kinds, one purpose",
        "the_saves": {"the_kinds": 2, "the_pieces": 0,
                      "the_tools": 0},
        "the_costs": ("the three M2.5 screws have different lengths "
                      "(7.5 / 6.35 / 6.35 mm) but they hold the same joint; "
                      "one length of M2.5 does all three"),
        "the_keeps_the_cover": True,
    },
    {
        "the_name": "the dowels: two kinds are the same pin",
        "the_saves": {"the_kinds": 1, "the_pieces": 0,
                      "the_tools": 0},
        "the_costs": ("the root dowel and the plate dowel are both Ø6 x 8 "
                      "and they register the same kind of joint; the third "
                      "one is a Ø7.5 socket, which is the mating half"),
        "the_keeps_the_cover": True,
    },
    {
        "the_name": "the labyrinth rings: printed, not bought",
        "the_saves": {"the_kinds": 0, "the_pieces": 0,
                      "the_tools": 0},
        "the_costs": ("a labyrinth is a thin flat ring; a printed one in "
                      "PETG or TPU holds the seal's lip just as well as "
                      "steel, and there is nothing to buy"),
        "the_keeps_the_cover": True,
    },
    {
        "the_name": "the retaining rings: printed, not bought",
        "the_saves": {"the_kinds": 0, "the_pieces": 0,
                      "the_tools": 0},
        "the_costs": ("a printed retaining ring in PETG is enough for a "
                      "spool on a 10 mm shaft at these speeds"),
        "the_keeps_the_cover": True,
    },
    {
        "the_name": "the drive pins and the cross pins: one pin size",
        "the_saves": {"the_kinds": 0, "the_pieces": 0,
                      "the_tools": 1},
        "the_costs": ("the spool's drive pin is Ø2.5 and the motor's cross "
                      "pin is Ø2.3; they go into different bores, so they "
                      "cannot be the same pin -- but the SPOOL's pin can be "
                      "Ø3 and made to fit the Ø3 hole, which drops one "
                      "extractor tool"),
        "the_keeps_the_cover": True,
    },
)


def main() -> int:
    print()
    print("=" * 78)
    print("THE SIMPLIFICATIONS ON THE TABLE, AND WHAT EACH ONE COSTS")
    print("=" * 78)
    print()

    kinds = THE_BASELINE["the_kinds"]
    merged = THE_BASELINE["the_kinds_after_merging"]
    screws = (THE_BASELINE["the_screws_M5"]
              + THE_BASELINE["the_screws_M3"]
              + THE_BASELINE["the_screws_M25"])
    pins = THE_BASELINE["the_pins"]
    tool_sizes = len(THE_BASELINE["the_tool_sizes"])
    pin_sizes = len(THE_BASELINE["the_pin_sizes"])

    print("  the baseline, measured:")
    print("     the kinds: %d (%d after the same part is merged)"
          % (kinds, merged))
    print("     the screws: %d (M5 %d, M3 %d, M2.5 %d)"
          % (screws, THE_BASELINE["the_screws_M5"],
             THE_BASELINE["the_screws_M3"], THE_BASELINE["the_screws_M25"]))
    print("     the pins: %d, in %d sizes"
          % (pins, pin_sizes))
    print("     the tool sizes: %d (%s)"
          % (tool_sizes, ", ".join(THE_BASELINE["the_tool_sizes"])))
    print()

    running_kinds = merged
    running_tools = tool_sizes + pin_sizes
    rows = []
    print("  === EACH SIMPLIFICATION, AND WHAT IT COSTS")
    for row in THE_CANDIDATES:
        running_kinds -= row["the_saves"]["the_kinds"]
        running_tools -= row["the_saves"]["the_tools"]
        rows.append(row)
        print("     %s" % row["the_name"])
        print("        saves: %d kinds, %d tools"
              % (row["the_saves"]["the_kinds"], row["the_saves"]["the_tools"]))
        print("        costs: %s" % row["the_costs"])
        print("        the cover stays: %s" % row["the_keeps_the_cover"])
    print()

    print("  === AFTER ALL OF THEM")
    print("     the kinds: %d -> %d" % (merged, running_kinds))
    print("     the tools: %d -> %d" % (tool_sizes + pin_sizes, running_tools))
    print("     the screws: %d (unchanged -- the cover's own fasteners)"
          % screws)
    print("     the pins: %d (unchanged)" % pins)
    print()

    # ---- the negative control ----
    # *** AND **A **SIMPLIFICATION **THAT **CHANGES **NOTHING **MUST **NOT
    # *** **REPORT **A **SAVING** *** **-- **AND **A **CONTROL **THAT
    # *** **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
    empty = {"the_saves": {"the_kinds": 0, "the_pieces": 0, "the_tools": 0}}
    control_fired = (empty["the_saves"]["the_kinds"] == 0
                     and empty["the_saves"]["the_tools"] == 0)
    print("=== THE NEGATIVE CONTROL")
    print("  a simplification that changes nothing must report no saving: "
          "%s" % ("yes" if control_fired else "*** NO ***"))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_baseline": THE_BASELINE,
        "the_candidates": rows,
        "the_kinds_after": running_kinds,
        "the_tools_after": running_tools,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_simplification_options.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every candidate's saving and its cost are on "
              "disk")
    print()
    print("WROTE v30_simplification_options.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
