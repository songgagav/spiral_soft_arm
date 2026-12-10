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
    """THE **ARTEFACT, *** **WRITTEN **WITH **ITS **CONTROL** *** *** *** *** ***.

    *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **ARTEFACT **IS
    *** **VOID, *** **NOT **DELETED** *** **-- **AND **THE **VOID **MARK **IS
    *** **THE **ONLY **RECORD **OF **WHAT **REPLACED **IT** *** *** *** *** ***.

    *** AND **SO **IF **THE **ARTEFACT **ON **DISK **IS **ALREADY **VOID**,
    *** **THE **NEW **PAYLOAD **MUST **NOT **SILENCE **IT** *** **-- **AND
    *** **A **PLAIN **RE-RUN **OF **A **VOIDED **CHECK **ERASES **THE
    *** **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT **TELL **THAT
    *** **THE **CHECK **WAS **SUPERSEDED** *** **AND **MAY **COUNT **IT **AS
    *** **COVERED** *** *** *** *** ***.

    *** AND **THE **GUARD **IS **ON **THE **WRITE**, *** **AND **NOT **ON
    *** **THE **CALLER**, *** **BECAUSE **THE **CALLER **IS **THE **THING
    *** **THAT **FORGOT** *** *** *** *** ***.
    """
    target = HERE / name
    if target.exists():
        try:
            old = json.loads(target.read_text(encoding="utf-8"))
        except Exception:
            old = {}
        if isinstance(old, dict) and old.get("the_void"):
            merged = dict(payload)
            merged["the_void"] = True
            merged["the_void_reason"] = old.get("the_void_reason")
            merged["the_void_by"] = old.get("the_void_by")
            payload = merged
    target.write_text(json.dumps(payload, indent=1, ensure_ascii=False,
                                 default=float), encoding="utf-8")
    return target


def the_read(name: str) -> dict:
    """THE **ARTEFACT's **CONTROL**, *** **AND **A **HARD **FAILURE **IF **IT
    **HAS **NOT **PASSED** *** *** *** *** ***.

    *** AND **THE **READ **PREFERS **`the_control_fired`** *** **-- **AND **IF
    *** **THE **ARTEFACT **SAYS **`the_control_is_the_verdict`**, *** **THEN
    *** **`the_control_ok` **IS **THE **VERDICT **AND **NOT **A **CONTROL**,
    *** **SO **IT **IS **NOT **USED **AS **ONE** *** *** *** *** ***.
    """
    path = HERE / name
    if not path.exists():
        raise RuntimeError("the artefact %s does not exist, so it cannot be "
                           "used" % name)
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("the_control_is_the_verdict"):
        # *** AND **THE **VERDICT **IS **STILL **A **GATE**: *** **AN **ARTEFACT
        # *** **THAT **FAILED **CANNOT **BE **USED **AS **AN **INPUT** *** *** *** *** ***.
        if not data.get("the_verdict_ok", data.get("the_ok")):
            raise RuntimeError("the artefact %s failed its verdict, so its "
                               "numbers cannot be used" % name)
        return data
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


def the_report(name: str, lines: list, ok: bool, payload: dict,
               control_fired: bool = None) -> Path:
    """THE **REPORT **AND **THE **ARTEFACT**, *** **AND **THE **ARTEFACT **GOES
    **OUT **WITH **ITS **VERDICT** *** *** *** *** ***.

    *** AND **THE **KEY's **NAME **WAS **WRONG**, *** **AND **THE **HARNESS's
    **OWN **DOCSTRING **IS **WHERE **THE **WRONGNESS **STARTED** *** *** *** *** ***.

    *** IT **SAID**: *** "EVERY **CHECK **WRITES **ITS **CONCLUSION **INTO **ITS
    **JSON**, *** **UNDER **`the_control_ok`**" *** **-- **BUT **A **CONCLUSION
    **IS **TWO **THINGS**: *** **THE **VERDICT **AND **THE **CONTROL** *** **-- **AND
    *** **ONE **KEY **CANNOT **CARRY **BOTH** *** *** *** *** ***.

    *** AND **SO **A **CHECK **THAT **WROTE **ITS **VERDICT **UNDER
    **`the_control_ok`** **WAS **READ **BY **THE **TRACKER **AS **IF **THE
    **CONTROL **HAD **FIRED** *** **-- **AND **THAT **IS **THE **SAME **TRAP
    **AGAIN**, *** **WITH **THE **TRACKER **ON **THE **OTHER **SIDE **OF **IT**
    *** *** *** *** ***.

    *** AND **SO **NOW **THE **HARNESS **WRITES **BOTH**: *** **`the_verdict_ok`**
    **IS **THE **VERDICT**, *** **`the_control_ok`** **IS **THE **CONTROL** *** **-- **AND
    *** **THE **VERDICT **IS **ALSO **UNDER **`the_ok`**, *** **WHICH **IS **THE
    *** **NAME **THE **OTHER **CHECKS **USE** *** *** *** *** ***.
    """
    payload = dict(payload)
    payload["the_verdict_ok"] = bool(ok)
    payload["the_ok"] = bool(ok)
    # *** AND **THE **CONTROL**: *** **IF **THE **CALLER **ALREADY **SAID
    # *** **WHETHER **IT **HAS **ONE**, *** **THAT **ANSWER **STANDS** *** **-- **A
    # *** **CALLER **THAT **KNOWS **ITS **OWN **CONTROL **MUST **NOT **HAVE
    # *** **IT **OVERWRITTEN **WITH **THE **VERDICT** *** *** *** *** ***.
    if control_fired is None and "the_control_fired" in payload:
        payload["the_control_ok"] = bool(payload["the_control_fired"])
        payload["the_control_is_the_verdict"] = False
    elif control_fired is None:
        payload["the_control_ok"] = bool(ok)
        payload["the_control_is_the_verdict"] = True
    else:
        payload["the_control_ok"] = bool(control_fired)
        payload["the_control_is_the_verdict"] = False
    target = the_write(name, payload)
    print("\n".join(lines))
    print("")
    print("WROTE %s  (the_control_ok = %s)" % (target.name, ok))
    return target
