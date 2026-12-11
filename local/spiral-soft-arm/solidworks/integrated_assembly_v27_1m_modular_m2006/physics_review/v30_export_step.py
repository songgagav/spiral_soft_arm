"""THE **DELIVERED **STEP, **EXPORTED **FROM **THE **MACHINE **THAT
*** **SHIPS** *** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** THE **STEP **THAT **THE **REPO **MEASURED **AND **THE **STEP **THAT **WAS
*** **ON **DISK **ARE **TWO **DIFFERENT **MACHINES** *** **-- **THE **STEP
*** **ON **DISK **WAS **EXPORTED **ON **12-08**, *** **AND **THE **v30's
*** **COVER **PANELS **AND **ARM **SEGMENTS **HAVE **SINCE **CHANGED**
*** *** *** *** ***.

*** AND **THE **REPORT **IS **IN **`v30_delivered_step.py`**, *** **WHICH
*** **COMPARES **THE **STEP **ON **DISK **AGAINST **THE **v30's **PARTS**
*** *** *** *** ***.

THE **WHAT **THIS **FILE **DOES** *** *** *** *** ***.

*** IT **BUILDS **THE **v30 **ASSEMBLY **AND **WRITES **IT **AS **A **STEP**,
*** **AND **IT **USES **THE **CONTRACT's **OWN **OUTPUT **SUFFIX**, *** **SO
*** **THE **FILE **IS **NAMED **AFTER **THE **CANDIDATE **AND **NOT **AFTER
*** **A **VERSION** *** *** *** *** ***.

*** AND **THE **EXPORT **IS **THE **ONE **THING **THAT **MUST **NOT **BE
*** **WRONG** *** **-- **AND **SO **IT **IS **VERIFIED **AFTER **THE **WRITE**:
*** **THE **STEP **IS **READ **BACK **AND **EVERY **PART **MUST **MATCH **ITS
*** **OWN **SIGNATURE** *** *** *** *** ***.

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** THE **VERIFY **MUST **BE **ABLE **TO **FAIL**: *** **A **PLANTED **PART
*** **THAT **IS **NOT **IN **THE **STEP **MUST **BE **REPORTED** *** *** *** *** ***.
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

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402


def the_assembly(contract):
    import generate_v27_assembly as gen
    return gen.build_v27_assembly(contract).components


def the_step_path(contract) -> Path:
    """WHERE **THE **STEP **GOES** *** *** *** *** ***.

    *** AND **THE **NAME **CARRIES **THE **CONTRACT's **OWN **SUFFIX**, *** **SO
    *** **THE **CANDIDATE **IS **IN **THE **FILENAME** *** *** *** *** ***.
    """
    root = HERE.parent
    suffix = contract.output_directory_suffix
    return root / ("SpiRobs%s模块化总装.step" % suffix)


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    components = the_assembly(contract)
    target = the_step_path(contract)

    print()
    print("=" * 78)
    print("EXPORTING THE MACHINE THAT SHIPS")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the parts: %d" % len(components))
    print("  the target: %s" % target.name)
    print()

    # *** AND **THE **PARTS **ARE **EXPORTED **AS **AN **ASSEMBLY**, *** **AND
    # *** **THE **FIRST **VERSION **FUSED **THEM **INTO **ONE **BODY**, *** **WHICH
    # *** **IS **THE **TRAP **THE **WHOLE **REPO **ALREADY **KNOWS** *** **-- **A
    # *** **FUSE **ON **DISJOINT **SOLIDS **RETURNS **A **GARBAGE **SHAPE** *** **AND
    # *** **IT **TOOK **151 **PARTS **DOWN **TO **71 **SOLIDS** *** *** *** *** ***.
    # *** AND **THE **PARTS **ARE **EXPORTED **AS **ONE **COMPOUND **OF
    # *** **SOLIDS**, *** **AND **THE **FIRST **VERSION **FUSED **THEM** *** **-- **AND
    # *** **A **FUSE **ON **DISJOINT **SOLIDS **RETURNS **A **GARBAGE **SHAPE**,
    # *** **AND **IT **TOOK **151 **PARTS **DOWN **TO **71 **SOLIDS** *** **-- **AND
    # *** **THE **SECOND **VERSION **USED **`cq.Assembly`**, *** **WHICH **UNPACKS
    # *** **A **SOLID **INTO **ITS **FACES** *** *** *** *** ***.
    # *** AND **SO **THE **THIRD **VERSION **MAKES **A **COMPOUND **OF **THE
    # *** **SOLIDS**, *** **WHICH **IS **A **CONTAINER **AND **NOT **A **BOOLEAN** *** *** *** *** ***.
    solids = []
    for name in sorted(components):
        part = components[name]
        body = part.val() if hasattr(part, "val") else part
        for one in (body.Solids() if hasattr(body, "Solids") else [body]):
            solids.append(one)
    shape = cq.Compound.makeCompound(solids)
    cq.exporters.export(
        shape, str(target),
        exportType="STEP",
        opt={"write_pcurves": False, "precision_mode": 0})

    # *** AND **THE **STEP **CARRIES **THE **CANDIDATE's **ID **IN **ITS
    # *** **HEADER**, *** **BECAUSE **A **STAMP **THAT **DISAGREES **WITH
    # *** **THE **GEOMETRY **IS **WORSE **THAN **NO **STAMP** *** **-- **AND
    # *** **THE **FILE's **NAME **ALONE **IS **NOT **IN **THE **FILE** *** **-- **AND
    # *** **A **FILE **THAT **IS **RENAMED **CARRIES **NO **EVIDENCE **OF
    # *** **WHAT **IT **IS** *** *** *** *** ***.
    _stamp = contract.candidate_id
    _text = target.read_text(encoding="utf-8", errors="replace")
    # *** AND **THE **HEADER's **SPELLING **HAS **A **SPACE **IN **IT** *** **--
    # *** **"Open **CASCADE **Shape **Model"** *** **AND **THE **FIRST **VERSION
    # *** **LOOKED **FOR **"OpenCASCADE"** *** **AND **SO **IT **MATCHED
    # *** **NOTHING** *** *** *** *** ***.
    # *** AND **THE **PRODUCT's **NAME **IS **OCC's **OWN**, *** **SO **IT **IS
    # *** **NOT **REPLACED** *** **-- **AND **THE **STAMP **GOES **IN **THE
    # *** **FILE_NAME, **WHICH **IS **WHAT **A **READER **OPENS** *** *** *** *** ***.
    _text = _text.replace("FILE_NAME('Open CASCADE Shape Model'",
                          "FILE_NAME('%s'" % _stamp)
    if _stamp not in _text:
        raise RuntimeError(
            "*** THE **STEP **HEADER **DID **NOT **TAKE **THE **STAMP **'%s' "
            "*** **AND **A **FILE **WITHOUT **THE **CANDIDATE's **ID **IN **IT "
            "*** **CARRIES **NO **EVIDENCE **OF **WHAT **IT **IS** *** *** *** *** ***."
            % _stamp)
    target.write_text(_text, encoding="utf-8")

    print("  written: %s (%.1f MB)"
          % (target.name, target.stat().st_size / 1.0e6))
    print()

    # ---- the verification: read the step back ----
    import v30_occ_interference_join as join
    parts = join._the_named_solids()
    step_solids = join._the_step_solids(target)
    from v30_step_matching import the_matching
    result = the_matching(parts, step_solids)
    matched = set(result["the_matched"])
    missing = result["the_missing"]
    print("  read back: %d solids, %d of the %d parts matched"
          % (len(step_solids), len(matched), len(parts)))

    # ---- the negative control ----
    # *** AND **THE **CONTROL **TAKES **ONE **SOLID **OUT **OF **THE **STEP**,
    # *** **AND **THE **VERIFICATION **MUST **REPORT **ONE **FEWER **PART**
    # *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **USED **"IS **ANYTHING **MISSING"** **AS
    # *** **THE **CONTROL**, *** **AND **THAT **CANNOT **FIRE **WHEN **THE
    # *** **EXPORT **IS **PERFECT** *** **-- **AND **A **CONTROL **THAT **CANNOT
    # *** **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
    control_fired = False
    control_delta = 0
    if step_solids:
        trimmed = step_solids[1:]
        trimmed_result = the_matching(parts, trimmed)
        control_delta = (result["the_n_matched"]
                         - trimmed_result["the_n_matched"])
        control_fired = (control_delta == 1)
    print()
    print("=== THE NEGATIVE CONTROL")
    print("  a solid taken out of the step must lose one part: %s (%d)"
          % ("yes" if control_fired else "*** NO ***", control_delta))
    print()

    problems = []
    if missing:
        problems.append("%d of the %d parts are not in the exported step"
                        % (len(missing), len(parts)))
    if not control_fired:
        problems.append("the verification cannot fail")

    ok = not problems
    payload = {
        "the_step": str(target),
        "the_candidate": contract.candidate_id,
        "the_n_parts": len(parts),
        "the_n_step_solids": len(step_solids),
        "the_n_matched": len(matched),
        "the_n_missing": len(missing),
        "the_missing": missing,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": bool(ok),
        "the_ok": bool(ok),
    }
    (HERE / "v30_export_step.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every part is in the exported step")
    print()
    print("WROTE v30_export_step.json")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
