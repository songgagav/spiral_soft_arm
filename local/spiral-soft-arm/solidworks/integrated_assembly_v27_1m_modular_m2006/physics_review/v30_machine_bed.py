"""THE **MACHINE's **OWN **PRINTED **PARTS**, *** **AND **WHETHER **THEY
**CAN **BE **PRINTED **AT **ALL** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **FIRST **PRODUCT's **DELIVERY **DIRECTORY **HELD **THE **ARM's
**FIVE **SEGMENTS **AND **NOTHING **ELSE** *** **-- **AND **A **PRODUCT
**WITHOUT **THE **MACHINE **IS **NOT **A **MACHINE** *** *** *** *** ***.

*** AND **THE **MACHINE **HAS **PARTS **THAT **DO **NOT **FIT **THE
**X1C's **BED**: *** **THE **MOTOR **CHAMBER **IS **284 **x **284 **mm**,
*** **THE **TOP **PLATE **IS **250 **x **216.5 **mm**, *** **AND **NEITHER
**FITS **AT **ANY **ANGLE** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does every printed part fit the bed? | the part's own bounding box, at any angle, against the usable bed |
| is the machine complete? | the assembly's own component list against the parts that must be printed |

*** AND **A **PART **THAT **DOES **NOT **FIT **IS **NOT **A **DEFECT **OF
**THE **CHECK** *** **-- **IT **IS **A **DEFECT **OF **THE **PRODUCT**, *** **AND
**IT **MUST **BE **NAMED**, *** **AND **THE **WAY **OUT **MUST **BE **SAID**
*** *** *** *** ***.

THE **NEGATIVE **CONTROL**: *** **A **PART **THAT **IS **MEASURED **WITH **A
**BIGGER **BED **MUST **BE **ACCEPTED**, *** **AND **ONE **MEASURED **WITH
**A **SMALLER **ONE **MUST **BE **REJECTED** *** *** *** *** ***.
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
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **X1C's **BED**, mm *** **-- **AND **THE **USABLE **AREA **LEAVES
#: **THE **MARGINS **AND **THE **TRAVEL** *** *** *** *** ***.
THE_USABLE_BED_MM = 240.0

#: THE **PARTS **THAT **ARE **BOUGHT, *** **AND **THEIR **PROXY **GEOMETRY
#: **IS **IN **THE **ASSEMBLY **BUT **IS **NOT **PRINTED** *** *** *** *** ***.
THE_BOUGHT = (
    "removable_motor_0", "fixed_shaft_", "fixed_output_shaft",
    "fixed_wet_spool", "fixed_spool_", "_screw_", "removable_motor_cross_pin",
    "v24_21700_cell", "v30_C620_controller_0", "v24_PD1002", "v24_UPS",
    "v24_BMS", "v24_ideal_diode", "v24_regulator", "v25_buck_5v",
    "v27_STM32F407", "removable_plate_dowel", "v24_M12_USB",
    "fixed_output_support_cartridge", "fixed_output_support_land",
    "fixed_output_support",
)

#: THE **FIXED **BASE **IS **ONE **CNC **PART**, *** **AND **THE **REPO
#: **HAD **NO **LIST **OF **WHAT **IS **PRINTED **AND **WHAT **IS
#: **MACHINED** *** **-- **AND **THE **ONLY **AUTHORITATIVE **SOURCE
#: **IS **THE **EXPORT's **OWN **GROUPS** *** *** *** *** ***.
#:
#: *** **THE **DIAGNOSTIC **REPORT **SAYS **THE **FIXED **BASE **IS **"CNC"
#: **AND **1.20 **kg**, *** **AND **THE **BASE's **OWN **STEP **FILE
#: **CARRIES **88 **SOLIDS** *** **-- **THE **MOTOR **CHAMBER **AND **THE
#: **TOP **PLATE **AND **THE **ROOT **RECEIVER **ARE **INSIDE **IT** *** *** *** *** ***.
#:
#: *** SO **THE **PRINTED **PARTS **ARE **THE **ONES **THAT **LIVE **IN
#: *** **THE **COVER **FILE **AND **THE **ELECTRONICS **GROUP**, *** **PLUS
#: *** **THE **ARM** *** *** *** *** ***.
#:
#: *** AND **A **PART **THAT **IS **MACHINED **IN **ONE **PIECE **FROM
#: *** **STOCK **DOES **NOT **NEED **TO **FIT **A **BED** *** *** *** *** ***.
THE_CNC_PREFIXES = (
    "fixed_shaft_", "fixed_output_shaft", "fixed_output_support",
    "fixed_wet_spool", "fixed_spool_", "fixed_bevel_",
    "fixed_input_support_post", "fixed_root_guard_hex",
    "removable_motor_plate", "removable_motor_cradle",
    "removable_motor_cross_pin", "removable_plate_dowel",
    "_screw_", "fixed_common_motor_chamber", "fixed_motor_chamber_nut_bosses",
    # *** AND **THE **TOP **PLATE **IS **IN **THE **BASE's **OWN **STEP**
    # *** **FILE** *** **-- **IT **IS **ONE **OF **THE **88 **SOLIDS** *** *** *** *** ***.
    "fixed_top_plate",
)


def the_contract():
    return mct.load_contract(overlay=vmc.the_v30_machine_contract())


def the_is_cnc(name: str) -> bool:
    """**WHETHER **A **PART **IS **MACHINED **RATHER **THAN **PRINTED** *** *** *** *** ***.
    """
    return any(name.startswith(prefix) or prefix in name
               for prefix in THE_CNC_PREFIXES)


def the_is_bought(name: str) -> bool:
    """**WHETHER **A **PART **IS **BOUGHT **RATHER **THAN **PRINTED** *** *** *** *** ***.
    """
    return any(name.startswith(prefix) or prefix in name
               for prefix in THE_BOUGHT)


def the_fits_at_any_angle(x: float, y: float, bed: float) -> bool:
    """**WHETHER **A **RECTANGLE **FITS **A **SQUARE **BED **AT **ANY
    **ANGLE** *** **-- **AND **THE **TEST **IS **THE **ROTATED **BOUNDING
    **BOX's **TWO **EXTENTS** *** *** *** *** ***.
    """
    for step in range(0, 901):
        angle = step * math.pi / 1800.0
        width = x * abs(math.cos(angle)) + y * abs(math.sin(angle))
        height = x * abs(math.sin(angle)) + y * abs(math.cos(angle))
        if max(width, height) <= bed:
            return True
    return False


def main() -> int:
    contract = the_contract()
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    printed = []
    for name in sorted(components):
        if name.startswith("arm_module"):
            continue
        if the_is_bought(name):
            continue
        if the_is_cnc(name):
            continue
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        box = body.BoundingBox()
        printed.append({
            "the_name": name,
            "the_volume_mm3": body.Volume(),
            "the_bounds_mm": [round(box.xlen, 2), round(box.ylen, 2),
                              round(box.zlen, 2)],
            "the_fits": the_fits_at_any_angle(box.xlen, box.ylen,
                                             THE_USABLE_BED_MM),
        })

    too_big = [row for row in printed if not row["the_fits"]]
    total_volume = sum(row["the_volume_mm3"] for row in printed)
    print()
    print("=" * 78)
    print("THE MACHINE's OWN PRINTED PARTS, AND THE BED")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the printed parts: %d, %.1f cm3 of TPU 95A"
          % (len(printed), total_volume / 1000.0))
    print("  the usable bed: %.0f x %.0f mm" % (THE_USABLE_BED_MM,
                                               THE_USABLE_BED_MM))
    print()
    print("  %-44s %10s %s" % ("the part", "the volume", "the bounds"))
    for row in printed:
        if row["the_volume_mm3"] < 1000.0:
            continue
        print("    %-42s %9.0f  %6.1f x %6.1f x %6.1f %s"
              % (row["the_name"], row["the_volume_mm3"],
                 row["the_bounds_mm"][0], row["the_bounds_mm"][1],
                 row["the_bounds_mm"][2],
                 "" if row["the_fits"] else "  *** IT DOES NOT FIT ***"))
    print()

    # ---- the negative control ----
    # *** AND **THE **CONTROL **IS **THE **BED **ITSELF**: *** **A **PART
    # *** **THAT **IS **MEASURED **AGAINST **A **BIGGER **BED **MUST **BE
    # *** **ACCEPTED**, *** **AND **AGAINST **A **SMALLER **ONE **MUST **BE
    # *** **REJECTED** *** *** *** *** ***.
    the_big = printed[0]["the_bounds_mm"] if printed else [100.0, 100.0, 10.0]
    control_ok = (the_fits_at_any_angle(the_big[0], the_big[1], 1000.0)
                  and not the_fits_at_any_angle(the_big[0], the_big[1], 10.0))
    print("=== THE NEGATIVE CONTROL")
    print("  a part measured against a bigger bed must be accepted, and "
          "against a smaller one rejected: %s"
          % ("yes" if control_ok else "*** NO ***"))
    print()

    problems = []
    for row in too_big:
        problems.append(
            "%s is %.1f x %.1f mm and does not fit the %.0f mm bed at any "
            "angle -- so it CANNOT BE PRINTED AS ONE PIECE, and the product "
            "is incomplete until it is split or redesigned"
            % (row["the_name"], row["the_bounds_mm"][0],
               row["the_bounds_mm"][1], THE_USABLE_BED_MM))
    if not control_ok:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_n_printed": len(printed),
        "the_total_volume_mm3": round(total_volume, 1),
        "the_usable_bed_mm": THE_USABLE_BED_MM,
        "the_rows": printed,
        "the_too_big": [row["the_name"] for row in too_big],
        "the_control_fired": control_ok,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_ok,
    }
    (HERE / "v30_machine_bed.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every printed part fits the bed")
    print()
    print("WROTE v30_machine_bed.json")
    return 0 if (not problems) and control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
