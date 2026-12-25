"""THE **ONE **WAY **TO **ASK **"IS **THIS **PART **IN **THAT **STEP"**
*** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** THE **REPO **MATCHES **A **STEP's **SOLIDS **TO **THE **PARTS **THE
*** **GENERATOR **BUILDS **BY **VOLUME **AND **CENTRE**, *** **AND **IT **DOES
*** **IT **IN **THREE **PLACES** *** **-- **AND **THEY **DID **NOT **AGREE**
*** *** *** *** ***.

*** AND **THE **EXACT **COMPARISON **IS **TOO **TIGHT**: *** **A **STEP **ROUND
*** **TRIP **MOVES **THE **NUMBERS**, *** **AND **SO **THE **TOLERANCE **MUST
*** **BE **RELATIVE **TO **THE **VOLUME** *** **-- **A **PART **OF **1e6 **mm³
*** **GETS **A **TOLERANCE **OF **10 **mm³**, *** **AND **A **PART **OF **1e3
*** **mm³ **GETS **0.01 **mm³** *** *** *** *** ***.

*** AND **THE **SECOND **TRAP **IS **THE **UNIQUE **MATCH**: *** **SIX **OF
*** **THE **COVER's **PANELS **HAVE **THE **SAME **VOLUME **AND **THE **SAME
*** **CENTRE **HEIGHT**, *** **AND **SO **A **MATCH **MUST **BE **THE **CLOSEST
*** **PAIR **OVER **THE **WHOLE **SET**, *** **AND **TAKEN **GLOBALLY** *** **-- **A
*** **GREEDY **NEAREST **PER **SOLID **LEAVES **PARTS **UNMATCHED **THAT **ARE
*** **THERE** *** *** *** *** ***.

THE **THE **TOLERANCES** *** *** *** *** ***.

*** A **VOLUME **IS **IN **MILLIMETRE **CUBED, *** **AND **A **CENTRE **IS
*** **IN **MILLIMETRES**, *** **AND **THEY **ARE **NOT **THE **SAME **UNIT**
*** **-- **AND **SO **THEY **GET **THEIR **OWN **TOLERANCES** *** *** *** *** ***.
"""
from __future__ import annotations

from pathlib import Path

#: THE **DIRECTORY **THE **STEPS **LIVE **IN** *** *** *** *** ***.
HERE = Path(__file__).resolve().parent
if str(HERE) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(HERE))
if str(HERE.parent) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(HERE.parent))


def the_live_step(contract=None) -> Path:
    """THE **STEP **OF **THE **MACHINE **THAT **SHIPS** *** *** *** *** ***.

    *** AND **THE **NAME **CARRIES **THE **CONTRACT's **OWN **SUFFIX**, *** **SO
    *** **THE **CANDIDATE **IS **IN **THE **FILENAME** *** **-- **AND **THE
    *** **OLD **STEP, **`SpiRobs_1000mm模块化总装.step`**, **IS **A **DIFFERENT
    *** **MACHINE**, *** **EXPORTED **ON **12-08**, *** **AND **ITS **TWELVE
    *** **COVER **PANELS **ARE **NOT **THE **v30's** *** *** *** *** ***.
    """
    if contract is None:
        import model_contract as mct
        import v30_machine_contract as vmc
        contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    return HERE.parent / ("SpiRobs%s模块化总装.step"
                          % contract.output_directory_suffix)


#: THE **VOLUME **TOLERANCE **FLOOR, mm³ *** *** *** *** ***.
THE_VOLUME_TOL_MM3 = 0.10

#: *** AND **THE **RELATIVE **VOLUME **TOLERANCE** *** **-- **A **STEP **ROUND
#: *** **TRIP **DRIFTS **THE **VOLUME **BY **A **FEW **PARTS **IN **A
#: *** **MILLION** *** *** *** *** ***.
#: *** AND **IT **IS **BIGGER **THAN **THAT**, *** **FOR **A **PART **THAT
#: *** **TOUCHES **ANOTHER **PART **IS **CUT **BY **THE **BOOLEAN **IN **THE
#: *** **STEP**, *** **AND **ITS **VOLUME **MOVES **BY **A **TENTH **OF **A
#: *** **PERCENT** *** **-- **THE **arm_capture_sleeve **LOST **0.18 **mm³
#: *** **OF **17788**, *** **AND **THE **arm_register **LOST **0.95 **mm³ **OF
#: *** **8833** *** *** *** *** ***.
THE_VOLUME_REL_TOL = 2.0e-4

#: THE **CENTRE **TOLERANCE, mm *** **-- **AND **A **STEP **ROUND **TRIP
#: *** **MOVES **A **CENTRE **BY **A **FEW **HUNDREDTHS **OF **A **MILLIMETRE**
#: *** *** *** *** ***.
THE_CENTRE_TOL_MM = 0.05


