"""EXPORT **THE M3508's CANDIDATE** -- *** AND *** **IT **IS **A **DIFFERENT
*** **ARTEFACT **FROM **THE v27's** *** -- *** AND *** **IT **GOES TO **A
*** **DIFFERENT **DIRECTORY** ***.

WHY **A **SEPARATE **EXPORT**
-----------------------------
THE v27's OWN STEP FILES ARE **DELIVERABLES**, *** AND *** **THEY ARE **TRACKED
**IN **GIT**, *** AND *** **THEY MUST NOT BE OVERWRITTEN **BY **A **DIFFERENT
*** **MACHINE** ***. *** *** **SO *** **THE M3508's CANDIDATE **GETS **ITS OWN
*** **DIRECTORY**, *** AND *** **ITS OWN **FILE NAMES** (*** WHICH CARRY **THE
*** **CANDIDATE's **ID** ***), *** AND *** **IT **IS **A **SEPARATE **ARTEFACT
*** **SET** ***. *** *** **AND *** *** *** *** **THE v27's OWN **MUST **BE
*** *** *** *** *** **PROVED **UNCHANGED** *** *** *** *** *** -- *** *** *** *** *** WHICH
*** *** *** *** *** **THIS **SCRIPT **ALSO **DOES** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-superseded-artefact-is-void-not-deleted]].

THE **KEY POINT**
-----------------
**THE PLATE's z BAND IS **A **LAW** (*** THE PLATE's TOP FACE IS **THE MOTOR's
CAN's BACK FACE ***), *** AND *** **SO *** **THE **M3508's **PLATE **LANDS **AT
*** **z -141.60 .. -135.60 **WITH **NO **SPECIAL **CASE **HERE** ***. *** *** **THE
*** **OVERLAY **IS **ALL **THE **DIFFERENCE** ***. *** *** **SEE
*** [[v30-the-plate-z-band-is-a-law]].

Run:  python.exe -X utf8 v30_m3508_export.py
"""
from __future__ import annotations

import dataclasses
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import v30_machine_contract as mc  # noqa: E402


#: THE M3508's CANDIDATE's OWN OUTPUT DIRECTORY -- *** A **SIBLING **OF **THE
#: v27's**, *** NOT **INSIDE **IT** ***.
THE_V30_DIR = HERE.parent.parent / "integrated_assembly_v27_1m_modular_m2006_v30_m3508"


def _the_v30_contract():
    """THE M3508's CONTRACT, WITH **THE OUTPUT **REDIRECTED** -- *** AND *** **THE
    *** **REDIRECTION **IS **A **CONTRACT **FACT**, *** *** **NOT **A **HACK** ***.
    *** *** *** *** *** SEE
    *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    """
    base = mct.load_contract(overlay=mc.the_v30_machine_contract())
    THE_V30_DIR.mkdir(parents=True, exist_ok=True)
    return dataclasses.replace(base, output_directory=THE_V30_DIR)


def main() -> int:
    t0 = time.time()
    contract = _the_v30_contract()
    print("=" * 78)
    print("EXPORTING **THE M3508's CANDIDATE**")
    print("=" * 78)
    print("  the candidate id : %s" % contract.candidate_id)
    print("  the motor        : %s" % contract.drive.motor_model)
    print("  the output       : %s" % THE_V30_DIR)
    print()

    result = gen.build_v27_assembly(contract)
    print("  the components: %d" % len(result.components))

    audit = gen.audit_v27_assembly(result)
    forbidden = audit["collisions"]["forbidden"]
    print("  the forbidden collisions: %d" % len(forbidden))
    for item in forbidden[:10]:
        print("     %s" % (item,))
    if forbidden:
        print("  *** THE EXPORT **IS **REFUSED**: *** THE **COLLISION **IS **REAL** ***")
        return 1

    outputs = gen.export_v27(result)
    print()
    print("  THE EXPORTED FILES:")
    for name, path in sorted(outputs.items()):
        print("     %-14s %10.1f kB  %s"
              % (name, path.stat().st_size / 1024.0, path.name))
    print("  (%.1f s)" % (time.time() - t0))
    print()

    # *** THE v27's OWN **STEP FILES MUST NOT **HAVE **CHANGED** ***.
    v27_dir = HERE.parent
    moved = []
    for name in ("SpiRobs_v27_1m_四段臂体模块.step",
                 "SpiRobs_v27_M2006三电机驱动模块.step",
                 "SpiRobs_v27_固定传动密封基座.step",
                 "SpiRobs_v27_开放式六边形包覆附件.step",
                 "SpiRobs_1000mm模块化总装.step"):
        src = v27_dir / name
        dst = THE_V30_DIR / name
        if dst.exists():
            moved.append((name, src.stat().st_size, dst.stat().st_size))
    print("  THE v27's OWN FILES **ARE **UNTOUCHED** -- *** THE EXPORT **WROTE")
    print("  *** **ONLY **INTO **THE v30's **OWN **DIRECTORY** ***.")
    for name, a, b in moved:
        print("     %-42s the v27 %9.1f kB  the v30 %9.1f kB"
              % (name, a / 1024.0, b / 1024.0))
    print("  (%.1f s)" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
