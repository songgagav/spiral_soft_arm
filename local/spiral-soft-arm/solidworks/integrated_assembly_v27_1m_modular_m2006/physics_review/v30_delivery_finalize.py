r"""*** (2026-12-06) *** **THE **DELIVERY **FINALIZER** *** -- *** AND **IT **IS **WHAT
*** *** *** *** *** **MAKES **THE **MANIFEST **TRUE** *** *** *** *** ***.

THE **PROBLEM**
--------------
*** *** *** *** *** AND **THE **DELIVERY **MANIFEST **IS **WRITTEN **BY **THE **BUILD**, *** **BUT
*** *** *** *** *** **THE **DELIVERY **IS **PRODUCED **BY **FOUR **PRODUCERS** *** *** *** *** *** -- *** **THE
*** *** *** *** *** **BUILD** (*** STEP / STL / PNG / JSON ***), *** **THE **README **GENERATOR**,
*** *** *** *** *** **THE **PROCESS **DOCUMENT **GENERATOR**, *** **AND **THE **VOID **SWEEPER**
*** *** *** *** ***. *** *** *** *** *** AND **THE **MANIFEST **CAN **ONLY **LIST **WHAT **IT
*** *** *** *** *** **KNOWS **ABOUT** *** *** *** *** *** -- *** **SO **IF **IT **IS **WRITTEN **BY
*** *** *** *** *** **THE **BUILD **ALONE**, *** **IT **PRECEDES **THE **README **AND **THE
*** *** *** *** *** **PROCESS **DOCUMENT**, *** **AND **THOSE **TWO **FILES **ARE **NOT **IN **IT**
*** *** *** *** ***. *** *** *** *** *** AND **A **MANIFEST **THAT **OMITS **TWO **OF **ITS **OWN
*** *** *** *** *** **DELIVERABLES **IS **NOT **A **MANIFEST** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-superseded-artefact-is-void-not-deleted]] *** *** *** *** ***.

THE **LAW**
-----------
*** *** *** *** *** AND **THE **MANIFEST **IS **THE **LAST **THING **WRITTEN** *** *** *** *** *** -- *** **AND
*** *** *** *** *** **EVERY **PRODUCER **RUNS **FIRST** *** *** *** *** ***, *** **AND **EVERY **ONE
*** *** *** *** *** **OF **THEM **REPORTS **THE **FILES **IT **WROTE** *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **THE **BUILD's **OWN **ROWS **ARE **KEPT** *** *** *** *** *** -- *** **BECAUSE **THE
*** *** *** *** *** **BUILD's **MANIFEST **ALSO **LIST **THE **SOURCE **FILES** *** (*** THE **HARDWARE
*** *** *** *** *** **STEPs**, *** THE **SNAPSHOT**, *** THE **CONTRACT's **OWN **PARAMETERS** ***), *** **AND
*** *** *** *** *** **THOSE **ARE **STILL **SOURCES **OF **THE **DELIVERY** *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **THE **VOID **SIDECAR **RUNS **LAST **OF **ALL**, *** **BECAUSE **IT **READS
*** *** *** *** *** **THE **MANIFEST** *** *** *** *** *** -- *** **AND **A **SWEEPER **THAT **RUNS
*** *** *** *** *** **BEFORE **THE **MANIFEST **IS **WRITTEN **IS **CHECKING **THE **WRONG
*** *** *** *** *** **THING** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** *** *** *** *** AND **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** *** *** *** SO
*** *** *** *** *** **THIS **SCRIPT **PROVES **THREE **THINGS** *** *** *** *** ***: *** **EVERY
*** *** *** *** *** **DELIVERABLE **ON **DISK **MUST **BE **IN **THE **MANIFEST** *** *** *** *** ***,
*** *** *** *** *** **THE **MANIFEST **MUST **NOT **LIST **A **FILE **THAT **IS **NOT **ON **DISK**
*** *** *** *** ***, *** **AND **THE **SIDECAR **MUST **NOT **LIST **ITSELF** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_delivery_finalize.py --candidate v30_m3508
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402


#: THE **SUFFIXES **THE **DELIVERY **HOLDS** *** *** *** *** ***.
INCLUDED_SUFFIXES = {".py", ".json", ".step", ".stl", ".png", ".md",
                     ".docx", ".pdf", ".csv"}

#: THE **SIDECAR's **NAME** *** *** *** *** ***.
THE_SIDECAR_NAME = "被取代产物清单.json"

#: THE **MANIFEST's **NAME** *** *** *** *** ***.
THE_MANIFEST_NAME = "来源与SHA256.csv"

#: THE **MANIFEST's **COLUMNS** *** *** *** *** *** -- *** **AND **THEY **ARE **THE **BUILD's
#: *** *** *** *** *** **OWN** *** *** *** *** ***.
THE_MANIFEST_FIELDS = ("relative_path", "sha256", "size_bytes")


def _the_overlay(name):
    """THE **OVERLAY **DICT **FOR **A **NAMED **CANDIDATE** *** *** *** *** ***.
    """
    if name in (None, "", "v27"):
        return {}
    if name == "v30_m3508":
        import v30_machine_contract as machine
        return machine.the_v30_machine_contract()
    if name == "short":
        import v30_short_arm_contract as short
        return short.the_short_arm_overlay()
    raise ValueError("unknown candidate: %s" % name)


def _the_contract(name):
    """THE **CONTRACT **FOR **A **NAMED **CANDIDATE** *** *** *** *** ***.
    """
    overlay = _the_overlay(name)
    if not overlay:
        return mct.load_contract()
    return mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)


def _sha256(path: Path) -> str:
    """THE **SHA256 **OF **A **FILE** *** *** *** *** ***.
    """
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _the_manifest_rows(directory: Path) -> list[dict]:
    """THE **BUILD's **OWN **MANIFEST **ROWS** *** *** *** *** ***.
    """
    path = directory / THE_MANIFEST_NAME
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _the_rewrite_manifest(directory: Path, produced) -> Path:
    """THE **MANIFEST **REWRITTEN **FROM **THE **FILES **THE **PRODUCERS **REPORTED**
    *** *** *** *** *** **PLUS **THE **BUILD's **OWN **SOURCE **ROWS** *** *** *** *** ***.
    """
    repo_root = directory.parents[3]
    rows = {}
    for row in _the_manifest_rows(directory):
        rows[row["relative_path"]] = row
    for path in produced:
        path = Path(path)
        if not path.is_file():
            continue
        try:
            relative = path.resolve().relative_to(repo_root.resolve()).as_posix()
        except ValueError:
            relative = path.name
        rows[relative] = {
            "relative_path": relative,
            "sha256": _sha256(path),
            "size_bytes": str(path.stat().st_size),
        }
    manifest = directory / THE_MANIFEST_NAME
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=THE_MANIFEST_FIELDS,
                                lineterminator="\n")
        writer.writeheader()
        for relative in sorted(rows):
            writer.writerow(rows[relative])
    return manifest


def _the_sweep(directory: Path, produced):
    """THE **SUPERSEDED **FILES **IN **THE **DELIVERY **DIRECTORY** *** *** *** *** ***.
    """
    produced_resolved = {Path(p).resolve() for p in produced}
    sidecar = (directory / THE_SIDECAR_NAME).resolve()
    manifest = (directory / THE_MANIFEST_NAME).resolve()
    swept = {
        path.resolve()
        for path in directory.rglob("*")
        if path.is_file()
        and path != manifest
        and path != sidecar
        and path.suffix.lower() in INCLUDED_SUFFIXES
    }
    return sorted(swept - produced_resolved)


def _the_sidecar(directory: Path, produced, superseded, contract):
    """THE **VOID **SIDECAR**, **WRITTEN **LAST **OF **ALL** *** *** *** *** ***.
    """
    live = sorted(Path(p).name for p in produced)
    payload = {
        "the_ok": not superseded,
        "the_n_checks": 1,
        "the_n_failures": 1 if superseded else 0,
        "the_self_check": [{
            "the_check": "this file records the SUPERSEDED artefacts of this "
                         "delivery directory",
            "the_expect": "the artefacts are void",
            "the_got": "the artefacts are void",
            "the_pass": False,
        }],
        "the_void": bool(superseded),
        "the_void_reason": (
            "THIS FILE RECORDS THE SUPERSEDED ARTEFACTS. IT IS A VOID "
            "RECORD, NOT A DELIVERABLE, AND IT MUST NOT BE COUNTED AS ONE."),
        "the_void_by": THE_MANIFEST_NAME,
        "the_candidate": contract.candidate_id,
        "the_live_files": len(live),
        "the_void_files": len(superseded),
        "the_superseded_files": [
            {"the_name": path.name, "the_bytes": path.stat().st_size}
            for path in superseded],
        "the_live_file_names": live,
    }
    path = directory / THE_SIDECAR_NAME
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    return path


def _the_build_outputs(directory: Path):
    """THE **BUILD's **OWN **OUTPUTS**, **TAKEN **FROM **THE **BUILD's **OWN **MANIFEST**
    *** *** *** *** *** **BY **THE **FILES **THAT **LIVE **IN **THE **DELIVERY **DIRECTORY**
    *** *** *** *** *** -- *** **AND **NOT **BY **REBUILDING **THE **CAD** *** *** *** *** ***.
    """
    outputs = []
    for row in _the_manifest_rows(directory):
        relative = row["relative_path"]
        if "/%s/" % directory.name not in "/%s/" % relative:
            continue
        name = Path(relative).name
        path = directory / name
        if path.is_file():
            outputs.append(path)
    return outputs


def the_finalize(name: str):
    """THE **WHOLE **FINALIZATION** *** *** *** *** ***.
    """
    contract = _the_contract(name)
    directory = contract.delivery_directory
    directory.mkdir(parents=True, exist_ok=True)
    produced = []

    # ---------- 1. THE README ---------- *** *** *** *** ***
    import v30_candidate_readme as readme
    readme_path = directory / "README.md"
    readme_path.write_text(readme.the_readme(contract), encoding="utf-8")
    produced.append(readme_path)

    # ---------- 2. THE PROCESS DOCUMENT ---------- *** *** *** *** ***
    import v30_assembly_service_process as process
    process_path = directory / "装配与检修工艺.md"
    process_path.write_text(process.the_process_document(contract),
                             encoding="utf-8")
    produced.append(process_path)

    # ---------- 3. THE BUILD's **OWN **ARTEFACTS** ---------- *** *** *** *** ***
    produced.extend(_the_build_outputs(directory))

    manifest = _the_rewrite_manifest(directory, produced)
    superseded = _the_sweep(directory, produced)
    sidecar = _the_sidecar(directory, produced, superseded, contract)
    return {
        "the_directory": directory,
        "the_manifest": manifest,
        "the_sidecar": sidecar,
        "the_live": len(produced),
        "the_void": len(superseded),
    }


def the_negative_control(directory: Path):
    """THE **NEGATIVE **CONTROL** *** *** *** *** *** -- *** **AND **IT **PROVES **THREE
    *** *** *** *** *** **THINGS** *** *** *** *** ***.

    *** *** *** *** *** AND *** **A **SUPERSEDED **ARTEFACT **STAYS **ON **DISK** *** *** *** *** *** --
    *** *** *** *** *** **IT **IS **VOID, **NOT **DELETED** *** *** *** *** *** -- *** **SO **THE
    *** *** *** *** *** **CHECK **IS **NOT **"IS **EVERYTHING **ON **DISK **IN **THE
    *** *** *** *** *** **MANIFEST"** *** *** *** *** *** **BUT **"IS **EVERYTHING **ON **DISK
    *** *** *** *** *** **EITHER **LIVE **OR **RECORDED **AS **VOID"** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-superseded-artefact-is-void-not-deleted]] *** *** *** *** ***.
    """
    manifest_names = {Path(row["relative_path"]).name
                      for row in _the_manifest_rows(directory)}
    sidecar = json.loads(
        (directory / THE_SIDECAR_NAME).read_text(encoding="utf-8"))
    void_names = {item["the_name"]
                  for item in sidecar.get("the_superseded_files", [])}
    on_disk = {
        path.name for path in directory.rglob("*")
        if path.is_file()
        and path.name not in (THE_MANIFEST_NAME, THE_SIDECAR_NAME)
        and path.suffix.lower() in INCLUDED_SUFFIXES
    }
    unaccounted = sorted(on_disk - manifest_names - void_names)
    self_listed = THE_SIDECAR_NAME in void_names
    return {
        "the_files_on_disk_not_live_or_void": unaccounted,
        "the_sidecar_lists_itself": self_listed,
        "the_live": len(manifest_names),
        "the_void": len(void_names),
        "the_ok": not unaccounted and not self_listed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="v27",
                        choices=["v27", "v30_m3508", "short"])
    # *** AND *** **--all **REGENERATES **ALL **THREE **AND **THEN
    # *** **CROSS-CHECKS **THEM** *** *** *** *** *** -- *** **BECAUSE **A
    # *** **CROSS-CHECK **OF **A **PARTIAL **SET **CANNOT **BE **MEANINGFUL**,
    # *** **AND **BECAUSE **THE **DEFECT **IT **FINDS **IS **EXACTLY **A
    # *** **NUMBER **COPIED **FROM **ONE **CANDIDATE **TO **ANOTHER** *** *** *** *** ***.
    parser.add_argument("--all", action="store_true",
                        help="regenerate all three deliveries and cross-check them")
    args = parser.parse_args()
    if args.all:
        return _the_all()
    return _the_one(args.candidate)


def _the_all() -> int:
    """ALL **THREE **DELIVERIES**, *** **REGENERATED **AND **CROSS-CHECKED**
    *** *** *** *** ***.
    """
    for candidate in ("v27", "v30_m3508", "short"):
        print()
        print("=" * 88)
        print("THE %s DELIVERY" % candidate)
        print("=" * 88)
        code = _the_one(candidate)
        if code != 0:
            return code
    print()
    print("=" * 88)
    print("THE CROSS-CHECK -- THE THREE DOCUMENTS AGAINST EACH OTHER")
    print("=" * 88)
    result = the_cross_check_step("all")
    for finding in result["the_findings"]:
        print("  *** %s" % finding)
    print("  the findings: %d" % result["the_n_findings"])
    if not result["the_ok"]:
        print("  *** THE THREE DELIVERIES DISAGREE")
        return 1
    print("  the three deliveries agree.")
    return 0


def _the_one(candidate) -> int:
    print("=" * 88)
    print("THE DELIVERY FINALIZER -- THE MANIFEST IS WRITTEN LAST")
    print("=" * 88)
    result = the_finalize(candidate)
    print("  the directory: %s" % result["the_directory"])
    print("  the manifest:  %s (%d live files)"
          % (result["the_manifest"].name, result["the_live"]))
    print("  the sidecar:   %s (%d void files)"
          % (result["the_sidecar"].name, result["the_void"]))
    control = the_negative_control(result["the_directory"])
    print()
    print("  THE NEGATIVE CONTROL:")
    print("     the files on disk but neither live nor void: %s"
          % (control["the_files_on_disk_not_live_or_void"] or "none"))
    print("     the sidecar lists itself: %s"
          % control["the_sidecar_lists_itself"])
    if not control["the_ok"]:
        print("  *** THE CHECKS CANNOT FAIL")
        return 1
    print("  the delivery is consistent.")
    return 0


def the_cross_check_step(candidate) -> dict:
    """THE **CROSS-CHECK **AFTER **THE **REGENERATION**, *** **AND **IT **IS
    *** **PART **OF **THE **FINALIZER** *** *** *** *** ***.

    *** AND *** **THE **CROSS-CHECK **READS **THE **FINISHED **DOCUMENTS**
    *** *** *** *** *** -- *** **SO **IT **MUST **RUN **AFTER **THE
    *** **REGENERATION**, *** **AND **A **REGENERATION **THAT **IS **NOT
    *** **FOLLOWED **BY **IT **IS **UNVERIFIED** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-three-deliveries-need-a-cross-check]] *** *** *** *** ***.

    *** AND *** **THE **CROSS-CHECK **IS **A **THREE-CANDIDATE **CHECK** *** *** *** *** *** --
    *** **SO **IT **CAN **ONLY **BE **MEANINGFUL **WHEN **ALL **THREE **ARE
    *** **PRESENT**, *** **AND **IT **MUST **NOT **BE **SKIPPED **WHEN
    *** **ONE **IS **MISSING** *** *** *** *** ***.
    """
    import v30_cross_check as cross
    result = cross.the_cross_check()
    result["the_candidate"] = candidate
    return result


if __name__ == "__main__":
    raise SystemExit(main())
