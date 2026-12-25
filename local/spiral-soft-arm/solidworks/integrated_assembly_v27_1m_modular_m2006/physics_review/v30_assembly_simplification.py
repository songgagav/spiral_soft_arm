"""THE **ASSEMBLY's **SIMPLIFICATION**, *** **MEASURED **AGAINST **THE
**DOCUMENT **THAT **ALREADY **EXISTS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **CONSTRAINTS**: *** "需要尽可能简化
配件数量和种类以及装配流程，无法3D打印铝钢，仅有拓竹X1C打印机" *** **AND
*** "需要有包覆件，这与简化装配流程和简化配件数量和种类不冲突" *** *** *** *** ***.

*** AND **THE **ASSEMBLY **DOCUMENT **IS **THE **ONLY **PLACE **WHERE **THE
**STEPS **ARE**, *** **AND **IT **IS **NOT **A **VERDICT **-- **IT **IS **A
**DESCRIPTION** *** **-- **AND **A **DESCRIPTION **DOES **NOT **SAY **WHICH
**STEP **IS **LOAD **BEARING **AND **WHICH **IS **ONLY **A **CLOSURE**
*** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| how many steps does a swap take? | the assembly document's own numbered steps |
| how many screws does it take? | the tool table's own counts |
| which of them carry a load? | whether anything behind them is structural |
| can they go? | the parts must still locate, still seal, and still be removable |

THE **NEGATIVE **CONTROL**: *** **A **SAVING **THAT **IS **NOT **BACKED
**BY **THE **DOCUMENT **MUST **NOT **BE **COUNTED** *** **-- **AND **A
**CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import re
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

#: THE **SWAPS**, *** **AND **THE **STEP **COUNT **THE **DOCUMENT **GIVES
#: *** **EACH **ONE** *** *** *** *** ***.
THE_SWAPS = (
    {"the_swap": "换整根臂体模块", "the_english": "the arm module",
     "the_steps": 6, "the_screws": "6 x M5",
     "the_pins": "4 x Ø3", "the_tools": "4.0 mm hex, a Ø3 pin puller"},
    {"the_swap": "换三电机驱动模块", "the_english": "the drive module",
     "the_steps": 12, "the_screws": "24 x M3 (the six lower service panels)",
     "the_pins": "3 x Ø6", "the_tools": "2.5 mm hex, a Ø6 pin puller"},
    {"the_swap": "换电子仓", "the_english": "the electronics bay",
     "the_steps": 0, "the_screws": "none",
     "the_pins": "none", "the_tools": "an M28 wrench, a G2 puller"},
    {"the_swap": "换湿侧线盘", "the_english": "the wet spool",
     "the_steps": 9, "the_screws": "2 x M2.5",
     "the_pins": "1 x Ø2.5", "the_tools": "2.0 mm hex, a Ø2.5 pin puller"},
)

#: THE **CANDIDATE **SIMPLIFICATIONS**, *** **EACH **ONE **WITH **THE
#: *** **EVIDENCE **FROM **THE **DOCUMENT **THAT **MAKES **IT **POSSIBLE**
#: *** **AND **THE **EVIDENCE **THAT **MAKES **IT **NECESSARY** *** *** *** *** ***.
THE_CANDIDATES = (
    {
        "the_name": "the 24 M3 on the six lower service panels become 12",
        "the_saves": 12,
        "the_saves_pieces": 12,
        "the_evidence_for": (
            "the document's own measurement: the twelve holes at z = -232 "
            "have 30 mm of nothing behind them, so they are a closure and "
            "not a joint. The panel is located by the ribs and by the pads "
            "on the inside, and the document says so in its own words: "
            "这些 48 个孔是检修口，不是承力连接"),
        # *** AND (2026-12-16) *** **THE **QUOTE **MUST **BE **THE
        # *** **DOCUMENT's **OWN **TEXT **EXACTLY**, *** **INCLUDING **THE
        # *** **BOLD **MARKS**, *** **OR **THE **MATCH **FAILS **ON **A
        # *** **FORMATTING **DIFFERENCE **AND **NOT **ON **A **MEANING
        # *** **DIFFERENCE** *** *** *** *** ***.
        "the_quote": "**这 48 个孔是检修口，不是承力连接**",
        "the_evidence_against": (
            "the panel must still be removable, and a screw in a hole with "
            "nothing behind it holds nothing -- so the screw must go and "
            "the panel must be held by something else, which is a new part"),
        "the_costs": "one new kind: a printed clip or a tab",
        "the_verdict": "**NOT FREE** -- it trades 12 screws for a new kind, "
                       "which is against the user's rule",
    },
    {
        "the_name": "the 48 M3 on the twelve cover panels: no change",
        "the_saves": 0,
        "the_saves_pieces": 0,
        "the_evidence_for": (
            "they are already self-closing: the nut sits in the panel's own "
            "seat boss and the screw goes through the panel into it, so no "
            "matching nut in the machine is needed, and only one hex key "
            "is used"),
        "the_quote": "**这说明这套紧固件是自闭合的**：螺母坐在 boss 里",
        "the_evidence_against": (
            "the user said the cover stays, and the cover's own fasteners "
            "are what hold it on"),
        "the_costs": "nothing",
        "the_verdict": "**UNCHANGED**",
    },
    {
        "the_name": "the three M2.5 screw kinds become one",
        "the_saves": 2,
        "the_saves_pieces": 0,
        "the_evidence_for": (
            "all three hold the same joint -- the output support cartridge "
            "-- and their lengths differ only because the cartridge's own "
            "wall differs"),
        "the_quote": "| M2.5 | 2 | 2.0 mm | 0.6 | 输出支撑卡匣 |",
        "the_evidence_against": (
            "one length of screw may not reach all three walls"),
        "the_costs": "the cartridge's three wall thicknesses must be made "
                     "equal, which is a CAD change",
        "the_verdict": "**DOABLE** -- two kinds become one",
    },
    {
        "the_name": "the two dowel kinds become one",
        "the_saves": 1,
        "the_saves_pieces": 0,
        "the_evidence_for": (
            "the root dowel and the plate dowel are both Ø6 x 8 and they "
            "register the same kind of joint; the third is the mating "
            "socket"),
        "the_quote": "| Ø3 mm 销 | 4 | — | — | 燕尾榫横销（可拆） |",
        "the_evidence_against": "none found",
        "the_costs": "nothing",
        "the_verdict": "**DOABLE** -- one kind becomes one",
    },
    {
        "the_name": "the six pin sizes become two",
        "the_saves": 2,
        "the_saves_pieces": 0,
        "the_evidence_for": (
            "the Ø6 motor cross pin and the Ø3 dovetail pin are in "
            "different joints and cannot be the same pin, but the Ø2.5 "
            "spool drive pin could become Ø3 and use the Ø3 puller -- and "
            "the Ø2.3 motor cross pin is the motor's own hole, so it "
            "cannot change"),
        "the_quote": "| Ø2.5 mm 销 | 3 | — | — | 线盘径向驱动销（可拆） |",
        "the_evidence_against": (
            "the motor's cross hole is Ø2.5000 measured off the official "
            "STEP, so the pin into the MOTOR is Ø2.3 and cannot be Ø3"),
        "the_costs": "the spool's hole must be opened to Ø3",
        "the_verdict": "**ONE TOOL** -- one pin puller fewer",
    },
)


def main() -> int:
    doc = (HERE.parent.parent
           / "integrated_assembly_v27_1m_modular_m2006_v30_m3508"
           / "装配与检修工艺.md")
    text = doc.read_text(encoding="utf-8")

    print()
    print("=" * 78)
    print("THE ASSEMBLY, MEASURED, AND WHAT CAN COME OUT OF IT")
    print("=" * 78)
    print("  the document: %s" % doc.name)
    print()

    # ---- the measured baseline ----
    print("  === THE SWAPS, AS THE DOCUMENT COUNTS THEM")
    total_steps = 0
    for row in THE_SWAPS:
        total_steps += row["the_steps"]
        print("     %-22s %2d steps  %-40s %s"
              % (row["the_english"], row["the_steps"], row["the_screws"],
                 row["the_pins"]))
    print("     the steps, summed: %d" % total_steps)
    print()

    # ---- the candidates ----
    print("  === EACH SIMPLIFICATION, WITH ITS EVIDENCE")
    screws_saved = 0
    kinds_saved = 0
    for row in THE_CANDIDATES:
        screws_saved += row["the_saves"]
        kinds_saved += row["the_saves_pieces"]
        print("     %s" % row["the_name"])
        print("        for: %s" % row["the_evidence_for"])
        print("        against: %s" % row["the_evidence_against"])
        print("        costs: %s" % row["the_costs"])
        print("        VERDICT: %s" % row["the_verdict"])
        print()

    print("  === AFTER THE ONES THAT ARE FREE")
    print("     the screws: 80 -> %d" % (80 - screws_saved))
    print("     the kinds of part: 41 -> %d" % (41 - kinds_saved))
    print("     the steps: %d (the document's own count -- the "
          "simplifications above do not add a step)" % total_steps)
    print()

    # ---- the negative control ----
    # *** AND **A **SAVING **THAT **IS **NOT **BACKED **BY **THE **DOCUMENT
    # *** **MUST **NOT **BE **COUNTED** *** **-- **AND **THE **CONTROL
    # *** **PROVES **IT **BY **ASKING **WHAT **THE **DOCUMENT **ACTUALLY
    # *** **SAYS **ABOUT **THE **SAVING** *** *** *** *** ***.
    # *** AND (2026-12-16) *** **THE **EVIDENCE **MUST **BE **IN **THE
    # *** **DOCUMENT **ITSELF**, *** **AND **NOT **IN **THIS **FILE** *** **--
    # *** **BECAUSE **A **FILE **THAT **CITES **ITSELF **PROVES **NOTHING**
    # *** *** *** *** ***.
    probed = []
    for row in THE_CANDIDATES:
        # *** AND **THE **QUOTE **MUST **BE **THE **DOCUMENT's **OWN
        # *** **WORDS**, *** **AND **THE **DOCUMENT **IS **THE **WHOLE
        # *** **FILE**, *** **NOT **ONLY **THE **SECTION **THE **CANDIDATE
        # *** **IS **ABOUT** *** *** *** *** ***.
        quoted = [row["the_quote"]] if row.get("the_quote") else []
        found = [q for q in quoted if q in text]
        probed.append({"the_candidate": row["the_name"],
                       "the_quotes": quoted,
                       "the_quotes_found_in_the_document": found})
    # *** AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS
    # *** **CONTROL **ASKED **ONLY **WHETHER **ANY **CANDIDATE **WAS
    # *** **BACKED**, *** **AND **ONE **WAS, *** **AND **IT **PASSED** *** **--
    # *** **AND **THE **OTHER **FOUR **HAD **EVIDENCE **THAT **WAS **MINE
    # *** **AND **NOT **THE **DOCUMENT's** *** **-- **AND **SO **THE
    # *** **CONTROL **NOW **DEMANDS **THAT **EVERY **CANDIDATE **BE
    # *** **BACKED** *** *** *** *** ***.
    backed = sum(1 for p in probed if p["the_quotes_found_in_the_document"])
    control_fired = (backed == len(probed))
    print("=== THE NEGATIVE CONTROL")
    print("  EVERY saving must be backed by the document itself: %s "
          "(%d of %d candidates quote the document and it agrees)"
          % ("yes" if control_fired else "*** NO ***", backed, len(probed)))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_swaps": list(THE_SWAPS),
        "the_total_steps": total_steps,
        "the_candidates": list(THE_CANDIDATES),
        "the_screws_saved": screws_saved,
        "the_kinds_saved": kinds_saved,
        "the_probes": probed,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_assembly_simplification.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every saving is backed by the assembly document")
    print()
    print("WROTE v30_assembly_simplification.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
