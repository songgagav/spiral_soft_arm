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
#: *** AND **.3mf **IS **IN **IT**, *** **AND **IT **WAS **NOT** *** *** *** *** ***.
#: *** THE **SLICER's **FILE **IS **THE **ONE **THING **THE **USER **PUTS **INTO
#: *** **THE **PRINTER**, *** **AND **A **MANIFEST **THAT **DOES **NOT **LIST
#: *** **IT **CANNOT **SAY **WHAT **IS **TO **BE **PRINTED** *** *** *** *** ***.
INCLUDED_SUFFIXES = {".py", ".json", ".step", ".stl", ".3mf", ".png", ".md",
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

    *** *** *** *** *** AND **EVERY **CARRIED-FORWARD **ROW **IS **RE-HASHED** *** *** *** *** *** --
    *** **BECAUSE **A **ROW **THAT **IS **NOT **RE-HASHED **KEEPS **THE **HASH **IT **HAD **
    *** **WHEN **THE **BUILD **WROTE **IT** *** *** *** *** ***, *** **AND **ANY **FILE **THAT
    *** **WAS **EDITED **AFTER **THE **BUILD **THEN **CARRIES **A **STALE **HASH** *** *** *** *** ***.
    *** **THE **HASH **IS **THE **CLAIM** *** *** *** *** ***; *** **AN **UNVERIFIED **CLAIM **IS
    *** **NOT **A **CLAIM** *** *** *** *** ***. *** **SEE
    *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.

    *** *** *** *** *** AND **A **ROW **WHOSE **FILE **IS **NO **LONGER **ON **DISK **IS
    *** **DROPPED** *** *** *** *** *** -- *** **BECAUSE **THE **MANIFEST **MUST **NOT **LIST **A
    *** **FILE **THAT **IS **NOT **ON **DISK** *** *** *** *** ***.
    """
    repo_root = directory.parents[3]
    rows = {}
    for row in _the_manifest_rows(directory):
        relative = row["relative_path"]
        source = repo_root / relative
        if not source.is_file():
            continue        # *** THE **FILE **IS **GONE**, *** **SO **THE **ROW **IS **VOID**
        rows[relative] = {
            "relative_path": relative,
            "sha256": _sha256(source),
            "size_bytes": str(source.stat().st_size),
        }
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
    # *** *** *** *** *** AND **THE **SIDECAR **ALWAYS **DECLARES **ITSELF **VOID**, *** **AND
    # *** **IT **ALWAYS **SAYS **`the_ok` **IS **FALSE** *** *** *** *** *** -- *** **BECAUSE **A
    # *** **VOID **ARTEFACT **MUST **NOT **BE **READ **AS **A **PASS** *** *** *** *** ***. *** **THIS
    # *** **MUST **NOT **DEPEND **ON **WHETHER **ANYTHING **WAS **SUPERSEDED** *** *** *** *** ***:
    # *** **A **FILE **THAT **SAYS **"I **AM **A **VOID **RECORD" **AND **"THE **CHECK **PASSED"**
    # *** **IS **A **FILE **THAT **CAN **BE **COUNTED **AS **A **DELIVERABLE** *** *** *** *** ***. *** **SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]] *** *** *** *** ***.
    payload = {
        "the_ok": False,
        "the_n_checks": 1,
        "the_n_failures": 1,
        "the_self_check": [{
            "the_check": "this file records the SUPERSEDED artefacts of this "
                         "delivery directory",
            "the_expect": "the artefacts are void",
            "the_got": "the artefacts are void",
            "the_pass": False,
        }],
        "the_void": True,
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

    *** *** *** *** *** AND **THE **PATH **MUST **BE **KEPT**, *** **NOT **REDUCED **TO **A
    *** **BASENAME** *** *** *** *** *** -- *** **BECAUSE **A **ROW **MAY **NAME **A **FILE
    *** **IN **A **SUBDIRECTORY** *** *** *** *** *** (*** THE **PHYSICS_REVIEW's **OWN
    *** **MODULES** *** *** *** *** ***), *** **AND **THE **BASENAME **OF **SUCH **A **ROW
    *** **DOES **NOT **EXIST **IN **THE **DELIVERY **DIRECTORY** *** *** *** *** ***. *** **A
    *** **ROW **THAT **CANNOT **BE **FOUND **IS **NOT **RE-HASHED** *** *** *** *** ***, *** **SO
    *** **IT **KEEPS **A **STALE **HASH** *** *** *** *** ***. *** **SEE
    *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    """
    outputs = []
    for row in _the_manifest_rows(directory):
        relative = row["relative_path"]
        if "/%s/" % directory.name not in "/%s/" % relative:
            continue
        path = (directory.parents[3] / relative)
        if not path.is_file():
            # *** THE **ROW **IS **RELATIVE **TO **THE **REPO **ROOT**, *** **AND **THE
            # *** **DELIVERY **LIVES **THREE **DIRECTORIES **BELOW **IT** *** *** *** *** ***.
            path = (directory / Path(relative).name)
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

    # ---------- 3. THE PRINT JOB SHEET ---------- *** *** *** *** ***
    # *** *** *** *** *** AND **IT **IS **A **DELIVERABLE**, *** **SO **IT **MUST **BE
    # *** **REPORTED **AS **PRODUCED** *** *** *** *** *** -- *** **OTHERWISE **THE **SWEEPER
    # *** **VOIDS **IT**, *** **BECAUSE **IT **IS **NOT **ON **THE **MANIFEST** *** *** *** *** ***.
    import v30_print_job_sheet as jobsheet
    jobsheet_path = directory / "打印作业单.md"
    jobsheet_path.write_text(jobsheet.the_job_sheet(name), encoding="utf-8")
    produced.append(jobsheet_path)

    # ---------- 4. THE SEALING KIT ---------- *** *** *** *** ***
    # *** *** *** *** *** AND **IT **MUST **BE **EXPORTED **HERE**, *** **NOT **BY **A
    # *** *** *** *** *** SEPARATE **STEP **THAT **NOBODY **RUNS** *** *** *** *** *** -- *** **AND **IT
    # *** *** *** *** *** MUST **BE **REPORTED **AS **PRODUCED**, *** **OR **THE **SWEEPER **VOIDS
    # *** *** *** *** *** IT** *** *** *** ***. *** **SEE
    # *** [[a-closed-boundary-without-the-parts-is-not-a-delivery]] *** *** *** *** ***.
    import v30_sealing_kit_export as kitexport
    kitexport.the_export(name)
    kit_dir = directory / kitexport.THE_KIT_DIR_NAME
    produced.extend(sorted(kit_dir.glob("*.step")))
    produced.append(kit_dir / "the_manifest.json")

    # ---------- 5. THE BUILD's **OWN **ARTEFACTS** ---------- *** *** *** *** ***
    produced.extend(_the_build_outputs(directory))

    # ---------- 5b. THE **SLICER's **FILES** ---------- *** *** *** *** ***
    # *** AND **THEY **ARE **THE **ONE **THING **THE **USER **PUTS **INTO **THE
    # *** **PRINTER**, *** **AND **THEY **ARE **NOT **THE **BUILD's **OUTPUT**,
    # *** **SO **THEY **ARE **NOT **IN **THE **BUILD's **OWN **MANIFEST**,
    # *** **AND **THE **SWEEPER **WOULD **VOID **THEM** *** *** *** *** ***.
    # *** AND **THEY **ARE **FOUND **BY **THEIR **OWN **NAME**, *** **AND **NOT
    # *** **BY **THE **BUILD's **MANIFEST**, *** **AND **THE **NAME **CARRIES
    # *** **THE **CANDIDATE's **OWN **ID** *** *** *** *** ***.
    import model_contract as _mct
    import v30_machine_contract as _vmc
    _contract = _mct.load_contract(overlay=_vmc.the_v30_machine_contract())
    _tag = _contract.candidate_id.replace("/", "_")
    # *** AND **IT **IS **EVERY **3MF **OF **THE **CANDIDATE**, *** **AND **NOT
    # *** **ONLY **THE **PRINT **SEGMENTS**: *** **THE **FRICTION **COUPON **IS
    # *** **A **3MF **TOO**, *** **AND **IT **IS **THE **ONE **PRINT **THAT
    # *** **SETS **mu** *** *** *** *** ***.
    for _path in sorted(directory.glob("SpiRobs_%s_*.3mf" % _tag)):
        produced.append(_path)

    superseded = _the_sweep(directory, produced)
    sidecar = _the_sidecar(directory, produced, superseded, contract)
    # ---------- 6. THE MANIFEST *** *** *** *** *** -- *** **AND **IT **IS **WRITTEN **LAST**
    # *** *** *** *** *** AND **IT **IS **WRITTEN **AGAIN **AFTER **THE **SIDECAR**, *** **BECAUSE
    # *** **THE **MANIFEST **HASHES **THE **SIDECAR** *** *** *** *** ***. *** **A **ROW **HASHED
    # *** **BEFORE **THE **FILE **IS **WRITTEN **IS **STALE** *** *** *** *** ***, *** **AND **A
    # *** **STALE **HASH **IS **A **MANIFEST **THAT **LIES** *** *** *** *** ***. *** **SEE
    # *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    manifest = _the_rewrite_manifest(directory, produced)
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

    # ---------- 4. THE **HASHES *** *** *** *** *** -- *** **AND **THIS **IS **THE
    # *** **CHECK **THAT **THE **MEMBERSHIP **CHECK **CANNOT **MAKE** *** *** *** *** ***.
    # *** *** *** *** *** AND **MEMBERSHIP **ALONE **IS **NOT **ENOUGH** *** *** *** *** *** -- *** **A
    # *** **MANIFEST **CAN **LIST **EVERY **FILE **ON **DISK** *** *** *** *** ***, *** **AND
    # *** **EVERY **HASH **CAN **BE **STALE** *** *** *** *** ***, *** **AND **THE **DELIVERY
    # *** **WOULD **STILL **PASS** *** *** *** *** ***. *** **THE **HASH **IS **THE **CLAIM**,
    # *** **AND **AN **UNVERIFIED **CLAIM **IS **NOT **A **CLAIM** *** *** *** *** ***. *** **SEE
    # *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    repo_root = directory.parents[3]
    stale = []
    missing = []
    for row in _the_manifest_rows(directory):
        relative = row["relative_path"]
        source = repo_root / relative
        if not source.is_file():
            missing.append(relative)
            continue
        if _sha256(source) != row["sha256"]:
            stale.append(relative)

    # ---------- 5. THE **PRODUCT **CALLED **VOID** *** *** *** *** *** -- *** **AND **THIS **IS
    # *** *** *** *** *** THE **CHECK **THAT **THE **MEMBERSHIP **CHECK **CANNOT **MAKE** *** *** *** *** ***.
    # *** *** *** *** *** AND **IT **IS **THE **CHECK **THAT **FOUND **THE **STL **DEFECT**
    # *** *** *** *** *** (*** 2026-12-07 ***) *** *** *** *** ***. *** **A **FILE **THAT **IS
    # *** *** *** *** *** ACCOUNTED **FOR **AS **VOID **PASSES **THE **MEMBERSHIP **CHECK** *** *** *** *** ***,
    # *** **AND **IT **PASSES **THE **HASH **CHECK** *** *** *** *** ***, *** **AND **YET **IT **IS **THE
    # *** *** *** *** *** FILE **YOU **SLICE** *** *** *** *** ***. *** **SO **THE **CHECK **HAS **TO
    # *** *** *** *** *** ASK **THE **DELIVERY's **OWN **EXPORT **RECORD **WHO **ITS **PRODUCT **IS** *** *** *** *** ***,
    # *** **AND **THEN **ASK **THE **SIDECAR **WHETHER **IT **AGREES** *** *** *** *** ***. *** **SEE
    # *** [[a-closed-boundary-without-the-parts-is-not-a-delivery]] *** *** *** *** ***.
    record_path = directory / "V27打印段导出.json"
    product = set()
    if record_path.is_file():
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
        except ValueError:
            record = {}
        for segment in record.get("segments", []):
            for key in ("file", "step_file"):
                if segment.get(key):
                    product.add(segment[key])
    called_void = sorted(product & void_names)

    return {
        "the_files_on_disk_not_live_or_void": unaccounted,
        "the_sidecar_lists_itself": self_listed,
        "the_manifest_rows_with_a_stale_hash": sorted(stale),
        "the_manifest_rows_whose_file_is_missing": sorted(missing),
        "the_delivery_own_products_called_void": called_void,
        "the_live": len(manifest_names),
        "the_void": len(void_names),
        "the_ok": (not unaccounted and not self_listed
                   and not stale and not missing and not called_void),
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
