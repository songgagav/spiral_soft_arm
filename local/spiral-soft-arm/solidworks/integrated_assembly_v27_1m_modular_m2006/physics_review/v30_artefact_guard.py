"""THE **ARTEFACT **GUARD** *** **-- **SO **A **SUPERSEDED **CHECK
**CANNOT **ERASE **ITS **OWN **VOID **MARK** *** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** A **SUPERSEDED **ARTEFACT **IS **VOID, *** **NOT **DELETED** *** **-- **SEE
*** [[the-solver-the-artefacts-and-the-stamps]] *** **-- **AND **THE **VOID
*** **MARK **IS **THE **ONLY **RECORD **OF **WHICH **LAW **REPLACED **IT** *** *** *** *** ***.

*** AND **THE **VOID **MARK **IS **WRITTEN **BY **THE **TRACKER**, *** **NOT
*** **BY **THE **CHECK** *** **-- **SO **THE **CHECK **DOES **NOT **KNOW
*** **THAT **IT **HAS **BEEN **SUPERSEDED** *** **-- **AND **WHEN **IT **IS
*** **RE-RUN**, *** **IT **WRITES **ITS **ARTEFACT **FROM **SCRATCH** *** **AND
*** **THE **MARK **IS **GONE** *** *** *** *** ***.

*** AND **THAT **HAPPENED**: *** **SIX **VOIDED **CHECKS **WERE **RE-RUN
*** **DURING **THE **BATCH **MOVE **TO **THE **v30**, *** **AND **THEIR
*** **MARKS **WERE **ERASED** *** **-- **AND **THEN **THE **TRACKER **COULD
*** **NOT **TELL **THAT **THEY **WERE **SUPERSEDED** *** *** *** *** ***.

*** AND **THE **HARNESS's **OWN **WRITE **NOW **HAS **A **GUARD** *** **-- **BUT
*** **IT **ONLY **HELPS **THE **CHECKS **THAT **GO **THROUGH **THE
*** **HARNESS** *** **-- **AND **MANY **DO **NOT** *** *** *** *** ***.

THE **WHAT **THIS **DOES** *** *** *** *** ***.

*** IT **IS **A **SINGLE **FUNCTION**, *** **AND **IT **IS **PUT **AT **THE
*** **TOP **OF **EVERY **CHECK **THAT **WRITES **ITS **OWN **FILE** *** **-- **IT
*** **IS **THE **ONE **CALL **THAT **CANNOT **BE **FORGOTTEN**, *** **BECAUSE
*** **WITHOUT **IT **THE **CHECK **WRITES **A **FILE **WITHOUT **THE
*** **MARK** *** *** *** *** ***.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def the_guard(artefact_name: str) -> dict | None:
    """THE **VOIDED **ARTEFACT's **MARK**, *** **IF **THE **ARTEFACT **ON
    **DISK **IS **VOID** *** *** *** *** ***.

    *** AND **IT **RETURNS **THE **MARK **SO **THAT **THE **CALLER **CAN
    *** **PUT **IT **BACK** *** **-- **AND **IF **THE **ARTEFACT **IS **NOT
    *** **VOID**, *** **IT **RETURNS **None**, *** **AND **THE **CHECK
    *** **RUNS **AS **USUAL** *** *** *** *** ***.
    """
    path = HERE / artefact_name
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if isinstance(data, dict) and data.get("the_void"):
        return {
            "the_void": True,
            "the_void_reason": data.get("the_void_reason"),
            "the_void_by": data.get("the_void_by"),
        }
    return None


def the_keep_the_void(payload: dict, artefact_name: str) -> dict:
    """THE **PAYLOAD, *** **WITH **THE **VOID **MARK **PUT **BACK **IF **THE
    **ARTEFACT **ON **DISK **WAS **VOID** *** *** *** *** ***.

    *** AND **THE **MARK **IS **PUT **BACK **ON **THE **PAYLOAD **THE
    *** **CHECK **IS **ABOUT **TO **WRITE**, *** **SO **THE **ARTEFACT **ON
    *** **DISK **KEEPS **THE **MARK** *** **-- **AND **THE **CHECK **STILL
    *** **RUNS**, *** **SO **THE **NUMBERS **ARE **FRESH** *** **AND **THE
    *** **LAW **THAT **REPLACED **IT **IS **STILL **NAMED** *** *** *** *** ***.
    """
    mark = the_guard(artefact_name)
    if mark is None:
        return payload
    merged = dict(payload)
    merged.update(mark)
    return merged


def the_refuse_if_void(artefact_name: str) -> None:
    """THE **CHECK **THAT **REFUSES **TO **RUN **A **VOIDED **CHECK**
    *** *** *** *** ***.

    *** AND **THIS **IS **THE **STRICT **FORM**: *** **A **SUPERSEDED
    *** **CHECK **SHOULD **NOT **BE **RUN **AT **ALL**, *** **BECAUSE **ITS
    *** **LAW **IS **THE **ONE **THAT **WAS **REPLACED** *** **-- **AND **THE
    *** **REPLACEMENT **IS **THE **CHECK **THAT **MATTERS** *** *** *** *** ***.
    """
    mark = the_guard(artefact_name)
    if mark is None:
        return
    raise RuntimeError(
        "*** THIS CHECK IS VOID: %s *** "
        "it was superseded by %s, so it must not be run -- "
        "the replacement is the check that matters ***"
        % (mark.get("the_void_reason"), mark.get("the_void_by")))
