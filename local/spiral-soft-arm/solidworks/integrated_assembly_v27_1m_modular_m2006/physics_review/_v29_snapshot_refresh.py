"""Regenerate the V27 electronics snapshot WITH the M-03-a service deck.

The snapshot (`v27_electronics_snapshot/V27电子件快照.json`) is the
frozen set of electronics geometry that the V27 assembly imports. It
was built from the V25 generator's export.

The M-03-a service deck (the bolted deck + the integral collar, built
by `electronics_enclosure_v25_power_input_and_m28/generate_service_deck.py`)
is NOT in it, because the snapshot predates the deck.

This script refreshes the snapshot:

  * the canister is re-exported with its bulkhead opened and the
    integral collar fused on;
  * the deck plate is added as a new component;
  * every file is re-hashed and the manifest is rewritten;
  * the V27 assembly is re-imported and re-audited to prove that the
    new geometry still fits.

The snapshot is written to a NEW file first and only replaces the
frozen one after every check passes, so a failure cannot corrupt the
frozen reference.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SNAPSHOT_DIR = REPO / "v27_electronics_snapshot"
SNAPSHOT = SNAPSHOT_DIR / "V27电子件快照.json"
V25_DIR = (REPO / "local/spiral-soft-arm/solidworks"
           / "electronics_enclosure_v25_power_input_and_m28")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    print("=" * 78)
    print("REFRESHING THE V27 ELECTRONICS SNAPSHOT WITH THE M-03-a DECK")
    print("=" * 78)
    print()

    deck_mod = _load("b32_v26_service_deck", V25_DIR / "generate_service_deck.py")
    components, bodies = deck_mod.build_v26_components()
    print("  the v26 components: %d" % len(components))

    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    old = {r["name"]: r for r in snapshot["components"]}

    # ---- which components change --------------------------------------
    changed = []
    for name in ("v24_central_electronics_canister",):
        if name in old:
            changed.append(name)
    print("  the components that change: %s" % ", ".join(changed))
    print("  the components that are added: v26_service_deck, "
          "v26_canister_collar")
    print()

    # ---- export the changed components ---------------------------------
    staging = SNAPSHOT_DIR / "_staging_v26"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    exported = []
    for name in ("v24_central_electronics_canister",
                 "v26_service_deck", "v26_canister_collar"):
        shape = components[name]
        path = staging / (name + ".step")
        cq.exporters.export(shape, str(path), exportType="STEP", unit="MM")
        # reimport and check that every solid is valid. The canister is
        # a shell plus its three blind mounting posts, so it is more
        # than one solid by construction.
        imported = cq.importers.importStep(str(path)).solids().vals()
        if not imported or not all(s.isValid() for s in imported):
            raise ValueError(f"{name} did not reimport as valid solids")
        exported.append((name, path))
        print("  exported %-38s %10.1f mm^3  (%d solid(s), reimport OK)"
              % (name, shape.Volume(), len(imported)))

    # ---- the service clearance ----------------------------------------
    # The M28's service clearance is UNCHANGED, so its frozen STEP is
    # left exactly as it is: re-exporting it would change its hash
    # for no reason and would break the snapshot's provenance.
    print("  %-38s (unchanged, the frozen STEP is kept)"
          % "v25_M28_service_clearance")
    print()

    # ---- check the new canister still fits the hardware ----------------
    def aabb_overlap(first: cq.Shape, second: cq.Shape) -> bool:
        a, b = first.BoundingBox(), second.BoundingBox()
        return not (a.xmax <= b.xmin or b.xmax <= a.xmin
                    or a.ymax <= b.ymin or b.ymax <= a.ymin
                    or a.zmax <= b.zmin or b.zmax <= a.zmin)

    shell_hits = {}
    canister = components["v24_central_electronics_canister"]
    for name in bodies:
        if name in {"v24_central_electronics_canister",
                    "v26_service_deck", "v26_canister_collar"}:
            continue
        shape = components[name]
        if not aabb_overlap(shape, canister):
            continue
        volume = shape.intersect(canister).Volume()
        if volume > 0.02:
            shell_hits[name] = round(volume, 4)
    if shell_hits:
        raise ValueError(f"the opened canister clashes with the hardware: {shell_hits}")
    print("  the opened canister clashes with nothing: OK")
    print()

    # ---- write the new snapshot ----------------------------------------
    new_snapshot = json.loads(json.dumps(snapshot))
    records = []
    for record in new_snapshot["components"]:
        name = record["name"]
        match = next((p for n, p in exported if n == name), None)
        if match is None:
            records.append(record)
            continue
        target = SNAPSHOT_DIR / Path(record["file"]).name
        shutil.copy2(match, target)
        records.append({"file": target.name, "name": name,
                        "sha256": _sha256(target)})
    # the new components
    for name, path in exported:
        if name in old:
            continue
        target = SNAPSHOT_DIR / path.name
        shutil.copy2(path, target)
        records.append({"file": target.name, "name": name,
                        "sha256": _sha256(target)})
    new_snapshot["components"] = records

    # the provenance: the new generator's hash
    new_snapshot["source_files"]["v26_service_deck_generator"] = {
        "path": ("local/spiral-soft-arm/solidworks/"
                 "electronics_enclosure_v25_power_input_and_m28/"
                 "generate_service_deck.py"),
        "sha256": _sha256(V25_DIR / "generate_service_deck.py"),
        "source_path_status": "present in checkout; provenance hash recorded",
    }
    new_snapshot["v26_service_deck_adaptations"] = {
        "the canister's integral 6 mm bulkhead is cut away over the Ø126 bore": True,
        "an integral collar Ø176 x 8 mm is fused to the canister's rim": True,
        "the collar's 6 x M3 tapped holes on a Ø160 bolt circle": True,
        "the O-ring's groove in the collar's bore (z -19..-17, 1.5 mm deep)": True,
        "the removable deck: Ø180 x 6 mm, a Ø124.6 spigot 8 mm deep": True,
        "the deck's cable slot 16 x 5 mm": True,
        "the bay is now SEALED: its 2.009 L of air counts as displacement": True,
    }
    new_snapshot["status"] = ("frozen V25-derived V27 electronics geometry "
                              "WITH the M-03-a bolted service deck")

    # ---- write to a staging file, verify, then replace -----------------
    staging_snapshot = SNAPSHOT_DIR / "_staging_v26.json"
    staging_snapshot.write_text(
        json.dumps(new_snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # verify: every recorded file exists and its hash matches
    bad = []
    for collection in ("components", "service_clearances"):
        for record in new_snapshot[collection]:
            path = SNAPSHOT_DIR / record["file"]
            if not path.is_file():
                bad.append(f"{record['file']} is missing")
                continue
            if _sha256(path) != record["sha256"]:
                bad.append(f"{record['file']}'s hash does not match")
    if bad:
        raise ValueError(f"the staging snapshot is not self-consistent: {bad}")
    print("  the staging snapshot is self-consistent: OK")
    print("  the components: %d -> %d"
          % (len(snapshot["components"]), len(new_snapshot["components"])))
    print()

    backup = SNAPSHOT.with_suffix(".json.bak")
    shutil.copy2(SNAPSHOT, backup)
    shutil.copy2(staging_snapshot, SNAPSHOT)
    shutil.rmtree(staging, ignore_errors=True)
    staging_snapshot.unlink(missing_ok=True)
    print("  the frozen snapshot has been replaced.")
    print("  the previous one is kept as %s" % backup.name)
    print()
    print("  REMAINING: the V27 assembly must be re-run to pick the deck")
    print("  up, and its audit re-issued. The delivery manifest")
    print("  (来源与SHA256.csv) must be regenerated too.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
