"""THE **BATCH **MOVE **TO **THE **v30's **OWN **CONTRACT** *** *** *** *** ***.

*** AND **IT **IS **WRITTEN **AS **A **SCRIPT **RATHER **THAN **BY **HAND**
*** **SO **THAT **IT **CAN **BE **RE-RUN**, *** **AND **SO **THAT **THE
*** **CHANGE **IS **THE **SAME **CHANGE **EVERY **TIME** *** *** *** *** ***.

*** AND **IT **ONLY **TOUCHES **THE **ONE **LINE** *** **-- **THE **`load_contract()`**
*** **CALL** *** **-- **AND **IT **NEVER **TOUCHES **THE **CONTRACT **FILE
*** **ITSELF** *** *** *** *** ***.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

OLD = "    contract = mct.load_contract()\n"
NEW = (
    "    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER\n"
    "    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE\n"
    "    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF\n"
    "    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE\n"
    "    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT\n"
    "    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS\n"
    "    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE\n"
    "    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.\n"
    "    import v30_machine_contract as vmc\n"
    "    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())\n"
)


def main() -> int:
    names = sys.argv[1:]
    if not names:
        print("usage: v30_move_to_v30.py <check> [<check> ...]")
        return 2
    rows = []
    for name in names:
        path = HERE / (name + ".py")
        artefact = HERE / (name + ".json")
        # *** AND **A **VOIDED **CHECK **MUST **NOT **BE **TOUCHED** *** **-- **AND
        # *** **A **VOIDED **ARTEFACT **IS **THE **RECORD **OF **A **SUPERSEDED
        # *** *** **LAW**, *** **AND **RE-RUNNING **IT **ERASES **THE **MARK** *** *** *** *** ***.
        if artefact.exists():
            try:
                old = json.loads(artefact.read_text(encoding="utf-8"))
            except Exception:
                old = {}
            if isinstance(old, dict) and old.get("the_void"):
                rows.append({"the_check": name,
                             "the_result": "VOID -- SUPERSEDED BY %s, NOT "
                                            "TOUCHED" % old.get("the_void_by")})
                continue
        if not path.exists():
            rows.append({"the_check": name, "the_result": "NO SUCH FILE"})
            continue
        text = io.open(path, encoding="utf-8").read()
        if "the_v30_machine_contract" in text:
            rows.append({"the_check": name, "the_result": "ALREADY ON THE v30"})
            continue
        if OLD not in text:
            rows.append({"the_check": name,
                         "the_result": "THE CALL LINE IS NOT THERE"})
            continue
        count = text.count(OLD)
        if count != 1:
            rows.append({"the_check": name,
                         "the_result": "%d OCCURRENCES -- NOT TOUCHED" % count})
            continue
        io.open(path, "w", encoding="utf-8", newline="").write(
            text.replace(OLD, NEW, 1))
        rows.append({"the_check": name, "the_result": "MOVED"})
    for row in rows:
        print("  %-42s %s" % (row["the_check"], row["the_result"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
