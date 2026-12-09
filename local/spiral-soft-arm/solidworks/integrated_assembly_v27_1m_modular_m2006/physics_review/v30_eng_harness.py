"""THE **ENGINEERING **CHECK **HARNESS** *** *** *** *** ***.

THE **PROBLEM **THIS **SOLVES**: *** **THE **REPO's **ARTEFACTS **PRINT **THEIR
**VERDICT **AND **THEN **FORGET **IT**, *** **SO **THERE **IS **NOTHING **ON
**DISK **TO **RE-CHECK** *** **-- **AND **A **VERDICT **THAT **CANNOT **BE
**RE-CHECKED **IS **NOT **A **VERDICT** *** *** *** *** ***.

THE **RULE**: *** **EVERY **CHECK **WRITES **ITS **CONCLUSION **INTO **ITS
**JSON**, *** **UNDER **`the_control_ok`**, *** **AND **THE **HARNESS **READS
**IT **FROM **THERE** *** *** *** *** ***.

AND **THE **RULE **ABOUT **THE **RULES**: *** **A **CHECK **MUST **MEASURE
**AGAINST **THE **LAW **IT **VERIFIES**, *** **AND **A **NEGATIVE **CONTROL
**MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def the_write(name: str, payload: dict) -> Path:
    """THE **ARTEFACT, *** **WRITTEN **WITH **ITS **CONTROL** *** *** *** *** ***."""
    target = HERE / name
    target.write_text(json.dumps(payload, indent=1, ensure_ascii=False,
                                 default=float), encoding="utf-8")
    return target


def the_read(name: str) -> dict:
    """THE **ARTEFACT's **CONTROL**, *** **AND **A **HARD **FAILURE **IF **IT
    **HAS **NOT **PASSED** *** *** *** *** ***."""
    path = HERE / name
    if not path.exists():
        raise RuntimeError("the artefact %s does not exist, so it cannot be "
                           "used" % name)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("the_control_ok"):
        raise RuntimeError("the artefact %s did not pass its own control, so "
                           "its numbers cannot be used" % name)
    return data


# --------------------------------------------------------------------------
# the laws, in one place, so that a check cannot quietly invent its own
# --------------------------------------------------------------------------
#: seawater, g/cm3
RHO_SEA_G_PER_CM3 = 1.025
#: TPU 95A, g/mm3
TPU_95A_G_PER_MM3 = 1.20e-3
#: TPU 85A, g/mm3
TPU_85A_G_PER_MM3 = 1.20e-3
#: 316L stainless, g/cm3
RHO_316L_G_PER_CM3 = 7.850
#: gravity, m/s2
G_M_PER_S2 = 9.80665
#: the M3 nylon lock nut's proof load, N -- the weakest fastener in the joint
M3_NUT_PROOF_N = 480.0
#: the M5 socket screw's proof load, N
M5_SCREW_PROOF_N = 4900.0
#: the M5 socket screw's tensile stress area, mm2
M5_STRESS_AREA_MM2 = 14.2
#: 8.8 steel's proof stress, MPa
PROOF_8_8_MPA = 640.0
#: the M3508's stall torque at the output, Nm -- the project's own figure
M3508_STALL_NM = 4.9
#: the M2006's stall torque at the output, Nm
M2006_STALL_NM = 2.9
#: the drum's effective radius, m -- the project's own
DRUM_EFFECTIVE_RADIUS_M = 0.01025


def the_require(condition: bool, what: str) -> None:
    """THE **CHECK **THAT **MUST **HOLD**, *** **AND **IT **RAISES **RATHER
    **THAN **RETURNING **A **NUMBER** *** *** *** *** ***."""
    if not condition:
        raise AssertionError(what)


def the_report(name: str, lines: list, ok: bool, payload: dict) -> Path:
    """THE **REPORT **AND **THE **ARTEFACT**, *** **AND **THE **ARTEFACT **GOES
    **OUT **WITH **ITS **VERDICT** *** *** *** *** ***."""
    payload = dict(payload)
    payload["the_control_ok"] = bool(ok)
    target = the_write(name, payload)
    print("\n".join(lines))
    print("")
    print("WROTE %s  (the_control_ok = %s)" % (target.name, ok))
    return target
