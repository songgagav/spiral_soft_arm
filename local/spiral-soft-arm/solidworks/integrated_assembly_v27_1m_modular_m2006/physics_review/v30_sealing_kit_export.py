r"""*** (2026-12-07) *** **THE **SEALING **KIT **EXPORTER** *** -- *** AND **IT **EXPORTS **THE
*** **KIT **OF **EVERY **CANDIDATE**, *** **NOT **ONLY **THE **v27's** *** *** *** *** ***.

*** *** *** *** *** AND **THE **DEFECT **THIS **FILE **WAS **WRITTEN **FOR** *** *** *** *** *** --
*** **ONLY **THE **v27 **DELIVERY **HAD **PRINTABLE **SEAL **PARTS **ON **DISK** *** *** *** *** ***.
*** **THE **M3508 **AND **THE **SHORT **ARM **DELIVERIES **HAD **THE **KIT's **JSON** *** **AND
*** **ITS **VERDICT** *** (*** "THE **BOUNDARY **IS **CLOSED" ***), *** **BUT **NO **STEP **FILES**
*** *** *** *** *** -- *** **SO **THOSE **TWO **MACHINES **CANNOT **BE **SEALED **FROM **THEIR
*** **OWN **DELIVERY** *** *** *** *** ***. *** **A **DOCUMENT **THAT **CLAIMS **A **BOUNDARY **IS
*** **CLOSED **AND **SHIPS **NO **PART **TO **CLOSE **IT **WITH **IS **A **DELIVERY **THAT **CANNOT
*** **BE **BUILT** *** *** *** *** ***. *** **SEE
*** [[a-superseded-artefact-is-void-not-deleted]] *** *** *** *** *** AND
*** [[every-artefact-must-carry-the-same-three-keys]] *** *** *** *** ***.

*** *** *** *** *** AND **WHY **THE **EXPORT **IS **A **DIFFERENT **JOB **FROM **THE **v29's**
*** *** *** *** *** -- *** **THE **v29's **EXPORTER **(`_v29_export_kit.py`) **IS **HARD-WIRED **TO
*** **THE **v27's **CACHED **ASSEMBLY **PICKLE** *** *** *** *** ***, *** **AND **THE **M3508 **MOVES
*** **THE **CHAMBER's **WALLS **FROM **r 128/132 **TO **r 138/142** *** *** *** *** ***, *** **SO
*** **COPYING **THE **v27's **PART **FILES **WOULD **PUT **THE **WRONG **RINGS **IN **THE **WRONG
*** **MACHINE** *** *** *** *** ***. *** **EVERY **RING **HERE **IS **BUILT **FROM **THAT
*** **CANDIDATE's **OWN **SOLIDS** *** *** *** *** ***. *** **SEE
*** [[v30-m3508-dry-wet-boundary-is-closed]] *** *** *** *** ***.

Run:  python.exe -X utf8 v30_sealing_kit_export.py --candidate v27|v30_m3508|short
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_sealing_kit as kit_module  # noqa: E402

#: THE **SUBDIRECTORY's **NAME**, *** **INSIDE **THE **DELIVERY **DIRECTORY** *** *** *** *** ***.
THE_KIT_DIR_NAME = "sealing_kit"

#: *** (2026-12-14) *** **THE **KIT **IS **PRINTED**, *** **AND **NOT **MACHINED**
#: *** **OUT **OF **316L** *** *** *** *** ***.
#:
#: *** **THE **MATERIAL **WAS **"316L stainless steel" **AND **NOBODY **EVER
#: *** **AUTHORISED **IT** *** **-- **THE **CONTRACT **NEVER **SAID **WHAT
#: *** **THE **KIT **IS **MADE **OF**, *** **AND **THE **STRING **WAS **A
#: *** **CONSTANT **I **TYPED **INTO **THIS **FILE** *** *** *** *** ***.
#:
#: *** AND **IT **WAS **NOT **A **COSMETIC **STRING**: *** **THE **KIT's
#: *** **MASS **IS **5760.2 g **OF **STEEL**, *** **AND **THAT **MASS **IS
#: *** **IN **THE **BUDGET**, *** **AND **THE **BUDGET's **WHOLE **BALLAST
#: *** **BAND **IS **305.9 g** *** *** *** *** ***.
#:
#: *** AND **THE **USER **DECIDED **ON **2026-12-14**: *** **THE **KIT **IS
#: *** **A **3D **PRINTED **PART** *** *** *** *** ***.
#:
#: *** AND **THE **DENSITY **IS **NOW **DECLARED **HERE**, *** **IN **THE
#: *** **FILE **THAT **WRITES **THE **MANIFEST**, *** **AND **THE **BUDGET
#: *** **READS **IT **FROM **THERE** *** **-- **AND **THERE **IS **ONE
#: *** **DENSITY **IN **THE **PROJECT**, *** **NOT **TWO** *** *** *** *** ***.
THE_KIT_MATERIAL = "TPU 95A, 3D printed"
THE_KIT_DENSITY_G_PER_CM3 = 1.21


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def the_export(candidate: str) -> dict:
    """THE **KIT **OF **ONE **CANDIDATE**, *** **EXPORTED **AS **STEP **FILES** *** *** *** *** ***.
    """
    import cadquery as cq

    contract = kit_module.the_contract(candidate)
    directory = contract.delivery_directory
    out_dir = directory / THE_KIT_DIR_NAME
    out_dir.mkdir(parents=True, exist_ok=True)

    result = kit_module.gen.build_v27_assembly(contract)
    kit, geometry = kit_module.the_kit(result.components)

    entries = []
    index = 0
    written = set()
    for tag in sorted(kit):
        parts = kit[tag]
        if not isinstance(parts, list):
            parts = [parts]
        for part in parts:
            index += 1
            volume = 0.0
            try:
                volume = float(part.Volume())
            except Exception:
                volume = 0.0
            if volume < 1.0:
                entries.append({
                    "the_name": "%s_%02d" % (tag.split()[0], index),
                    "the_tag": tag,
                    "the_bytes": 0,
                    "the_volume_mm3": volume,
                    "the_status": "EMPTY -- NOT EXPORTED",
                })
                continue
            name = "%s_%02d" % (tag.split()[0].replace(" ", "_"), index)
            path = out_dir / ("%s.step" % name)
            cq.exporters.export(part, str(path), exportType="STEP")
            written.add(path.name)
            entries.append({
                "the_name": path.name,
                "the_tag": tag,
                "the_bytes": path.stat().st_size,
                "the_volume_mm3": volume,
                "the_sha256": _sha256(path),
                "the_status": "exported",
            })

    # *** AND (2026-12-18) *** **AND **THE **STALE **FILES **MUST **GO** *** *** *** *** *** --
    # *** **THE **MERGE **REMOVED **THE **CANISTER's **WALL **PORTS **FROM **THE
    # *** **v30_m3508**, *** **AND **SO **IT **HAS **NO **G1 **ANY **MORE** *** **-- **AND
    # *** **A **G1_01.step **LEFT **IN **THE **DELIVERY **FOLDER **IS **A **PART
    # *** **THAT **THIS **MACHINE **DOES **NOT **HAVE** *** *** *** *** ***.
    # *** AND *** **AND **THE **EXPORTER **ONLY **EVER **WROTE** *** **-- **IT **NEVER
    # *** **DELETED** *** **-- **AND **SO **THE **FOLDER **KEPT **THE **OLD
    # *** **ONES** *** *** *** *** ***.
    # *** AND *** **AND **THE **MANIFEST **IS **THE **DELIVERY's **OWN **LIST**,
    # *** **SO **IT **MUST **MATCH **THE **FOLDER** *** *** *** *** ***.
    removed = []
    for stale in sorted(out_dir.glob("*.step")):
        if stale.name in written:
            continue
        stale.unlink()
        removed.append(stale.name)
    if removed:
        print("  the STALE files removed (the kit no longer has these parts): %s"
              % ", ".join(removed))

    payload = {
        "the_candidate_id": contract.candidate_id,
        "the_note": "EVERY RING IS BUILT FROM THIS CANDIDATE's OWN SOLIDS. "
                    "NOTHING IS COPIED FROM ANOTHER MACHINE.",
        "the_material": THE_KIT_MATERIAL,
        "the_density_g_per_cm3": THE_KIT_DENSITY_G_PER_CM3,
        "the_material_decision": (
            "THE USER DECIDED ON 2026-12-14 THAT THE SEALING KIT IS A 3D "
            "PRINTED PART. IT WAS 316L STAINLESS STEEL BEFORE THAT, AND THAT "
            "WAS A CONSTANT NOBODY AUTHORISED, AND IT PUT 5760.2 g OF STEEL "
            "INTO THE BUDGET."),
        "the_geometry": geometry,
        "the_parts": entries,
        "the_n_parts": len(entries),
        "the_n_empty": sum(1 for e in entries if e["the_status"] != "exported"),
        "the_total_volume_mm3": sum(e["the_volume_mm3"] for e in entries),
        # *** AND (2026-12-18) *** **AND **THE **MANIFEST **RECORDS **WHAT
        # *** **IT **REMOVED** *** **-- **SO **THE **DELETION **IS **NOT
        # *** **SILENT**, *** **AND **A **READER **CAN **SEE **THAT **THE
        # *** **KIT **ONCE **HAD **A **PART **IT **NO **LONGER **HAS** *** *** *** *** ***.
        "the_removed_files": removed,
    }
    manifest = out_dir / "the_manifest.json"
    manifest.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="v27",
                        choices=["v27", "v30_m3508", "short"])
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    names = ["v27", "v30_m3508", "short"] if args.all else [args.candidate]
    for name in names:
        payload = the_export(name)
        print("  %-18s %2d parts, %d empty, %10.1f mm3"
              % (payload["the_candidate_id"], payload["the_n_parts"],
                 payload["the_n_empty"], payload["the_total_volume_mm3"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
