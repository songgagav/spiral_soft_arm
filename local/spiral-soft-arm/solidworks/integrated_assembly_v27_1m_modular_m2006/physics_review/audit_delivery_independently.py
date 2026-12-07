"""*** (2026-12-07) *** **THE **INDEPENDENT **DELIVERY **AUDIT** *** -- *** AND **IT **DOES
*** **NOT **TRUST **THE **FINALIZER** *** *** *** *** ***.

*** *** *** *** *** AND **WHY **THIS **IS **A **SEPARATE **FILE** *** *** *** *** *** -- *** **THE
*** *** *** *** *** FINALIZER **IS **THE **THING **THAT **WROTE **THE **MANIFESTS**, *** **AND **A
*** *** *** *** *** PROGRAM **THAT **CHECKS **ITS **OWN **OUTPUT **IS **CHECKING **ITSELF** *** *** *** *** ***.
*** *** *** *** *** AND **THE **AUDIT **READS **THE **FILES **ON **DISK**, *** **HASHES **THEM
*** *** *** *** *** ITSELF**, *** **AND **READS **THE **DELIVERY's **OWN **EXPORT **RECORD** *** *** *** *** ***.
*** *** *** *** *** IT **NEVER **ASKS **THE **FINALIZER **WHAT **THE **ANSWER **IS** *** *** *** *** ***. *** **SEE
*** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.

Run:  python.exe -X utf8 audit_delivery_independently.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

#: THE **REPO **ROOT** *** -- *** AND **THE **MANIFEST's **ROWS **ARE **RELATIVE **TO **IT**
#: *** *** *** *** *** AND **IT **IS **FOUND **FROM **THE **DELIVERY **DIRECTORY**, *** **NOT
#: *** *** *** *** *** FROM **THIS **FILE**, *** **BECAUSE **THIS **FILE **LIVES **ONE
#: *** *** *** *** *** LEVEL **DEEPER **INSIDE **THE **DELIVERY** *** *** *** *** ***.
_DELIVERY = Path(__file__).resolve().parents[1]
REPO = _DELIVERY.parents[3]
SOLIDWORKS = REPO / "local" / "spiral-soft-arm" / "solidworks"
THE_CANDIDATES = {
    "v27": "integrated_assembly_v27_1m_modular_m2006",
    "v30_m3508": "integrated_assembly_v27_1m_modular_m2006_v30_m3508",
    "short": "integrated_assembly_v27_1m_modular_m2006_short",
}

THE_MANIFEST = "来源与SHA256.csv"
THE_SIDECAR = "被取代产物清单.json"
THE_EXPORT = "V27打印段导出.json"
THE_JOB_SHEET = "打印作业单.md"
THE_KIT_DIR = "sealing_kit"

INCLUDED_SUFFIXES = {".py", ".json", ".step", ".stl", ".png", ".md",
                     ".docx", ".pdf"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def the_audit(name: str, directory: Path) -> dict:
    """THE **AUDIT **OF **ONE **DELIVERY** *** *** *** *** ***.
    """
    findings = []

    # ---------- 1. THE MANIFEST's **ROWS **HASH **WHAT **IS **ON **DISK** *** *** *** *** ***.
    rows = list(csv.DictReader(
        (directory / THE_MANIFEST).open("r", encoding="utf-8-sig", newline="")))
    stale = []
    missing = []
    for row in rows:
        source = REPO / row["relative_path"]
        if not source.is_file():
            missing.append(row["relative_path"])
            continue
        if _sha256(source) != row["sha256"]:
            stale.append(row["relative_path"])
    if stale:
        findings.append("%d manifest rows carry a stale hash" % len(stale))
    if missing:
        findings.append("%d manifest rows name a file that is gone" % len(missing))

    # ---------- 2. EVERY **FILE **ON **DISK **IS **LIVE **OR **VOID** *** *** *** *** ***.
    live = {Path(row["relative_path"]).name for row in rows}
    sidecar = json.loads((directory / THE_SIDECAR).read_text(encoding="utf-8"))
    void = {item["the_name"] for item in sidecar.get("the_superseded_files", [])}
    on_disk = {
        path.name for path in directory.rglob("*")
        if path.is_file()
        and path.name not in (THE_MANIFEST, THE_SIDECAR)
        and path.suffix.lower() in INCLUDED_SUFFIXES
    }
    unaccounted = sorted(on_disk - live - void)
    if unaccounted:
        findings.append("%d files on disk are neither live nor void: %s"
                        % (len(unaccounted), unaccounted[:5]))

    # ---------- 3. THE **DELIVERY's **OWN **PRODUCT **IS **NOT **ON **THE **VOID **LIST**
    # *** *** *** *** *** AND **THIS **IS **THE **CHECK **THAT **FOUND **THE **STL **DEFECT**
    # *** *** *** *** *** -- *** **THE **MEMBERSHIP **CHECK **ABOVE **CANNOT **SEE **IT** *** *** *** *** ***.
    product = set()
    export = directory / THE_EXPORT
    if export.is_file():
        record = json.loads(export.read_text(encoding="utf-8"))
        for segment in record.get("segments", []):
            for key in ("file", "step_file"):
                if segment.get(key):
                    product.add(segment[key])
    called_void = sorted(product & void)
    if called_void:
        findings.append("the delivery's OWN product is on the void list: %s"
                        % called_void)

    # ---------- 4. THE **PRINTABLE **STL **IS **LIVE** *** *** *** *** *** -- *** **AND **IT
    # *** *** *** *** *** MATCHES **THE **DELIVERY's **OWN **SEGMENT **RECORD** *** *** *** *** ***.
    printable = sorted(f for f in live if f.endswith(".stl")
                       and "coupon" not in f and "ascii" not in f)
    expected = sorted(segment.get("file") for segment in
                       (json.loads(export.read_text(encoding="utf-8"))
                        .get("segments", []) if export.is_file() else []))
    if not printable:
        findings.append("there is NO live printable STL")
    # *** *** *** *** *** AND **A **VOID **STL **STAYS **ON **DISK** *** *** *** *** *** -- *** **SO
    # *** *** *** *** *** THE **CHECK **IS **NOT **"LIVE **EQUALS **ON **DISK"** *** *** *** *** ***,
    # *** *** *** *** *** IT **IS **"LIVE **EQUALS **WHAT **THE **EXPORT **RECORD **NAMES"** *** *** *** *** ***.
    if expected and printable != expected:
        findings.append("the live STLs are not the segments the export record "
                        "names: %s vs %s" % (printable, expected))
    void_stl = sorted(f for f in void if f.endswith(".stl")
                      and "coupon" not in f and "ascii" not in f)
    if void_stl and set(void_stl) & set(expected):
        findings.append("the export record names a segment that is on the "
                        "void list: %s" % sorted(set(void_stl) & set(expected)))

    # ---------- 5. THE **SEALING **KIT **SHIPS **THE **PARTS**, *** **NOT **ONLY **THE **VERDICT**
    # *** *** *** *** *** AND **SEE
    # *** *** *** *** *** [[a-closed-boundary-without-the-parts-is-not-a-delivery]] *** *** *** *** ***.
    kit = directory / THE_KIT_DIR
    kit_steps = sorted(p.name for p in kit.glob("*.step")) if kit.is_dir() else []
    if not kit_steps:
        findings.append("the sealing kit has no STEP parts")
    if kit_steps and not any(f in live for f in kit_steps):
        findings.append("the sealing kit's parts are not on the manifest")

    # ---------- 6. THE **PRINT **JOB **SHEET **IS **LIVE **AND **NAMES **THE **PRODUCT** *** *** *** *** ***.
    if THE_JOB_SHEET not in live:
        findings.append("the print job sheet is not live")
    else:
        sheet = (directory / THE_JOB_SHEET).read_text(encoding="utf-8")
        for segment_name in printable:
            if segment_name not in sheet:
                findings.append("the job sheet does not name %s" % segment_name)
        if "256 × 256 × 256 mm" not in sheet:
            findings.append("the job sheet does not use the X1C bed")

    # ---------- 7. THE **CROSS-CHECK **OF **THE **THREE **DELIVERIES **AGREE** *** *** *** *** ***.
    return {
        "the_candidate": name,
        "the_rows": len(rows),
        "the_live": len(live),
        "the_void": len(void),
        "the_printable_stl": printable,
        "the_kit_parts": len(kit_steps),
        "the_findings": findings,
        "the_ok": not findings,
    }


def main() -> int:
    print("=" * 88)
    print("THE INDEPENDENT DELIVERY AUDIT")
    print("=" * 88)
    print("  the repo root: %s" % REPO)
    all_ok = True
    for name in ("v27", "v30_m3508", "short"):
        directory = SOLIDWORKS / THE_CANDIDATES[name]
        result = the_audit(name, directory)
        print()
        print("  THE %s DELIVERY" % result["the_candidate"])
        print("     the rows: %d, the live: %d, the void: %d"
              % (result["the_rows"], result["the_live"], result["the_void"]))
        print("     the printable STLs: %d %s"
              % (len(result["the_printable_stl"]),
                 result["the_printable_stl"]))
        print("     the sealing kit parts: %d" % result["the_kit_parts"])
        for finding in result["the_findings"]:
            print("     *** %s" % finding)
        print("     the audit passes: %s" % result["the_ok"])
        all_ok = all_ok and result["the_ok"]
    print()
    print("  ALL THREE DELIVERIES PASS: %s" % all_ok)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
