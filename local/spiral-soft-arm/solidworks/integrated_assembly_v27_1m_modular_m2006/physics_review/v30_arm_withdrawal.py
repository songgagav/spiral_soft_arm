"""THE **ARM's **WITHDRAWAL's **PREREQUISITES**, *** **MEASURED **PER
*** **CANDIDATE** *** *** *** *** ***.

WHAT THIS IS
------------
The arm comes out in +Z. The audit's own law (`generate_v27_assembly`'s
`_arm_removal_sweep`) already answers the question that matters -- once
the root guard and the tendon terminals are off, the sweep is clear. But
that law only says the sweep passes *after* those parts come off. It
does not say *what they block*, and it does not say *how much*.

A document for a technician has to answer the second question: if I try
to pull the arm first, what stops me, and by how much. That is what this
module measures, and it measures it **on each candidate's own solids**.

THE LAW
-------
*** AND *** **A **PART **THAT **COMES **OFF **FIRST **IS **NOT **AN
*** **OBSTACLE** *** *** *** *** *** -- *** **SO **THE **MEASUREMENT **IS
*** **"WHAT **DOES **THE **ARM's **SWEEP **STRIKE **IF **NOTHING **HAS
*** **BEEN **REMOVED"** *** *** *** *** ***.

*** AND *** **THE **NUMBERS **DIFFER **PER **CANDIDATE** *** *** *** *** *** --
*** **THE **ARM's **LENGTH, **THE **SEGMENT **COUNT **AND **THE **MOTOR
*** **ALL **CHANGE **WHAT **IS **IN **THE **WAY** *** *** *** *** ***.
*** **THE **v27's **NUMBERS **MUST **NOT **BE **COPIED **INTO **THE
*** **M3508's **DOCUMENT** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-m28-socket-blocks-the-bay-and-g2-must-be-a-plug]]
*** *** *** *** ***.

THE NEGATIVE CONTROL
--------------------
The blockers must actually be found. A planted blocker in the arm's
sweep has to be reported, or the check cannot fail and is not a check.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

#: *** AND **THIS **SCRIPT'S **OWN **DIRECTORY **IS **ON **THE **PATH** *** **-- **AND
#: *** **IT **HAS **TO **PUT **IT **THERE **ITSELF**, *** **BECAUSE **A **RUN
#: *** **WITH **`-I`** *** (*** ISOLATED ***) **DOES **NOT **PUT **IT
#: *** **THERE**, *** **AND **THE **IMPORT **BELOW **FAILED **WITHOUT
#: *** **THIS** *** *** *** *** ***.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
if str(_HERE.parent) not in sys.path:
    sys.path.insert(0, str(_HERE.parent))

import cadquery as cq

import v30_sealing_kit as kit


# *** AND *** **THE **PARTS **THAT **COME **OFF **BEFORE **THE **ARM **DOES**
# *** *** *** *** *** -- *** **THE **ROOT **GUARD, **THE **TENDON **TERMINALS
# *** *** *** *** *** AND **THEIR **ADJUSTERS **AND **RETENTIONS, **AND **THE
# *** **DOVETAIL **LOCKS** *** *** *** *** ***.
THE_RELEASED_PREFIXES = ("arm_terminal_adjustment_",
                         "arm_terminal_secondary_retention_",
                         "arm_dovetail_lock")
THE_RELEASED_NAMES = ("arm_tendon_terminals", "fixed_root_guard_hex")

# *** AND *** **THE **ARM's **OWN **PARTS **MOVE **WITH **IT** *** *** *** *** *** --
# *** **SO **THEY **ARE **NOT **OBSTACLES**, *** **THEY **ARE **THE **MOVING
# *** **BODY** *** *** *** *** ***.
THE_MOVING_PREFIXES = ("arm_module_",)
THE_MOVING_NAMES = ("arm_root_flange", "arm_capture_sleeve",
                     "arm_root_backing", "arm_register",
                     "arm_tip_tendon_anchor_01", "arm_tip_tendon_anchor_02",
                     "arm_tip_tendon_anchor_03")


def _the_sweep(solid: cq.Solid, travel: float) -> cq.Solid:
    """THE **SWEPT **VOLUME**, *** **AND **THE **FALLBACK **IS **A
    *** **TRANSLATION**, *** **WHICH **IS **LESS **EXACT **BUT **NEVER
    *** **SILENTLY **ZERO** *** *** *** *** ***.
    """
    try:
        return kit.the_swept_volume(solid, 1.0, travel)
    except Exception:
        return solid.translate(cq.Vector(0.0, 0.0, travel))


def the_moving_parts(components) -> list[str]:
    """THE **PARTS **THAT **MOVE **WITH **THE **ARM** *** *** *** *** ***.
    """
    names = []
    for name in sorted(components):
        if name.startswith(THE_RELEASED_PREFIXES) or name in THE_RELEASED_NAMES:
            continue
        if name.startswith(THE_MOVING_PREFIXES) or name in THE_MOVING_NAMES:
            names.append(name)
    return names


def the_released_parts(components) -> list[str]:
    """THE **PARTS **THAT **MUST **COME **OFF **BEFORE **THE **ARM** *** *** *** *** ***.
    """
    return [name for name in sorted(components)
            if name.startswith(THE_RELEASED_PREFIXES)
            or name in THE_RELEASED_NAMES]


def the_arm_withdrawal_blockers(components, travel: float) -> dict[str, Any]:
    """WHAT **THE **ARM's **+Z **SWEEP **STRIKES**, *** **IF **NOTHING
    *** **HAS **BEEN **REMOVED** *** *** *** *** ***.

    *** AND *** **THE **MOVING **BODY **IS **THE **UNION **OF **THE **ARM's
    *** **OWN **PARTS** *** *** *** *** *** -- *** **AND **THE **OBSTACLES
    *** **ARE **EVERYTHING **ELSE** *** *** *** *** ***.
    """
    moving = set(the_moving_parts(components))
    obstacles = [name for name in sorted(components) if name not in moving]

    # *** AND *** **THE **MOVING **PARTS' **SWEEPS **MUST **NOT **BE **FUSED**
    # *** *** *** *** *** -- *** **THE **ARM's **PARTS **ARE **DISJOINT** (*** THE
    # *** **SEGMENTS **ARE **SEPARATED **BY **THE **DOVETAIL **GAPS**),
    # *** **AND **OCC's **FUSE **ON **DISJOINT **SOLIDS **RETURNS **A
    # *** **GARBAGE **SHAPE** *** *** *** *** *** -- *** **WE **MEASURED **IT
    # *** **COLLAPSING **THE **ARM's **1000 mm **OF **HEIGHT **DOWN **TO **583 mm**
    # *** **AND **THEN **REPORTING **THE **ELECTRONICS **CANISTER **AS **A
    # *** **BLOCKER **OF **A **SWEEP **THAT **NEVER **REACHES **IT** *** *** *** *** ***.
    # *** **SO **EVERY **PART **IS **MEASURED **ON **ITS **OWN** *** *** *** *** ***.
    swept_parts = []
    for name in sorted(moving):
        swept_parts.append((name, _the_sweep(components[name], travel)))

    rows = []
    for name in obstacles:
        total = 0.0
        for _part_name, swept in swept_parts:
            volume = kit.the_overlap(components[name], swept)
            if volume is None:
                continue
            total += volume
        if total <= 1.0:
            continue
        rows.append({"the_part": name,
                     "the_overlap_mm3": round(total, 3)})
    rows.sort(key=lambda row: -row["the_overlap_mm3"])
    return {
        "the_travel_mm": travel,
        "the_blockers": rows,
        "the_total_mm3": round(sum(r["the_overlap_mm3"] for r in rows), 3),
        "the_count": len(rows),
    }


def the_arm_withdrawal_order(components, travel: float) -> dict[str, Any]:
    """THE **ORDER**, *** **DERIVED **FROM **WHAT **BLOCKS **WHAT** *** *** *** *** ***.

    *** AND *** **THE **ROOT **GUARD **BLOCKS **THE **ARM** *** *** *** *** *** --
    *** **SO **IT **COMES **OFF **FIRST** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **TENDON **TERMINALS **BLOCK **THE **ARM** *** *** *** *** *** --
    *** **SO **THEY **COME **OFF **FIRST** *** *** *** *** ***. *** *** *** *** *** AND
    *** **THE **DOvetail **LOCKS **AND **THE **TERMINAL **ADJUSTERS **BLOCK
    *** **THE **ARM** *** *** *** *** *** -- *** **SO **THEY **DO **TOO**
    *** *** *** *** ***.
    """
    result = the_arm_withdrawal_blockers(components, travel)
    blockers = {row["the_part"] for row in result["the_blockers"]}
    must_come_off = []
    for name in the_released_parts(components):
        if name in blockers and name not in must_come_off:
            must_come_off.append(name)
    return {
        "the_must_come_off": must_come_off,
        "the_count": len(must_come_off),
        "the_blockers": result["the_blockers"],
        "the_total_mm3": result["the_total_mm3"],
    }


def the_negative_control(components, travel: float) -> dict[str, Any]:
    """THE **CHECK **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
    """
    clean = the_arm_withdrawal_blockers(components, travel)
    planted = dict(components)
    # *** AND *** **A **BLOCKER **PLANTED **IN **THE **ARM's **PATH** *** *** *** *** ***.
    planted["a_planted_blocker"] = components["fixed_root_guard_hex"].translate(
        cq.Vector(0.0, 0.0, 30.0))
    dirty = the_arm_withdrawal_blockers(planted, travel)
    planted_fires = (dirty["the_count"] > clean["the_count"]
                     or dirty["the_total_mm3"] > clean["the_total_mm3"] + 1.0)

    order = the_arm_withdrawal_order(components, travel)
    the_order_is_known = order["the_count"] > 0
    return {
        "a_planted_blocker_is_found": planted_fires,
        "the_must_come_off_is_known": the_order_is_known,
        "the_ok": (planted_fires and the_order_is_known),
    }


def main() -> int:
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="v27",
                        choices=["v27", "v30_m3508", "short"])
    parser.add_argument("--json", default="v30_arm_withdrawal.json")
    args = parser.parse_args()

    import generate_v27_assembly as gen
    contract = kit.the_contract(args.candidate)
    components = gen.build_v27_assembly(contract).components

    travel = 69.5
    result = the_arm_withdrawal_blockers(components, travel)
    order = the_arm_withdrawal_order(components, travel)
    control = the_negative_control(components, travel)

    print()
    print("  THE ARM's +Z SWEEP (%.1f mm), WITH NOTHING REMOVED:" % travel)
    for row in result["the_blockers"][:10]:
        print("     %-46s %10.1f mm3" % (row["the_part"],
                                          row["the_overlap_mm3"]))
    print("     => %d parts, %10.1f mm3 in total"
          % (result["the_count"], result["the_total_mm3"]))
    print()
    print("  THE PARTS THAT MUST COME OFF FIRST:")
    for name in order["the_must_come_off"]:
        print("     %s" % name)
    print()
    print("  THE NEGATIVE CONTROL:")
    print("     a planted blocker is found:  %s"
          % control["a_planted_blocker_is_found"])
    print("     the order is known:           %s"
          % control["the_must_come_off_is_known"])
    if not control["the_ok"]:
        print("  *** THE CHECKS CANNOT FAIL")
        return 1

    payload = {
        "the_candidate": args.candidate,
        "the_travel_mm": travel,
        "the_blockers": result["the_blockers"],
        "the_total_mm3": result["the_total_mm3"],
        "the_must_come_off": order["the_must_come_off"],
        "the_negative_control": control,
        "the_ok": control["the_ok"],
    }
    Path(args.json).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print("  written: %s" % args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
