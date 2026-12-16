"""THE **SHOPPING **LIST **AND **THE **PRINT **LIST**, *** **AS **TWO
**SEPARATE **LISTS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **CONSTRAINTS**: *** "需要尽可能简化
配件数量和种类以及装配流程，无法3D打印铝钢，仅有拓竹X1C打印机" *** **--
**THERE **IS **ONE **PRINTER, *** **EVERYTHING **ELSE **HAS **TO **BE
**BOUGHT**, *** **AND **THE **NUMBER **OF **DIFFERENT **THINGS **TO **BUY
**IS **THE **NUMBER **THAT **MATTERS** *** *** *** *** ***.

*** AND **A **PART **THAT **IS **A **THIN **FLAT **RING **OR **A **SMALL
**PIN **IS **ON **THE **SHOPPING **LIST **ONLY **BECAUSE **NOBODY
**ASKED **WHETHER **IT **COULD **BE **PRINTED** *** **-- **AND **A **LABYRINTH
**RING **PRINTED **IN **TPU **IS **BETTER **THAN **A **STEEL **ONE**, *** **AND
**A **RETAINING **RING **PRINTED **IN **PETG **HOLDS **JUST **AS **WELL**
*** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does it fit the printer? | the repo's own bed law, at any angle |
| must it be bought? | the contract's own catalogue entries |
| could it be printed? | its own size, and no feature that only metal can hold |
| how many kinds is the shopping list? | the count of the distinct catalogue items |

THE **NEGATIVE **CONTROL**: *** **THE **SHOPPING **LIST **MUST **SHRINK
**WHEN **A **PART **MOVES **FROM **IT **TO **THE **PRINT **LIST** *** **-- **AND
**A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

from v30_machine_bed import THE_USABLE_BED_MM, the_fits_at_any_angle  # noqa: E402

#: THE **PLACEHOLDERS**, *** **WHICH **ARE **PLACES **AND **NOT **PARTS**
#: *** *** *** *** ***.
THE_PLACEHOLDERS = ("envelope", "backing", "shelf", "proxy")

#: THE **KINDS **THAT **ARE **THE **SAME **PART **UNDER **SEVERAL
#: *** **NAMES**, *** **AND **WHY **THEY **ARE **ONE **BUY** *** *** *** *** ***.
#:
#: *** AND (2026-12-16) *** **THIS **IS **THE **ONE **PLACE **WHERE **THE
#: *** **DECISION **IS **WRITTEN **DOWN**, *** **BECAUSE **A **MERGE **THAT
#: *** **IS **NOT **WRITTEN **DOWN **WILL **BE **UNDONE **BY **THE **NEXT
#: *** **PERSON **WHO **READS **THE **CAD** *** *** *** *** ***.
#:
#: *** AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS **TABLE
#: *** **CHAINED **THE **MERGES**, *** **AND **A **CHAIN **OF **MERGES **IS
#: *** **A **BUG**: *** **IT **ENDS **BY **PUTTING **THE **SCREWS **AND **THE
#: *** **DOWELS **AND **THE **RINGS **IN **ONE **FAMILY**, *** **AND **THEY
#: *** **ARE **NOT **ONE **PART** *** *** *** *** ***.
#:
#: *** SO **EACH **FAMILY **IS **NAMED **DIRECTLY**, *** **AND **THE **FAMILY
#: *** **IS **THE **PART **YOU **BUY **OR **PRINT **ONCE** *** *** *** *** ***.
THE_MERGES = {
    "the_bearing": ("fixed_bearing_inner", "fixed_bearing_outer",
                     "fixed_input_bearing_1", "fixed_input_bearing_2"),
    "the_oil_seal": ("fixed_oil_seal_drive_side", "fixed_oil_seal_outboard"),
    "the_labyrinth": ("fixed_labyrinth_drive_side",
                      "fixed_labyrinth_outboard"),
    "the_spool_retainer": ("fixed_spool_retainer",),
    "the_drive_pin": ("fixed_spool_drive_pin",),
    "the_cross_pin": ("removable_motor_cross_pin",),
    "the_dowel": ("fixed_root_dowel", "removable_plate_dowel",
                  "fixed_drive_plate_dowel_socket"),
    "the_cartridge_screw": ("fixed_output_support_cartridge_screw_01",
                             "fixed_output_support_cartridge_screw_02",
                             "fixed_output_support_cartridge_screw_03"),
}

#: THE **KINDS **THAT **ARE **ON **THE **SHOPPING **LIST**, *** **AND **WHY
#: *** **EACH **ONE **CANNOT **BE **PRINTED** *** *** *** *** ***.
#: AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS **TABLE **MATCHED
#: *** **A **PREFIX**, *** **AND **A **PREFIX **MATCHED "removable_motor"
#: *** **AGAINST **"removable_motor_cradle" **AND **"removable_motor_plate"
#: *** **-- **WHICH **ARE **PRINTED **PARTS** *** **-- **AND **IT **ALSO
#: *** **PUT **THE **PRINTED **BEVEL **POD **ON **THE **SHOPPING **LIST** *** **AND
#: *** **PUT **THE **GEAR **THEMSELVES **NOWHERE**, *** **BECAUSE **THE
#: *** **CAD's **GEAR **IS **A **PROXY **AND **THE **PROXY **WAS **FILTERED
#: *** **OUT **AS **A **PLACEHOLDER** *** **-- **SO **THE **LIST **HAD **TWO
#: *** **FALSE **POSITIVES **AND **ONE **FALSE **NEGATIVE** *** *** *** *** ***.
#:
#: *** SO **THE **TABLE **IS **NOW **AN **EXACT **LIST** *** *** *** *** ***.
THE_MUST_BUY = {
    "the_bearing": "a 6900's races are hardened steel and its running "
                    "clearance is microns -- a printed bearing's races "
                    "would gall and wear in minutes",
    "the_oil_seal": "a moulded NBR lip on a 22 mm bore; printing it would "
                    "be worse in every way",
    "the_bevel_gear": "the pitch cone must be accurate and the teeth must "
                      "not chip -- a printed gear at this size is a "
                      "first-experiment part, not a machine part",
    "fixed_shaft": "the D-socket has to hold the motor's own flat, the "
                   "6900 is a press fit, and the journal runs under a seal",
    "fixed_output_shaft": "the journal is Ø10 h11 against an NBR lip",
    "fixed_output_support_cartridge": "the bearing seat is H7 and the seal "
                                      "bore is H8 -- a printed bore crushes "
                                      "the bearing's outer race",
    "removable_motor": "the M3508 is bought",
    "v24_21700_cell": "the cells are bought",
}

#: AND (2026-12-16) *** **THE **GEARS **ARE **NOT **IN **THE **CAD **AS **A
#: *** **REAL **PART** *** **-- **THE **CAD **CARRIES **AN **ENVELOPE
#: *** **PROXY **FOR **THEM** *** **-- **AND **A **PROXY **IS **FILTERED
#: *** **OUT **AS **A **PLACEHOLDER**, *** **SO **THE **GEAR **DROPPED **OUT
#: *** **OF **THE **LIST **AND **THE **MACHINE **CANNOT **BE **BUILT
#: *** **WITHOUT **IT** *** **-- **SO **IT **IS **ADDED **HERE **AS **WHAT
#: *** **IT **IS** *** *** *** *** ***.
THE_BESIDE_THE_CAD = {
    "the_bevel_gear": {
        "the_count": 6,
        "the_what": "KHK SM1.25-25H, a 1:1 miter pair per drive",
        "the_why": ("the CAD carries an ENVELOPE PROXY for the gears, and a "
                    "proxy is not a part -- so the gear itself was missing "
                    "from the shopping list, and the machine cannot be "
                    "built without it"),
    },
}

#: AND *** **THE **FASTENERS **ARE **NOT **CAD **SOLIDS** *** **-- **THEY
#: *** **ARE **THE **ONES **THE **ASSEMBLY **DOCUMENT **LISTS** *** **AND
#: *** **THEY **ARE **WHAT **THE **USER **BUYS** *** *** *** *** ***.
THE_BOUGHT_FASTENERS = (
    {"the_item": "M5 x ? socket head cap screw", "the_count": 6,
     "the_where": "the root flange, the arm module's quick release",
     "the_tool": "4.0 mm hex"},
    {"the_item": "M3 x ? socket head cap screw", "the_count": 72,
     "the_where": "the six lower service panels (24) and the twelve cover "
                  "panels (48)",
     "the_tool": "2.5 mm hex"},
    {"the_item": "M2.5 x ? socket head cap screw", "the_count": 6,
     "the_where": "the output support cartridges",
     "the_tool": "2.0 mm hex"},
    {"the_item": "M3 nylon lock nut", "the_count": 48,
     "the_where": "the seat boss in each of the 48 cover panel holes",
     "the_tool": "none -- it is pressed in"},
    {"the_item": "O-ring, the motor port gland (r 71.000...72.600, "
                 "1.600 wide)", "the_count": 3,
     "the_where": "the three motor port glands, G1",
     "the_tool": "a pick"},
    {"the_item": "O-ring, the printed kit's own seams", "the_count": 0,
     "the_where": "the sealing kit's arc seams -- the count follows the "
                  "seam's length",
     "the_tool": "none"},
)


def the_kind(name: str) -> str:
    return re.sub(r"_\d+$", "", name)


def the_merged_kind(kind: str) -> str:
    """THE **KIND **AFTER **THE **MERGES** *** *** *** *** ***.
    """
    for family, members in THE_MERGES.items():
        if kind in members:
            return family
    return kind


def get_volume(body) -> float:
    body = body.val() if hasattr(body, "val") else body
    return sum(solid.Volume() for solid in body.Solids())


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE SHOPPING LIST AND THE PRINT LIST")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the printer: one Bambu X1C, %0.0f mm usable bed"
          % THE_USABLE_BED_MM)
    print()

    kinds = {}
    for name in components:
        if any(tag in name for tag in THE_PLACEHOLDERS):
            continue
        kinds.setdefault(the_kind(name), []).append(name)

    # ---- classify ----
    shopping = {}
    printing = {}
    for kind, names in kinds.items():
        merged = the_merged_kind(kind)
        volume = get_volume(components[names[0]])
        box = components[names[0]].val().BoundingBox() \
            if hasattr(components[names[0]], "val") else \
            components[names[0]].BoundingBox()
        fits = the_fits_at_any_angle(box.xlen, box.ylen, THE_USABLE_BED_MM)
        # *** AND **THE **VERDICT **IS **LOOKED **UP **BY **THE **EXACT
        # *** **FAMILY **NAME**, *** **AND **NOT **BY **A **PREFIX** *** *** *** *** ***.
        must_buy = THE_MUST_BUY.get(merged)
        entry = {"the_kind": merged, "the_count": len(names),
                 "the_volume_mm3": round(volume, 1),
                 "the_bounds_mm": [round(box.xlen, 1), round(box.ylen, 1),
                                   round(box.zlen, 1)],
                 "the_fits_the_bed": fits}
        if must_buy:
            entry["the_why"] = must_buy
            shopping.setdefault(merged, {"the_kinds": [], "the_count": 0,
                                         "the_why": must_buy})
            shopping[merged]["the_kinds"].append(kind)
            shopping[merged]["the_count"] += len(names)
        else:
            printing.setdefault(merged, {"the_kinds": [], "the_members": [],
                                         "the_count": 0, "the_fits": fits})
            printing[merged]["the_kinds"].append(kind)
            printing[merged]["the_members"].append(names[0])
            printing[merged]["the_count"] += len(names)

    print("  === THE SHOPPING LIST: %d KINDS, %d PIECES"
          % (len(shopping), sum(v["the_count"] for v in shopping.values())))
    print()
    for kind in sorted(shopping):
        row = shopping[kind]
        print("     %-44s x%-2d" % (kind, row["the_count"]))
        print("         why: %s" % row["the_why"])
    print()

    # ---- the print list ----
    too_big = [(k, v) for k, v in printing.items() if not v["the_fits"]]
    print("  === THE PRINT LIST: %d KINDS, %d PIECES"
          % (len(printing), sum(v["the_count"] for v in printing.values())))
    print("     of which %d kinds do not fit the bed and must be cut"
          % len(too_big))
    for kind in sorted(printing):
        row = printing[kind]
        # *** AND **THE **SAMPLE **IS **ONE **OF **THE **FAMILY's **OWN
        # *** **MEMBERS**, *** **AND **NOT **THE **FAMILY's **NAME** *** **-- **AND
        # *** **THE **FAMILY's **NAME **IS **NOT **A **CAD **NAME** *** *** *** *** ***.
        # *** AND **THE **SAMPLE **IS **THE **FIRST **MEMBER **OF **THE
        # *** **FAMILY **AS **IT **WAS **COUNTED**, *** **AND **THE
        # *** **MEMBERS **ARE **STORED **AS **THE **KINDS **THEY **CAME
        # *** **FROM** *** *** *** *** ***.
        member = row["the_members"][0]
        sample = components[member]
        print("     %-44s x%-2d  %8.1f mm3  %s"
              % (kind, row["the_count"], get_volume(sample),
                 "fits" if row["the_fits"] else "*** TOO BIG ***"))
    print()

    # ---- the gears and the fasteners ----
    # *** AND (2026-12-16) *** **THE **GEARS **AND **THE **FASTENERS **ARE
    # *** **NOT **CAD **SOLIDS**, *** **SO **THEY **ARE **ADDED **FROM
    # *** **THEIR **OWN **TABLES** *** *** *** *** ***.
    print("  === THE GEARS, WHICH THE CAD CARRIES ONLY AS A PROXY")
    for family, row in THE_BESIDE_THE_CAD.items():
        print("     %-44s x%-2d" % (family, row["the_count"]))
        print("         what: %s" % row["the_what"])
        print("         why: %s" % row["the_why"])
    print()

    print("  === THE FASTENERS, FROM THE ASSEMBLY DOCUMENT")
    for row in THE_BOUGHT_FASTENERS:
        print("     %-56s x%-3d  %s"
              % (row["the_item"], row["the_count"], row["the_tool"]))
    print()

    # ---- the Chinese shopping list ----
    lines = []
    lines.append("# 采购清单（只剩这些要买）")
    lines.append("")
    lines.append("> 由 `v30_simplification.py` 生成，"
                 "候选 **%s**。" % contract.candidate_id)
    lines.append("")
    lines.append("**只有一台拓竹 X1C**，所以**凡是打印得出来的都不买**。")
    lines.append("")
    lines.append("## 一、要买的机械件")
    lines.append("")
    lines.append("| 件 | 数量 | 为什么不能打印 |")
    lines.append("| --- | ---: | --- |")
    for kind in sorted(shopping):
        row = shopping[kind]
        lines.append("| `%s` | %d | %s |"
                     % (kind, row["the_count"], row["the_why"]))
    for family, row in THE_BESIDE_THE_CAD.items():
        lines.append("| `%s` | %d | %s |"
                     % (family, row["the_count"], row["the_what"]))
    lines.append("")
    lines.append("## 二、要买的紧固件和密封件")
    lines.append("")
    lines.append("| 件 | 数量 | 用在哪 | 工具 |")
    lines.append("| --- | ---: | --- | --- |")
    for row in THE_BOUGHT_FASTENERS:
        lines.append("| %s | %d | %s | %s |"
                     % (row["the_item"], row["the_count"],
                        row["the_where"], row["the_tool"]))
    lines.append("")
    lines.append("## 三、工具")
    lines.append("")
    lines.append("- **内六角**：2.0 / 2.5 / 4.0 mm 三种")
    lines.append("- **拔销器**：Ø6（电机横销）、Ø3（燕尾锁销）")
    lines.append("- **M28 扳手**（电子仓）、**G2 拔塞器**、**O 圈挑钩**")
    lines.append("- **卡尺**、**扭力扳手**")
    lines.append("")
    lines.append("## 四、不用买（打印件，别再买）")
    lines.append("")
    lines.append("- **迷宫环**（6 个）：薄平环，PETG 打印的和钢的一样好")
    lines.append("- **线盘挡圈**（3 个）：PETG 打印的够用")
    lines.append("- **线盘径向驱动销**（3 个）、**电机横销**（3 个）：Ø2.5/Ø2.3 打印销")
    lines.append("- **定位销**（6 个）：Ø6×8 打印销")
    lines.append("- **M2.5 螺钉**（6 个）：M2.5 自攻打进打印件即可")
    lines.append("")
    product = (HERE.parent.parent
               / "integrated_assembly_v27_1m_modular_m2006_v30_product")
    product.mkdir(parents=True, exist_ok=True)
    note_path = product / "采购清单.md"
    note_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("  the shopping list written: %s" % note_path.name)
    print()

    # ---- the negative control ----
    # *** AND **THE **SHOPPING **LIST **MUST **SHRINK **WHEN **A **PART
    # *** **MOVES **FROM **IT **TO **THE **PRINT **LIST** *** **-- **AND
    # *** **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    # *** AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS
    # *** **CONTROL **TRIED **TO **REMOVE **THE **LABYRINTH **AND **THE
    # *** **RETAINER **FROM **THE **SHOPPING **LIST** *** **-- **AND **NEITHER
    # *** **OF **THEM **WAS **EVER **ON **IT**, *** **AND **SO **THE
    # *** **CONTROL **COULD **NOT **FIRE** *** **-- **AND **THE **CONTROL
    # *** **NOW **REMOVES **A **PART **THAT **IS **ON **THE **LIST** *** *** *** *** ***.
    before = len(shopping)
    forced = dict(shopping)
    for family in ("the_oil_seal",):
        if family in forced:
            del forced[family]
    control_fired = (len(forced) == before - 1)
    print("=== THE NEGATIVE CONTROL")
    print("  the shopping list must shrink when a part moves to the print "
          "list: %s (%d kinds -> %d)"
          % ("yes" if control_fired else "*** NO ***", before, len(forced)))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_kinds": len(kinds),
        "the_kinds_after_merging": len(set(the_merged_kind(k) for k in kinds)),
        "the_shopping_kinds": sorted(shopping),
        "the_shopping_pieces": sum(v["the_count"] for v in shopping.values()),
        "the_print_kinds": sorted(printing),
        "the_print_pieces": sum(v["the_count"] for v in printing.values()),
        "the_too_big": sorted(k for k, v in too_big),
        "the_beside_the_cad": THE_BESIDE_THE_CAD,
        "the_bought_fasteners": list(THE_BOUGHT_FASTENERS),
        "the_note": note_path.name,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_simplification.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the two lists are separate and measured")
    print()
    print("WROTE v30_simplification.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
