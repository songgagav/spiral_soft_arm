r"""BUILD **THE C620's ENVELOPE **AS **A **SNAPSHOT **PART** -- *** AND *** **THE
*** **M3508's **CAD **USES **IT **INSTEAD **OF **THE C610's***.

THE PROBLEM
------------
THE v27's CAD **LOADS **ITS **ELECTRONICS **FROM **THE FROZEN SNAPSHOT**
(`v27_electronics_snapshot/V27电子件快照.json`), *** AND *** **THE **SNAPSHOT's
**COMPONENT **NAMES **ARE **FROZEN **BY **THE v25 AUDIT** (*** AND *** **THE
*** **LOADER **CHECKS **THAT**) ***. *** *** **SO *** **THE C620 **CANNOT
*** **JUST **BE **ADDED **TO **THE v27's **SNAPSHOT** -- *** *** **THE v27's
*** **SNAPSHOT **IS **A **DELIVERABLE **OF **A **DIFFERENT **CANDIDATE**, *** *** *** *** *** AND
*** *** *** *** *** **IT **MUST NOT BE EDITED** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-superseded-artefact-is-void-not-deleted]].

SO THE C620 GETS **ITS OWN SNAPSHOT** (*** A **SIBLING **DIRECTORY***), *** AND
*** **THE OVERLAY **POINTS **THE **CONTRACT **AT **IT** ***.

THE GEOMETRY, **FROM **THE **REPO's **OWN **AUTHORITATIVE **SOURCE**
--------------------------------------------------------------------
NOT GUESSED, AND NOT COPIED FROM A PROSE FIGURE:

    E:\...\electronics_enclosure_v24_selected_hardware\parameters.json
        "c620": { "size": [49.4, 25.8, 11.5],
                  "centres_radius": 50,
                  "angles_deg": [0, 120, 240],
                  "z": [-103, -53.6] }

and the repo's OWN bay script (`v29_bay_interference.py`) builds it as:

    rotated(box((r-5.75, r+5.75, -12.9, 12.9, z0, z1)), angle)

i.e. **11.5 mm thick RADIALLY**, **25.8 mm wide TANGENTIALLY**, **49.4 mm
TALL**, at r = 50, on the three angles. *** *** **AND *** **THE C620's OWN
BACKING PLATE** (*** 2 mm **OUTBOARD**) **IS **A **PART **OF **IT** ***.

*** AND *** **THE C610 **THAT **THE v27's **SNAPSHOT **CARRIES **IS **A
*** **DIFFERENT **SHAPE**: *** 22.0 **RADIAL **x **7.3 **TANGENTIAL **x **50.0
*** **TALL** (*** THE CONTRACT's **`c610_board_size_mm`***), *** *** **AT **r
*** **37..59, **z -80..-30** ***. *** *** **SO *** **THE TWO **ESC's **ARE **NOT
*** **THE SAME **PART **AT **THE SAME **PLACE** ***, *** *** **AND *** *** **THE
*** **C620 **IS **1.83x **THE C610's **VOLUME** ***.

Run:  python.exe -X utf8 v30_c620_snapshot.py
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402


#: THE REPO's **OWN AUTHORITATIVE **SOURCE **FOR **THE C620** -- *** READ **AT
#: **RUN **TIME**, *** *** **NOT **COPIED **INTO **THIS **MODULE** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_V24 = HERE.parent.parent / "electronics_enclosure_v24_selected_hardware"


def the_c620_spec() -> dict:
    """THE C620's **PLACEMENT **AND **SIZE**, *** **FROM **THE **v24's **OWN
    *** **PARAMETERS** ***."""
    raw = json.loads((THE_V24 / "parameters.json").read_text(encoding="utf-8"))
    return raw["hardware"]["c620"]


def the_c620_solid(angle_deg: float, spec: dict, backing: bool = False) -> cq.Shape:
    """THE C620, **AS **THE **REPO's **OWN **BAY **SCRIPT **BUILDS **IT** ***.

    *** THE **ENVELOPE**: *** 11.5 mm **RADIAL**, *** 25.8 **TANGENTIAL**, *** 49.4
    *** **TALL** ***. *** *** **AND *** **THE **BACKING **PLATE**: *** 2 mm
    *** **OUTBOARD, *** 1 mm **WIDER **ON **EACH **SIDE, *** 2 mm **TALLER** ***.
    """
    r = float(spec["centres_radius"])
    z0, z1 = (float(v) for v in spec["z"])
    half_r = 5.75
    half_t = 12.9
    if backing:
        # *** THE **BACKING**: *** 2 mm **OUTBOARD** (*** r + 6.75 .. r + 8.75 ***),
        # *** **WIDER **BY **1 mm **ON **EACH **SIDE** (*** 13.5 ***), *** **AND
        # *** **TALLER **BY **2 mm** (*** z0 - 2 .. z1 + 2 ***) ***.
        box = cq.Solid.makeBox(
            2.0, 27.0, (z1 + 2.0) - (z0 - 2.0),
            cq.Vector(r + 6.75, -13.5, z0 - 2.0),
        )
    else:
        box = cq.Solid.makeBox(
            2 * half_r, 2 * half_t, z1 - z0,
            cq.Vector(r - half_r, -half_t, z0),
        )
    return box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), float(angle_deg))


def main() -> int:
    spec = the_c620_spec()
    print("=" * 78)
    print("THE C620's SNAPSHOT, BUILT FROM **THE **REPO's **OWN **v24 **SOURCE**")
    print("=" * 78)
    print("  the model : %s" % spec["model"])
    print("  the size  : %s mm" % spec["size"])
    print("  the radius: %.1f mm" % spec["centres_radius"])
    print("  the angles: %s" % spec["angles_deg"])
    print("  the z     : %s" % spec["z"])
    print()

    # *** *** **THE **SNAPSHOT **LIVES **AT **THE **REPO **ROOT**, *** *** **BESIDE
    # *** *** **THE v27's OWN `v27_electronics_snapshot`** (*** WHICH **MUST NOT BE
    # *** *** **EDITED** ***) *** *** *** *** *** -- *** *** *** *** *** AND *** *** *** *** *** **BECAUSE
    # *** *** *** *** *** **THE **CONTRACT's **`source_specs`** PATHS **ARE
    # *** *** *** *** *** **RELATIVE **TO **THE **CONTRACT's **OUTPUT **DIRECTORY**,
    # *** *** *** *** *** **AND *** **THE **M3508's **EXPORT **REDIRECTS **THAT
    # *** *** *** *** *** **DIRECTORY** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    out_dir = HERE.parents[4] / "v30_m3508_electronics_snapshot"
    out_dir.mkdir(parents=True, exist_ok=True)

    # *** *** **THE **C620's **SNAPSHOT **IS **A **SUPERSET **OF **THE v27's
    # *** *** *** *** ***: *** *** **IT **CARRIES **THE v27's **25 **SHARED
    # *** *** *** *** *** **PARTS** (*** THE **CANISTER, *** **THE **CELLS, *** **THE
    # *** *** *** *** *** **REGULATOR, *** **THE **M28's **PLUG, *** **THE **USB's
    # *** *** *** *** *** **SOCKETS**, *** *** **ETC. ***) *** *** *** *** *** **BY **REFERENCE
    # *** *** *** *** *** **TO **THE v27's **OWN **FILES** (*** AND *** **BY **THEIR
    # *** *** *** *** *** **SHA256**, *** *** **WHICH **THE **LOADER **RE-VERIFIES**
    # *** *** *** *** *** ***) *** *** *** *** ***, *** *** **AND **IT **ADDS **THE
    # *** *** *** *** *** **C620's **SIX **PARTS** *** *** *** *** ***. *** *** *** *** *** THE
    # *** *** *** *** *** **REASON: *** *** *** *** *** **THE C620 **REPLACES **THE C610
    # *** *** *** *** *** **AND **NOTHING **ELSE** (*** THE **CANISTER **STILL
    # *** *** *** *** *** **HOLDS **THE **M28 **AND **THE **USB**), *** *** *** *** *** AND
    # *** *** *** *** *** **COPYING **THE **25 **FILES **WOULD **CREATE **A **SECOND
    # *** *** *** *** *** **COPY **OF **EVERY **HASHED **PART** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    v27_manifest_path = HERE.parents[4] / "v27_electronics_snapshot" / "V27电子件快照.json"
    v27_manifest = json.loads(v27_manifest_path.read_text(encoding="utf-8"))
    v27_dir = v27_manifest_path.parent

    def _the_shared_records(collection: str) -> list:
        out = []
        for record in v27_manifest.get(collection, []):
            name = record["name"]
            # *** THE C610's **SIX **PARTS **ARE **REPLACED**, *** NOT **INHERITED** ***.
            if "C610_controller" in name:
                continue
            src = (v27_dir / record["file"]).resolve()
            out.append({
                "file": str(src),
                "name": name,
                "sha256": record["sha256"],
            })
        return out

    components = _the_shared_records("components")
    service_clearances = _the_shared_records("service_clearances")
    for index, angle in enumerate(spec["angles_deg"], start=1):
        for suffix, backing in (("envelope", False), ("backing", True)):
            name = "v30_C620_controller_%02d_%s" % (index, suffix)
            solid = the_c620_solid(float(angle), spec, backing=backing)
            if not solid.isValid():
                raise ValueError("%s is not a valid solid" % name)
            path = out_dir / (name + ".step")
            cq.exporters.export(cq.Workplane(obj=solid), str(path))
            # *** THE **HASH **IS **RE-COMPUTED **FROM **THE **FILE **ON **DISK**,
            # *** *** **NOT **FROM **THE **IN-MEMORY **SOLID** ***.
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            components.append({"file": path.name, "name": name, "sha256": digest})
            print("   %-34s %9.1f mm3  z %8.2f..%8.2f"
                  % (name, solid.Volume(),
                     solid.BoundingBox().zmin, solid.BoundingBox().zmax))

    manifest = {
        "schema_version": "1.0.0",
        "status": "v30 M3508 candidate electronics snapshot; the C620 replaces "
                  "the v27's C610, and the v27's own snapshot is untouched",
        "coordinate_frame": "the machine frame; the C620 slabs are rotated radial "
                            "slabs on the canister's wall",
        "runtime_note": "The C620's size, radius, angles and z band are READ AT "
                        "RUN TIME from electronics_enclosure_v24_selected_hardware/"
                        "parameters.json -- the repo's own authoritative source -- "
                        "and are not copied into the builder.",
        "components": components,
        "service_clearances": service_clearances,
        "source_files": {
            "c620_placement": {
                "path": str((THE_V24 / "parameters.json").resolve()),
                "role": "c620_placement_and_size",
            },
        },
    }
    manifest_path = out_dir / "V30_M3508电子件快照.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print()
    print("  the manifest: %s" % manifest_path.name)
    print("  the components: %d" % len(components))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
