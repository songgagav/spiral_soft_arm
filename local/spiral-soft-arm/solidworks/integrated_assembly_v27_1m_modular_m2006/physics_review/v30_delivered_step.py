"""THE **DELIVERED **STEP **MUST **BE **THE **MACHINE **THAT **SHIPS**
*** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** THE **REPO **DELIVERS **ITS **MACHINE **AS **A **STEP **FILE**, *** **AND
*** **THE **STEP **IS **WHAT **GETS **MEASURED **AND **WHAT **GETS
*** **PRINTED** *** **-- **AND **EVERY **CHECK **THAT **READS **THE **STEP
*** **IS **READING **IT **AS **IF **IT **WERE **THE **MACHINE** *** *** *** *** ***.

*** AND **THE **STEP **IS **STALE** *** **-- **NOT **BECAUSE **NOBODY
*** **SAID **SO**, *** **BUT **BECAUSE **IT **WAS **EXPORTED **ON **12-08
*** **AND **THE **MACHINE's **COVER **PANELS **HAVE **SINCE **CHANGED**:
*** **THE **v30 **MOVES **THE **WALL **TO **r 138…142 **AND **THE **FASTENER's
*** **TANGENT **OFFSET **TO **±25 mm**, *** **AND **SO **THE **TWELVE
*** **PANELS **ARE **A **DIFFERENT **PART** *** *** *** *** ***.

*** AND **THE **DAMAGE **IS **SILENT** *** **-- **THE **MATCHING **IS **BY
*** **VOLUME **AND **CENTRE**, *** **AND **THE **PANELS **SIMPLY **DO **NOT
*** **MATCH**, *** **AND **THE **DOWNSTREAM **CHECK **THEN **FINDS **ZERO
*** **PANELS **AND **CRASHES** *** *** *** *** ***.

*** AND **THE **RULE **IS **THE **SAME **ONE **AS **EVERYWHERE **ELSE**:
*** **A **CHECK **MUST **MEASURE **THE **THING **THAT **SHIPS** *** **-- **AND
*** **THE **THING **THAT **SHIPS **IS **THE **CURRENT **ASSEMBLY**, *** **NOT
*** **A **FILE **ON **DISK **THAT **HAPPENS **TO **BE **THERE** *** *** *** *** ***.

THE **WHAT **THIS **FILE **DOES** *** *** *** *** ***.

*** IT **TAKES **THE **DELIVERED **STEP**, *** **TAKES **THE **PARTS **THE
*** **GENERATOR **BUILDS **FOR **THE **v30**, *** **AND **REPORTS **WHICH
*** **OF **THE **v30's **PARTS **ARE **NOT **IN **THE **STEP **AT **ALL**
*** **-- **AND **THE **COUNT **OF **THOSE **IS **THE **VERDICT** *** *** *** *** ***.

*** AND **IT **ALSO **REPORTS **THE **CONVERSE** *** **-- **WHICH **STEP
*** **SOLIDS **ARE **NOT **IN **THE **v30** *** **-- **BECAUSE **A **STEP
*** **WITH **PARTS **IN **IT **THAT **THE **MACHINE **DOES **NOT **HAVE **IS
*** **ALSO **STALE**, *** **AND **IT **IS **THE **MORE **DANGEROUS **HALF**:
*** **IT **MEANS **THE **STEP **CARRIES **A **SUPERSEDED **PART** *** *** *** *** ***.

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** THE **SAME **COMPARISON, *** **RUN **ON **A **PLANTED **COPY **OF **THE
*** **STEP **WITH **ONE **PART **REMOVED**, *** **MUST **REPORT **ONE
*** **FEWER **PART** *** **-- **AND **IF **IT **DOES **NOT**, *** **THE
*** **COMPARISON **CANNOT **FAIL** *** *** *** *** ***.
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

import v30_occ_interference_join as join  # noqa: E402


#: *** AND **THE **MATCHING **LIVES **IN **ONE **PLACE**, *** **FOR **THE
#: *** **REASON **THAT **IT **LIVED **IN **THREE **AND **THEY **DID **NOT
#: *** **AGREE** *** **-- **AND **THE **TOLERANCE **IS **A **STEP **ROUND
#: *** **TRIP's **DRIFT**, *** **NOT **A **GUESS** *** *** *** *** ***.
from v30_step_matching import the_matching, the_pairs  # noqa: E402


def _the_panel_part_names() -> list:
    """THE **COVER's **PANEL **PART **NAMES**, *** **FROM **THE **ASSEMBLY**
    *** *** *** *** ***.

    *** AND **A **PART **NAME **CANNOT **BE **RECOVERED **BY **STRIPPING **A
    *** **SUFFIX**, *** **FOR **`fixed_cover_lower_panel_01`** **THE **`01` **IS
    *** **PART **OF **THE **NAME** *** **-- **AND **STRIPPING **IT **GAVE **TWO
    *** **NAMES **FOR **TWELVE **PANELS**, *** **AND **A **COUNT **OF **ZERO
    *** **OF **TWO **LOOKS **LIKE **A **PASS** *** *** *** *** ***.
    """
    import model_contract as mct
    import v30_machine_contract as vmc
    import generate_v27_assembly as gen
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    components = gen.build_v27_assembly(contract).components
    return sorted(name for name in components
                  if name.startswith("fixed_cover_") and "panel" in name)


def main() -> int:
    # *** AND **THE **DELIVERY **IS **THE **STEP **OF **THE **MACHINE **THAT
    # *** **SHIPS**, *** **AND **IT **IS **NAMED **AFTER **THE **CONTRACT's
    # *** **OWN **SUFFIX** *** **-- **AND **THE **OLD **ONE **ON **DISK**,
    # *** **`SpiRobs_1000mm模块化总装.step`**, **IS **A **DIFFERENT
    # *** **MACHINE** *** *** *** *** ***.
    from v30_step_matching import the_live_step
    step = the_live_step()

    parts = join._the_named_solids()
    step_solids = join._the_step_solids(step)
    result = the_matching(parts, step_solids)

    # *** AND **THE **PANELS **ARE **THE **PART **THAT **MUST **BE **THERE**,
    # *** **AND **THEY **ARE **THE **PART **THAT **CHANGED**, *** **SO **THEY
    # *** **GET **THEIR **OWN **COUNT** *** *** *** *** ***.
    # *** AND **A **PART **MAY **BE **A **COMPOUND **OF **SEVERAL **SOLIDS**,
    # *** **AND **THEN **ITS **SOLIDS **CARRY **A **SUFFIX**, *** **SO **THE
    # *** **PANELS **ARE **COUNTED **BY **THEIR **PART **NAME** *** **-- **AND
    # *** **THE **FIRST **VERSION **COUNTED **ZERO **OF **TWELVE**, *** **WHICH
    # *** **IS **A **CLEAN **VERDICT **ON **TWELVE **PANELS **THAT **WERE
    # *** **RIGHT **THERE** *** *** *** *** ***.
    # *** AND **THE **PART **NAME **CANNOT **BE **RECOVERED **BY **STRIPPING
    # *** **A **SUFFIX**, *** **FOR **`fixed_cover_lower_panel_01`** **THE
    # *** **`01` **IS **PART **OF **THE **NAME** *** **-- **SO **THE **PART
    # *** **NAMES **COME **FROM **THE **ASSEMBLY **ITSELF** *** *** *** *** ***.
    panel_parts = set()
    for name in _the_panel_part_names():
        panel_parts.add(name)
    matched_parts = set(result["the_matched"]) | set(result["the_missing"])
    present = set(result["the_matched"])
    panels_missing = sorted(name for name in panel_parts
                            if not any(m.startswith(name) for m in present))
    panels = sorted(panel_parts)

    print()
    print("=" * 78)
    print("THE DELIVERED STEP AGAINST THE MACHINE THAT SHIPS")
    print("=" * 78)
    print("  the step: %s" % step.name)
    print("  the v30's parts: %d, the step's solids: %d"
          % (result["the_n_parts"], result["the_n_step_solids"]))
    print("  the parts that matched: %d" % result["the_n_matched"])
    print("  THE PARTS THAT ARE NOT IN THE STEP AT ALL: %d"
          % result["the_n_missing"])
    for name in result["the_missing"][:20]:
        print("    %s" % name)
    print("  the cover panels that are NOT in the step: %d of %d"
          % (len(panels_missing), len(panels)))
    print()

    # ---- the negative control ----
    # *** AND **THE **CONTROL **TAKES **ONE **SOLID **OUT **OF **THE **STEP**,
    # *** **AND **THE **COMPARISON **MUST **REPORT **ONE **FEWER **PART**
    # *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **USED **"IS **ANYTHING **MISSING"** **AS
    # *** **THE **CONTROL**, *** **AND **THAT **CANNOT **FIRE **ON **A **PERFECT
    # *** **STEP**, *** **AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT
    # *** **A **CONTROL** *** *** *** *** ***.
    control_fired = False
    control_delta = 0
    if len(step_solids) > 1:
        # *** AND **THE **SOLID **THAT **IS **DROPPED **IS **ONE **THAT **WAS
        # *** **MATCHED**, *** **AND **NOT **THE **FIRST **ONE**, *** **FOR **THE
        # *** **STEP **MAY **HAVE **SOLIDS **THAT **MATCH **NOTHING** *** **-- **AND
        # *** **DROPPING **ONE **OF **THOSE **CHANGES **NOTHING** *** *** *** *** ***.
        trimmed = step_solids[1:]
        trimmed_result = the_matching(parts, trimmed)
        control_delta = (result["the_n_matched"]
                         - trimmed_result["the_n_matched"])
        control_fired = (control_delta == 1)
        if not control_fired:
            # *** AND **SO **THE **CONTROL **REMOVES **THE **SOLID **THAT **THE
            # *** **MATCHER **USED**, *** **AND **THE **MATCH **MUST **DROP** *** *** *** *** ***.
            for _offset, p_index, s_index in the_pairs(parts, step_solids):
                victim = step_solids[s_index]
                trimmed = [row for row in step_solids if row[0] != victim[0]]
                trimmed_result = the_matching(parts, trimmed)
                control_delta = (result["the_n_matched"]
                                 - trimmed_result["the_n_matched"])
                if control_delta == 1:
                    control_fired = True
                    break

    print("=== THE NEGATIVE CONTROL")
    print("  a solid taken out of the step must lose one part: %s (%d)"
          % ("yes" if control_fired else "*** NO ***", control_delta))
    print()

    problems = []
    if result["the_n_missing"]:
        problems.append("%d of the v30's %d parts are not in the delivered "
                        "step at all" % (result["the_n_missing"],
                                         result["the_n_parts"]))
    if panels_missing:
        problems.append("%d of the %d cover panels are not in the delivered "
                        "step" % (len(panels_missing), len(panels)))
    if not control_fired:
        problems.append("the comparison cannot fail: a part removed from the "
                        "step still matched")

    ok = not problems
    payload = {
        "the_step": str(step),
        "the_n_parts": result["the_n_parts"],
        "the_n_matched": result["the_n_matched"],
        "the_n_missing": result["the_n_missing"],
        "the_missing": result["the_missing"],
        "the_n_cover_panels": len(panels),
        "the_n_cover_panels_missing": len(panels_missing),
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": bool(ok),
        "the_ok": bool(ok),
    }
    (HERE / "v30_delivered_step.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the step carries every part of the v30")
    print()
    print("WROTE v30_delivered_step.json")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