def the_volume_tolerance(volume: float) -> float:
    """THE **TOLERANCE **FOR **ONE **VOLUME** *** *** *** *** ***."""
    return max(THE_VOLUME_TOL_MM3, abs(volume) * THE_VOLUME_REL_TOL)


def the_pairs(parts, step_solids) -> list:
    """THE **CANDIDATE **PAIRS**, *** **THE **CLOSEST **FIRST** *** *** *** *** ***.

    *** AND **THIS **IS **WHAT **THE **NEGATIVE **CONTROLS **USE**, *** **FOR **THEY
    *** **MUST **REMOVE **A **SOLID **THAT **THE **MATCHER **ACTUALLY **USED**
    *** **-- **AND **REMOVING **A **SOLID **THAT **MATCHED **NOTHING **CHANGES
    *** **NOTHING**, *** **AND **THEN **THE **CONTROL **CANNOT **FIRE** *** *** *** *** ***.
    """
    pairs = []
    for p_index, (name, sig) in enumerate(parts):
        tolerance = the_volume_tolerance(sig[0])
        for s_index, (_i, _solid, ssig) in enumerate(step_solids):
            if abs(sig[0] - ssig[0]) > tolerance:
                continue
            offset = max(abs(sig[i] - ssig[i]) for i in (1, 2, 3))
            if offset > THE_CENTRE_TOL_MM:
                continue
            pairs.append((offset, p_index, s_index))
    pairs.sort()
    return pairs


def the_matching(parts, step_solids) -> dict:
    """WHICH **OF **THE **GIVEN **PARTS **ARE **IN **THE **STEP** *** *** *** *** ***.

    *** AND **THE **MATCH **IS **BY **VOLUME **AND **CENTRE**, *** **AND **THE
    *** **CENTRE **IS **MATCHED **WITHIN **A **TOLERANCE**, *** **AND **THE
    *** **ASSIGNMENT **IS **GREEDY **AND **GLOBAL** *** **-- **SO **THE **CLOSEST
    *** **PAIR **IS **TAKEN **FIRST**, *** **AND **THEN **THE **NEXT** *** **AND
    *** **SO **A **PART **THAT **IS **CLOSER **TO **ANOTHER **STEP **SOLID **TAKES
    *** **IT**, *** **AND **THE **REST **ARE **LEFT **FOR **THE **OTHERS** *** *** *** *** ***.

    *** AND **A **PART **MAY **HAVE **SEVERAL **SOLIDS **WITH **THE **SAME
    *** **VOLUME **AND **THE **SAME **CENTRE **HEIGHT** *** **-- **FOUR
    *** **IDENTICAL **CELLS, *** **THREE **IDENTICAL **CONTROLLERS** *** **-- **AND
    *** **THE **CENTRE **CANNOT **TELL **THEM **APART**, *** **AND **SO **THE
    *** **MATCH **FALLS **BACK **TO **THE **VOLUME **ALONE** *** *** *** *** ***.

    *** AND **THE **VERDICT **IS **ABOUT **THE **PARTS**, *** **AND **SO **A
    *** **PART **IS **MISSING **ONLY **WHEN **NO **STEP **SOLID **OF **ITS
    *** **VOLUME **IS **LEFT **UNUSED** *** *** *** *** ***.
    """
    pairs = the_pairs(parts, step_solids)

    used_parts = set()
    used_solids = set()
    for _offset, p_index, s_index in pairs:
        if p_index in used_parts or s_index in used_solids:
            continue
        used_parts.add(p_index)
        used_solids.add(s_index)

    # *** AND **THE **SECOND **PASS **IS **BY **VOLUME **ALONE**, *** **FOR
    # *** **THE **PARTS **THE **CENTRE **COULD **NOT **TELL **APART** *** **-- **AND
    # *** **IT **IS **A **MULTISET **COMPARISON**, *** **SO **FOUR **CELLS
    # *** **NEED **FOUR **STEP **SOLIDS **OF **THE **SAME **VOLUME** *** *** *** *** ***.
    by_volume = {}
    for index, (_name, sig) in enumerate(parts):
        key = round(sig[0], 3)
        by_volume.setdefault(key, []).append(index)
    step_by_volume = {}
    for index, (_i, _solid, sig) in enumerate(step_solids):
        key = round(sig[0], 3)
        step_by_volume.setdefault(key, []).append(index)

    for key, p_indices in by_volume.items():
        free = [index for index in step_by_volume.get(key, [])
                if index not in used_solids]
        for p_index in p_indices:
            if p_index in used_parts:
                continue
            if free:
                used_parts.add(p_index)
                used_solids.add(free.pop(0))

    matched = set(parts[index][0] for index in used_parts)
    missing = [name for name, _sig in parts if name not in matched]
    return {
        "the_matched": sorted(matched),
        "the_missing": sorted(missing),
        "the_n_parts": len(parts),
        "the_n_matched": len(used_parts),
        "the_n_missing": len(missing),
        "the_n_step_solids": len(step_solids),
    }
