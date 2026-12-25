"""THE **STEP's **CHINESE **NAMES**, *** **REPAIRED *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-14) *** **CADQUERY's **OWN **EXPORTER **WRITES **A **UTF-8
**ASSEMBLY **NAME **DOUBLE-ENCODED** *** **-- **SO **"固定传动密封基座"
**ARRIVES **AS **"å\\x9bºå®\\x9a..."** *** **AND **A **MACHINE **SHOP
**READS **A **MANGLED **PART **NAME** *** *** *** *** ***.

*** AND **THE **FIX **IS **IN **THE **EXPORTER **TOO** *** **-- **THE
**ASSEMBLY's **NAME **IS **NOW **ASCII**, *** **AND **THERE **IS **A
**REPAIR **FOR **THE **NAMES **THAT **ARE **ALREADY **ON **DISK** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| is a name mangled? | the string, reversed once through latin-1 and back through utf-8 |
| does the repair change an ASCII name? | never -- an ASCII name has no bytes to reverse |
| does the file still read? | the STEP imported back, and it still has its solids |

THE **NEGATIVE **CONTROL**: *** **AN **ASCII **NAME **MUST **COME **OUT
**UNCHANGED** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT
**A **CONTROL** *** *** *** *** ***.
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

from generate_v27_assembly import _fix_the_mojibake  # noqa: E402

#: THE **NAME **IN **A **STEP**, *** **AND **THE **PATTERN **THAT **FINDS **IT** *** *** *** *** ***.
THE_NAME_PATTERN = re.compile(r"PRODUCT\('([^']*)'")


def the_is_mangled(name: str) -> bool:
    """**WHETHER **A **NAME **ARRIVED **DOUBLE-ENCODED** *** *** *** *** ***.
    """
    if name.isascii():
        return False
    try:
        repaired = name.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return False
    return repaired != name


def the_repair(text: str) -> str:
    """**THE **TEXT **WITH **EVERY **MANGLED **NAME **REPAIRED** *** *** *** *** ***.
    """
    def _one(match: "re.Match[str]") -> str:
        name = match.group(1)
        if not the_is_mangled(name):
            return match.group(0)
        try:
            repaired = name.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return match.group(0)
        return "PRODUCT('%s'" % repaired

    return THE_NAME_PATTERN.sub(_one, text)


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    directory = contract.delivery_directory

    print()
    print("=" * 78)
    print("THE STEP's CHINESE NAMES, REPAIRED")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    rows = []
    problems = []
    for path in sorted(directory.glob("*.step")):
        text = path.read_text(encoding="utf-8")
        names = THE_NAME_PATTERN.findall(text)
        mangled = [name for name in names if the_is_mangled(name)]
        if not mangled:
            continue
        repaired_text = the_repair(text)
        # *** AND **THE **REPAIR **MUST **ACTUALLY **CHANGE **THE **FILE** *** *** *** *** ***.
        if repaired_text == text:
            problems.append("%s: the names look mangled but the repair "
                            "changed nothing" % path.name)
            continue
        path.write_text(repaired_text, encoding="utf-8", newline="\n")
        after = THE_NAME_PATTERN.findall(path.read_text(encoding="utf-8"))
        still = [name for name in after if the_is_mangled(name)]
        if still:
            problems.append("%s: %d names are still mangled"
                            % (path.name, len(still)))
        # *** AND **THE **FILE **MUST **STILL **READ** *** *** *** *** ***.
        try:
            import cadquery as cq
            readback = cq.importers.importStep(str(path)).val()
            solids = len(readback.Solids())
        except Exception as error:
            solids = 0
            problems.append("%s: the repaired file does not read back: %s"
                            % (path.name, error))
        rows.append({"the_file": path.name,
                     "the_n_mangled": len(mangled),
                     "the_solids_after": solids})
        print("  %-48s %2d names repaired, %d solids after"
              % (path.name[:48], len(mangled), solids))
    print()

    # ---- the negative control ----
    # *** AND **AN **ASCII **NAME **MUST **COME **OUT **UNCHANGED** *** *** *** *** ***.
    ascii_name = "fixed_top_plate"
    control_fired = (the_is_mangled(ascii_name) is False
                      and the_repair("PRODUCT('%s')" % ascii_name)
                      == "PRODUCT('%s')" % ascii_name)
    # *** AND **AND **A **MANGLED **NAME **MUST **BE **REPAIRED**, *** **SO **THE
    # *** **CONTROL **IS **A **PAIR** *** *** *** *** ***.
    mangled = "SpiRobs_å\x9bºå®\x9a"
    control_fired = control_fired and the_is_mangled(mangled)
    print("=== THE NEGATIVE CONTROL")
    print("  an ASCII name must come out unchanged, and a mangled one must "
          "be repaired: %s" % ("yes" if control_fired else "*** NO ***"))
    print()
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_step_names.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every step file's names are readable")
    print()
    print("WROTE v30_step_names.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
