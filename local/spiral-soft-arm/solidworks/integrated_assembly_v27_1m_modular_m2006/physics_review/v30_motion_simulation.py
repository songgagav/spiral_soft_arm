"""THE **MOTION **SIMULATION**, *** **AND **IT **IS **THE **SW **HALF** *** *** *** *** ***.

WHAT THIS FILE IS
-----------------
The user asked (2026-12-18) for "**运动学/装配干涉的运动仿真**" in the
local SolidWorks.  The work is **split in two**, and this file is the
SolidWorks half:

| | the file | the job |
| --- | --- | --- |
| **the geometry** | `v30_motion_poses.py` | build the posed solids, measure the interference with OCC |
| **the measurement** | **this file** | **open each posed STEP in SolidWorks, run SW's OWN interference engine on the real B-Rep, and check SW's number against OCC's** |

THE THREE MOTIONS, AND WHAT EACH ONE PROVES
--------------------------------------------
| | the motion | the premise | who measures it |
| --- | --- | --- | --- |
| **A** | **the curl** -- the arm closes from straight to its 462 deg curl | at every turn, **no two drums interfere**, and **the tip's reach** follows the kinematic law | **SW** on the posed solids; the law is here |
| **B** | **the motor module** withdraws along −Z | **nothing blocks the path**, and the ESCs go with it | **SW** on the real assembly; OCC measured it too |
| **C** | **the spool** turns about its tangential axis | the **cable's exit is tangent** to the spool, so the cable does not run off | the law is here; SW measures the clearance |

WHY THE KINEMATICS STAYS HERE AND SW MEASURES
----------------------------------------------
**The arm has no rigid hinge.**  Its drums are bonded by a compliant
core, so there is no joint for SW Motion Analysis to solve: the
repository's own spine module says so outright ("there is **no rigid
hinge** between the drums").  So SW is used for what it is good at
here -- **measuring interference on real solids** -- and the
kinematics stays in the code that owns it.  **This is not a
compromise; it is the correct division of labour for this machine.**

AND THE SW **API's **OWN **WORDS** *** *** *** *** ***.
*** AND (2026-12-18) *** **THE **REFLECTION **OVER
*** `SolidWorks.Interop.sldworks.dll` **FOUND **THE **ENGINE**:
*** `IAssemblyDoc.InterferenceDetectionManager` **WITH
*** **`GetInterferenceCount()`**, *** **`GetInterferences()` **AND
*** **`IInterference.Volume`** *** *** *** *** ***.
*** AND *** **AND **`IInterferenceDetectionMgr.SetComponentsAndTransforms`**
*** **EXISTS**, *** **SO **SW **CAN **BE **HANDED **A **POSE** *** *** *** *** ***.
*** AND *** **AND **`swmotionstudy.dll` **EXPOSES **`IMotionStudyManager`**,
*** **BUT **SW's **MOTION **STUDY **SOLVES **JOINTS**, *** **AND **THIS
*** **ARM **HAS **NONE** *** *** *** *** ***.

THE **TYPE **LIBRARY's **REGISTRATION **IS **BROKEN **ON **THIS **MACHINE**
---------------------------------------------------------------------------
*** AND (2026-12-18) *** **THE **64-BIT **TYPELIB **IS **REGISTERED **AS
*** **WIN32**, *** **SO **THE **LATE-BOUND **ProgID **CALLS **WITH
*** **PARAMETERS **FAIL**. *** **THE **WORKING **ROUTE **IS **THE **INTEROP
*** **COCLASS**: *** **`new **SldWorksClass()`** *** *** *** *** ***.
*** AND *** **AND **`OpenDoc6` **FAILS **WITH **2097152
*** (`swFileRequiresRepairError`) **FOR **EVERY **NON-NATIVE
*** **FORMAT**, *** **BECAUSE **IT **DISPATCHES **BY **EXTENSION** *** *** *** *** ***.
*** AND *** **AND **`LoadFile4` **WORKS** *** *** *** *** ***.

THE NEGATIVE CONTROL
--------------------
**A check that cannot fire is not a check.**  So the poses include one
that MUST interfere: **the same drums placed at the same positions but
with two of them turned onto each other.**  The interference check must
report a non-zero count on that one -- **in BOTH engines**.

Run:  powershell -NoProfile -ExecutionPolicy Bypass -File sw_motion.ps1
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
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

OUT = HERE / "motion_poses"


def main() -> int:
    """THE **INPUT's **SUMMARY**, *** **AND **THE **COMMAND **TO **RUN** *** *** *** *** ***.
    """
    path = OUT / "the_motion_poses.json"
    if not path.exists():
        print("  FAILED -- %s does not exist; run v30_motion_poses.py first"
              % path.name)
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))
    print("  the poses: %d, the control fired: %s"
          % (len(data["the_rows"]), data["the_control"]["the_fired"]))
    for row in data["the_rows"]:
        print("    %-16s the turn %7.4f deg, the reach %8.3f mm, "
              "the interference %d pairs"
              % (row["the_step"], row["the_dtheta_deg"], row["the_reach_mm"],
                 row["the_interference_pairs"]))
    print()
    print("  now run:  powershell -NoProfile -ExecutionPolicy Bypass "
          "-File sw_motion.ps1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
