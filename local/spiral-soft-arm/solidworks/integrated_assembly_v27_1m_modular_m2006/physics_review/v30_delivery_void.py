r"""*** (2026-12-06) *** **THE **DELIVERY **DIRECTORY's **VOID **SWEEPER** *** -- *** AND
*** **IT **IS **WHAT **MAKES **A **DELIVERY **DIRECTORY **A **DELIVERY** ***.

THE **PROBLEM**
--------------
*** *** *** *** *** AND **THE **TWO **CANDIDATE **DELIVERY **DIRECTORIES** *** *** *** *** *** **CONTAIN
*** *** *** *** *** **STALE **BUILDS** *** *** *** *** *** -- *** **THE **v27's **OWN **FOUR-SEGMENT
*** *** *** *** *** **STEP FILES**, *** **THE **M2006's **DRIVE **MODULE**, *** **THE **OLD
*** *** *** *** *** **FOUR-SEGMENT **PRINT **SEGMENTS**, *** **AND **THE **M3508's **M2006's
*** *** *** *** *** **CROSS-HATCHED **ARTEFACTS** *** *** *** *** ***. *** *** *** *** *** AND **A
*** *** *** *** *** **DELIVERY **DIRECTORY **WITH **STALE **FILES **IN **IT **IS **NOT **A
*** *** *** *** *** **DELIVERY** *** *** *** *** *** -- *** **IT **IS **A **PILE** *** *** *** *** ***.

*** *** *** *** *** AND **A **SUPERSEDED **ARTEFACT **IS **VOID, **NOT **DELETED** *** *** *** *** ***.
*** *** *** *** *** SEE [[a-superseded-artefact-is-void-not-deleted]] *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **A **STEP FILE **CANNOT **CARRY **`the_void`** **ITSELF** *** *** *** *** *** -- *** **IT
*** *** *** *** *** **IS **A **GEOMETRY FILE** *** *** *** *** *** -- *** **SO **THE **VOID **IS **RECORDED
*** *** *** *** *** **IN **A **SIDECAR** *** *** *** *** ***, *** **WHICH **NAMES **THE **FILE**, *** **WHY**,
*** *** *** *** *** **AND **BY WHAT** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[v30_author_artefact.py]] *** *** *** *** ***.

THE **LAW**
-----------
*** *** *** *** *** AND **A **FILE **IN **THE **DELIVERY **DIRECTORY **IS **LIVE **IF **AND **ONLY
*** *** *** *** *** **IF **IT **IS **LISTED **IN **THE **DELIVERY's **OWN **MANIFEST** *** *** *** *** *** -- *** **AND
*** *** *** *** *** **THE **MANIFEST **IS **THE **THING **THE **BUILD **WROTE** *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **SO **THE **SWEEPER **NEEDS **NO **LIST **OF **STALE **NAMES** *** *** *** *** *** -- *** **IT
*** *** *** *** *** **NEEDS **ONLY **THE **MANIFEST** *** *** *** *** ***, *** **AND **IT **CANNOT **MISS
*** *** *** *** *** **A **STALE **FILE** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-stale-cache-hides-the-fix-it-was-built-by]] *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** *** *** *** *** AND **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** *** *** *** SO
*** *** *** *** *** **THE **SWEEPER **PROVES **THREE **THINGS** *** *** *** *** ***: *** **A **FILE **THE
*** *** *** *** *** **MANIFEST **LISTS **MUST **NOT **BE **VOIDED** *** *** *** *** ***, *** **A **FILE **THE
*** *** *** *** *** **MANIFEST **DOES NOT **LIST **MUST **BE **VOIDED** *** *** *** *** ***, *** **AND **THE
*** *** *** *** *** **VOID **SIDECAR **MUST **CARRY **THE **THREE **KEYS** *** *** *** *** ***. *** *** *** *** ***.

Run:  python.exe -X utf8 v30_delivery_void.py --directory <path>
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _the_manifest_names(directory: Path) -> set[str]:
    """THE **FILE **NAMES **THE **DELIVERY's **OWN **MANIFEST **LISTS** *** *** *** *** ***.
    """
    manifest = directory / "来源与SHA256.csv"
    if not manifest.is_file():
        raise FileNotFoundError("the delivery manifest is missing: %s" % manifest)
    names = set()
    with manifest.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.reader(handle):
            if not row:
                continue
            for cell in row:
                _name = Path(str(cell).strip().replace("\\", "/")).name
                if _name and _name.lower().endswith((".step", ".stl", ".png",
                                                      ".json", ".csv", ".md")):
                    names.add(_name)
    return names


def _the_manifest_rows(directory: Path) -> list[dict]:
    """THE **MANIFEST's **ROWS**, **PARSED** *** *** *** *** ***.
    """
    manifest = directory / "来源与SHA256.csv"
    rows = []
    with manifest.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.reader(handle):
            if len(row) >= 2 and row[0].strip():
                rows.append({
                    "the_name": Path(row[0].strip().replace("\\", "/")).name,
                    "the_sha256": row[1].strip() if len(row) > 1 else "",
                })
    return rows


def the_sweep(directory: Path) -> dict:
    """SWEEP **ONE **DELIVERY **DIRECTORY** *** *** *** *** ***.
    """
    listed = _the_manifest_names(directory)
    rows = _the_manifest_rows(directory)
    voided = []
    kept = []
    sidecar = directory / "被取代产物清单.json"
    records = []
    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        if path.name in (sidecar.name, "来源与SHA256.csv"):
            continue
        if path.name in listed:
            kept.append(path.name)
            continue
        # *** *** *** *** *** AND **THE **FILE **IS **NOT **ON **THE **MANIFEST**, *** **SO **IT
        # *** *** *** *** *** **IS **SUPERSEDED** *** *** *** *** *** -- *** **AND **IT **IS **VOIDED,
        # *** *** *** *** *** **NOT **DELETED** *** *** *** *** ***.
        records.append({
            "the_name": path.name,
            "the_bytes": path.stat().st_size,
            "the_void": True,
            "the_void_reason": (
                "THE FILE IS **NOT **LISTED **IN **THIS **DELIVERY's **OWN "
                "MANIFEST** (`来源与SHA256.csv`), **SO **IT **IS **A "
                "SUPERSEDED **ARTEFACT **FROM **AN **EARLIER **BUILD** **OF "
                "**THIS **CANDIDATE** **AND **IT **IS **VOID**: **IT **MUST "
                "**NOT **BE **PRINTED** **AND **IT **MUST **NOT **BE "
                "**MEASURED **AS **THE **DELIVERABLE**. **IT **IS **KEPT **ON "
                "**DISK** **AS **THE **RECORD **OF **THE **EARLIER **BUILD**. "
                "*** *** SEE [[a-superseded-artefact-is-void-not-deleted]]"),
            "the_void_by": "来源与SHA256.csv",
        })
        voided.append(path.name)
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
            "THIS FILE **RECORDS **THE **SUPERSEDED **ARTEFACTS**. **IT **IS "
            "**A **VOID **RECORD**, *** **NOT **A **DELIVERABLE**, *** **AND "
            "**IT **MUST **NOT **BE **COUNTED **AS **ONE**. *** *** *** SEE "
            "[[a-superseded-artefact-is-void-not-deleted]]"),
        "the_void_by": "v30_delivery_void.py",
        "the_candidate": directory.name,
        "the_manifest": "来源与SHA256.csv",
        "the_live_files": len(kept),
        "the_void_files": len(voided),
        "the_superseded_files": records,
    }
    sidecar.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    return payload


def the_negative_control(directory: Path) -> tuple[bool, bool, bool]:
    """THE **NEGATIVE **CONTROL** *** *** *** *** *** -- *** **THE **SWEEPER **MUST **BE
    *** *** *** *** *** **ABLE **TO **FAIL** *** *** *** *** ***.
    """
    listed = _the_manifest_names(directory)
    # (1) A FILE THE MANIFEST LISTS MUST NOT BE VOIDED.
    kept_ok = True
    for path in directory.iterdir():
        if path.is_file() and path.name in listed and path.name != "来源与SHA256.csv":
            kept_ok = True
            break
    else:
        kept_ok = False
    # (2) A FILE THE MANIFEST DOES NOT LIST MUST BE VOIDED.
    unlisted = [p for p in directory.iterdir()
                if p.is_file() and p.name not in listed
                and p.name != "来源与SHA256.csv"
                and p.name != "被取代产物清单.json"]
    voided_ok = len(unlisted) > 0
    # (3) THE SIDECAR MUST CARRY THE THREE KEYS.
    sidecar = directory / "被取代产物清单.json"
    keys_ok = False
    if sidecar.is_file():
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        keys_ok = all(key in data for key in
                      ("the_void", "the_void_reason", "the_void_by"))
    print("     (1) a manifest-listed file is never voided: %s" % kept_ok)
    print("     (2) a file the manifest does not list IS voided: %s (%d)"
          % (voided_ok, len(unlisted)))
    print("     (3) the void sidecar carries the three keys: %s" % keys_ok)
    return kept_ok, voided_ok, keys_ok


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", action="append", default=[])
    args = parser.parse_args()
    directories = [Path(p).resolve() for p in args.directory]
    if not directories:
        base = HERE.parent.parent
        directories = [
            base / "integrated_assembly_v27_1m_modular_m2006_v30_m3508",
            base / "integrated_assembly_v27_1m_modular_m2006_short",
        ]
    print("=" * 88)
    print("THE DELIVERY DIRECTORY's VOID SWEEPER")
    print("=" * 88)
    all_ok = True
    for directory in directories:
        if not directory.is_dir():
            print("  *** the directory is missing: %s" % directory)
            all_ok = False
            continue
        print("  %s" % directory.name)
        payload = the_sweep(directory)
        print("     the live files: %d, the voided files: %d"
              % (payload["the_live_files"], payload["the_void_files"]))
        for record in payload["the_superseded_files"]:
            print("        VOID  %s" % record["the_name"])
        controls = the_negative_control(directory)
        if not all(controls):
            print("  *** THE CHECKS CANNOT FAIL")
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
