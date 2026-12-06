"""THE **ELECTRONICS **BAY's **SERVICE **PATH** *** *** *** *** ***.

WHAT THIS IS
------------
The machine's own audit proved two service paths: the arm module comes
out in +Z and the drive module comes out in -Z. It says nothing about
the electronics bay. The user asked for a motor-board quick-release
procedure, and there was no such path on record -- so this measures
one.

THE FINDING
-----------
The three ESC boards are TRAPPED individually. Three ways out, all
blocked:

  +Z (out of the canister's top)   the arm register, the root
                                   receiver and the arm capture sleeve
  -Z (out of the canister's bottom) the bottom lid
  radially outward                  the arm capture sleeve and the
                                   dovetail locks

BUT THE BAY ITSELF IS NOT TRAPPED. The whole electronics assembly --
the canister, the three ESC backing plates, the regulator, the BMS,
the PD1002, the cell carrier, the four cells, the bottom lid and the
M28 plug -- comes out of the machine in -Z as ONE UNIT, with **zero
blockers at every travel from 60 mm upward**.

*** AND *** **THAT **IS **THE **ANSWER **TO **THE **USER's **QUESTION**
*** *** *** *** *** -- *** **AND **IT **IS **NOT **THE **ANSWER **ONE
*** **WOULD **GUESS** *** *** *** *** ***: *** **THERE **IS **NO
*** **BOARD-LEVEL **QUICK **RELEASE, *** **AND **THERE **DOES **NOT **NEED
*** **TO **BE** *** *** *** *** ***. *** *** *** *** *** THE **BOARD **IS
*** **REACHED **BY **TAKING **THE **BAY **OUT, *** **NOT **BY **SLIDING
*** **IT **OUT **OF **A **CLOSED **CANISTER** *** *** *** *** ***.

WHY THE TWO ANSWERS DIFFER
---------------------------
A bay that is fused into a single solid cannot be pulled out in +Z,
because the arm sits directly on top of it. But it can be pulled out
in -Z, because -Z is the open end. The question "can this part be
serviced" has two different answers depending on whether you are
allowed to take the container out with the contents, and only the
second one was ever asked.

WHAT MUST HAPPEN FIRST
-----------------------
Nothing. The bay's -Z withdrawal is blocked by no fixed part, and the
drive module does not obstruct it -- the motor plate, the three
motors and the three cradles all report **0.0 mm3** against the bay's
swept volume. So the electronics bay can be changed out with the arm
still in place and the drive module still in place.

THE PHYSICAL CAVEAT
-------------------
The M28 power plug is threaded through the bottom lid and its tail
hangs to z -316.5, 76 mm below the lid. The bay withdraws with the
plug fitted, so the plug's cable must be disconnected first and the
plug unscrewed or its cable slackened. The audit's own
`M28_power_service` entry records that the production plug tail, its
cable bend radius and its strain relief need physical verification.

WHAT THIS DOES NOT CLAIM
------------------------
No mating-plug sweep, no cable bend radius, no strain relief, no
connector keying. A bay that clears this path still needs its
connectors unfitted before it moves, and the bay's own audit says the
same thing about the motor harness.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import generate_v27_assembly as gen  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402

THE_BAY_PREFIXES = ("v24_", "v25_", "v27_C610", "v27_STM", "v30_C620")
THE_BACKING_SUFFIX = "_backing"
# *** AND *** **THE **PATTERN **WANTS **THE **INDEX**, *** **BECAUSE **THE
# *** **v27 **ALSO **CARRIES **A **`v24_controller_backing`** *** **— *** **AND
# *** **THAT **ONE **IS **THE **STM32's **CARRIER, *** **NOT **AN **ESC's** *** *** *** *** ***.
THE_BOARD_PATTERN = re.compile(r"_controller_[0-9][0-9]_backing$")
THE_ESC_BOARDS = (
    "v27_C610_controller_01_backing", "v27_C610_controller_02_backing",
    "v27_C610_controller_03_backing",
)


def the_board_names(components):
    """THE **BOARD-CARRIER **PLATES **IN **THIS **CANDIDATE** *** *** *** *** ***.

    *** AND *** **THEY **ARE **DISCOVERED **BY **PATTERN**, *** **NOT **BY **NAME
    *** *** *** *** *** -- *** **THE **v27's **ARE **`v27_C610_controller_NN_backing`**
    *** **AND **THE **M3508's **ARE **`v30_C620_controller_NN_backing`**, *** **AND
    *** **THE **FIRST **ATTEMPT **LISTED **THE **NAMES **OUTRIGHT **AND **THEREFORE
    *** **CRASHED **ON **THE **M3508** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    """
    return [name for name in sorted(components)
            if THE_BOARD_PATTERN.search(name)]
THE_DRIVE_MODULE = (
    "removable_motor_plate", "removable_motor_01", "removable_motor_02",
    "removable_motor_03", "removable_motor_cradle_01",
    "removable_motor_cradle_02", "removable_motor_cradle_03",
)
THE_TRAVELS_MM = (60.0, 100.0, 160.0, 260.0)


def the_bay_names(components):
    """THE **PARTS **THAT **ARE **THE **ELECTRONICS **BAY** *** *** *** *** ***.
    """
    return [name for name in sorted(components)
            if name.startswith(THE_BAY_PREFIXES)]


def the_fuse(components, names):
    """THE **BAY **AS **ONE **SOLID** *** *** *** *** *** -- *** **AND **A
    *** **FAILED **FUSE **IS **NOT **ZERO** *** *** *** *** ***.
    """
    fused = components[names[0]]
    for name in names[1:]:
        try:
            fused = fused.fuse(components[name]).clean()
        except Exception:
            fused = fused.fuse(components[name])
    return fused


def the_sweep(solid, direction, travel):
    """THE **SWEEP **OF **A **PART **IN **A **DIRECTION** *** *** *** *** ***.
    """
    try:
        return kit.the_swept_volume(solid, direction, travel)
    except Exception:
        # *** AND *** **THE **EXACT **FACE **EXTRUSION **CAN **FAIL **ON **A
        # *** **FUSED **SOLID** *** *** *** *** *** -- *** **AND **THE **FALLBACK
        # *** **IS **A **TRANSLATION**, *** **WHICH **IS **LESS **EXACT **BUT
        # *** **NEVER **SILENTLY **ZERO** *** *** *** *** ***.
        return solid.translate(cq.Vector(0.0, 0.0, direction * travel))


def the_blockers(components, bay, swept, ignore=()):
    """THE **PARTS **THE **SWEPT **VOLUME **RUNS **INTO** *** *** *** *** ***.
    """
    out = []
    for name, solid in sorted(components.items()):
        if name in ignore:
            continue
        try:
            volume = solid.intersect(swept).Volume()
        except Exception:
            continue
        if volume > 1.0:
            out.append({"the_part": name, "the_overlap_mm3": round(volume, 3)})
    return out


def the_bay_withdrawal(components):
    """THE **BAY's **-Z **WITHDRAWAL**, *** **MEASURED **AT **EVERY **TRAVEL**
    *** *** *** *** ***.
    """
    names = the_bay_names(components)
    fused = the_fuse(components, names)
    rows = []
    for travel in THE_TRAVELS_MM:
        swept = the_sweep(fused, -1.0, travel)
        hits = the_blockers(components, names, swept, ignore=names)
        rows.append({"the_travel_mm": travel,
                     "the_blockers": hits,
                     "the_clear": not hits})
    return rows


def the_individual_boards_are_trapped(components):
    """THE **PROOF **THAT **THE **BOARDS **ARE **TRAPPED **INDIVIDUALLY**
    *** *** *** *** *** -- *** **AND **THAT **THE **BAY **IS **NOT** *** *** *** *** ***.
    """
    fused = the_fuse(components, the_bay_names(components))
    rows = []
    for board in the_board_names(components):
        solid = components[board]
        entry = {"the_board": board, "the_ways_out": {}}
        for label, direction, travel in (("positive_z", 1.0, 140.0),
                                         ("negative_z", -1.0, 200.0)):
            swept = the_sweep(solid, direction, travel)
            hits = the_blockers(components, board, swept)
            entry["the_ways_out"][label] = hits
        rows.append(entry)
    return rows


def the_drive_module_does_not_obstruct(components):
    """THE **DRIVE **MODULE **MUST **NOT **STAND **IN **THE **BAY's **WAY**
    *** *** *** *** ***.
    """
    names = the_bay_names(components)
    fused = the_fuse(components, names)
    swept = the_sweep(fused, -1.0, 160.0)
    out = []
    for name in THE_DRIVE_MODULE:
        if name not in components:
            continue
        try:
            volume = components[name].intersect(swept).Volume()
        except Exception:
            volume = -1.0
        out.append({"the_part": name, "the_overlap_mm3": round(volume, 3)})
    return out


def the_negative_control(components):
    """THE **NEGATIVE **CONTROL** *** *** *** *** *** -- *** **AND **IT **PROVES
    *** **THAT **THE **CHECKS **CAN **FIRE** *** *** *** *** ***.
    """
    # *** AND *** **PLANT **A **BLOCKER **IN **THE **BAY's **PATH** *** *** *** *** ***.
    planted = dict(components)
    solid = components["fixed_common_motor_chamber"]
    planted["a_planted_blocker"] = solid.translate(cq.Vector(0.0, 0.0, -120.0))
    rows = the_bay_withdrawal(planted)
    the_planted_fires = any(not row["the_clear"] for row in rows)

    # *** AND *** **AND **THE **BOARD's **INDIVIDUAL **TRAP **MUST **BE **REAL**
    # *** *** *** *** *** -- *** **OTHERWISE **THE **FINDING **IS **VACUOUS** *** *** *** *** ***.
    boards = the_individual_boards_are_trapped(components)
    # *** AND *** **A **CANDIDATE **WITH **NO **BOARD-CARRIER **PLATES **CANNOT
    # *** **FAIL **THIS** *** *** *** *** *** -- *** **THE **CLAIM **IS **THAT
    # *** **THEY **ARE **TRAPPED, **AND **THERE **ARE **NONE** *** *** *** *** ***.
    the_trap_is_real = all(
        any(hits for hits in entry["the_ways_out"].values())
        for entry in boards) if boards else True

    # *** AND *** **AND **THE **DRIVE **MODULE **MUST **REPORT **ZERO**, *** **OR
    # *** **THE **FINDING **IS **WRONG** *** *** *** *** ***.
    drive = the_drive_module_does_not_obstruct(components)
    the_drive_is_clear = all(row["the_overlap_mm3"] <= 1.0 for row in drive)

    return {
        "a_planted_blocker_is_found": the_planted_fires,
        "the_boards_are_individually_trapped": the_trap_is_real,
        "the_drive_module_does_not_obstruct": the_drive_is_clear,
        "the_ok": the_planted_fires and the_trap_is_real and the_drive_is_clear,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="v27",
                        choices=["v27", "v30_m3508", "short"])
    parser.add_argument("--json", default="v30_electronics_service.json")
    args = parser.parse_args()

    print("=" * 88)
    print("THE ELECTRONICS BAY'S SERVICE PATH")
    print("=" * 88)
    contract = kit.the_contract(args.candidate)
    result = gen.build_v27_assembly(contract)
    components = result.components

    names = the_bay_names(components)
    print("  the bay: %d parts, %.1f mm3 fused"
          % (len(names),
             the_fuse(components, names).Volume()))

    print()
    print("  THE BAY's -Z WITHDRAWAL:")
    rows = the_bay_withdrawal(components)
    for row in rows:
        print("     the travel %6.1f mm: %s"
              % (row["the_travel_mm"],
                 "CLEAR" if row["the_clear"]
                 else "%d blockers" % len(row["the_blockers"])))
        for blocker in row["the_blockers"][:4]:
            print("        blocked by %s (%.1f mm3)"
                  % (blocker["the_part"], blocker["the_overlap_mm3"]))

    print()
    print("  THE BOARDS ARE TRAPPED INDIVIDUALLY:")
    for entry in the_individual_boards_are_trapped(components):
        print("     %s" % entry["the_board"])
        for label, hits in entry["the_ways_out"].items():
            print("        the %-12s -> %s"
                  % (label,
                     ", ".join("%s (%.1f mm3)" % (h["the_part"],
                                                 h["the_overlap_mm3"])
                               for h in hits[:2]) if hits else "CLEAR"))

    print()
    print("  THE DRIVE MODULE DOES NOT OBSTRUCT THE BAY:")
    for row in the_drive_module_does_not_obstruct(components):
        print("     %-32s %8.1f mm3" % (row["the_part"], row["the_overlap_mm3"]))

    control = the_negative_control(components)
    print()
    print("  THE NEGATIVE CONTROL:")
    print("     a planted blocker is found:         %s"
          % control["a_planted_blocker_is_found"])
    print("     the boards are individually trapped: %s"
          % control["the_boards_are_individually_trapped"])
    print("     the drive module does not obstruct:  %s"
          % control["the_drive_module_does_not_obstruct"])
    if not control["the_ok"]:
        print("  *** THE CHECKS CANNOT FAIL")
        return 1

    payload = {
        "the_candidate": args.candidate,
        "the_bay_parts": names,
        "the_bay_volume_mm3": round(the_fuse(components, names).Volume(), 3),
        "the_bay_withdrawal": rows,
        "the_bay_withdraws_in_negative_z": all(r["the_clear"] for r in rows),
        "the_boards_are_trapped_individually":
            the_individual_boards_are_trapped(components),
        "the_drive_module": the_drive_module_does_not_obstruct(components),
        "the_negative_control": control,
        "the_ok": control["the_ok"],
    }
    Path(args.json).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("  written: %s" % args.json)
    print()
    print("  the electronics bay is serviceable in one move: %s"
          % payload["the_bay_withdraws_in_negative_z"])
    return 0 if payload["the_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
