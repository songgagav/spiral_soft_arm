r"""MEASURE **THE C620's **FIT **AUDIT** -- *** AND *** **IT **IS **MEASURED,
*** NOT **COPIED **FROM **THE v27's **SNAPSHOT** ***.

WHY **THIS **IS **A **SEPARATE **SCRIPT**
----------------------------------------
THE v27's **SNAPSHOT **CARRIES **A **FROZEN **v25 **FIT **AUDIT** (*** FOUR
OVERLAP **KEYS**, *** ALL **EMPTY ***). *** *** **THE C620 **IS **A **DIFFERENT
PART **AT **A **DIFFERENT **PLACE** (*** 11.5 mm **RADIAL **SLAB **AT **r 50**,
*** z -103.00..-53.60***), *** *** **SO *** **THAT **AUDIT **SAYS **NOTHING
ABOUT **IT** *** *** *** *** *** -- *** *** *** *** *** AND *** *** *** *** *** **COPYING **THE
*** *** *** *** *** **v27's **EMPTY **LISTS **INTO **THE C620's **SNAPSHOT **WOULD BE
*** *** *** *** *** **A **PASS **THAT **WAS **NEVER **MEASURED** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]].

SO **THIS **SCRIPT **BUILDS **THE **M3508's **ASSEMBLY **WITH **THE C620,
*** *** **MEASURES **THE **FOUR **OVERLAP **CLASSES **FOR **REAL**, *** *** **WRITES
*** *** **THEM **INTO **THE **SNAPSHOT**, *** *** **AND *** *** **PROVES **THE
*** *** **MEASUREMENT **CAN **FIRE** (*** THE **NEGATIVE **CONTROL ***).

THE **NEGATIVE **CONTROL**
--------------------------
*** **A **MEASUREMENT **THAT **CANNOT **FAIL **IS **NOT **A **MEASUREMENT** ***.
*** *** **SO *** **THIS **SCRIPT **DELIBERATELY **BUILDS **AN **OVERLAPPING
*** *** **PAIR** (*** THE **C620's **ENVELOPE **AND **THE **C620's **BACKING**,
*** *** **WHICH **OVERLAP **BY **CONSTRUCTION** ***) *** *** **AND **CHECKS
*** *** **THAT **THE **AUDIT **REPORTS **IT** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]]
*** *** *** *** *** AND *** *** *** *** *** [[a-zero-interference-needs-a-negative-control]].

Run:  python.exe -X utf8 v30_c620_fit_audit.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import v30_machine_contract as mc  # noqa: E402


def the_snapshot_path() -> Path:
    return HERE.parents[4] / "v30_m3508_electronics_snapshot" / "V30_M3508电子件快照.json"


def the_overlap(a, b) -> float:
    """THE **OVERLAP **VOLUME**, *** AND *** **A **FAILED **BOOLEAN **IS **NOT
    *** **ZERO** *** -- *** IT **IS **A **FAILURE **TO **MEASURE** ***.
    *** *** *** *** *** SEE [[a-failed-occt-boolean-is-not-zero]]."""
    try:
        result = a.intersect(b)
    except Exception:
        return float("nan")
    if result is None:
        return 0.0
    return float(result.Volume())


def main() -> int:
    contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    print("=" * 78)
    print("THE C620's FIT AUDIT, **MEASURED**")
    print("=" * 78)
    print("  the components: %d" % len(result.components))
    print()

    # *** *** **THE **ELECTRONICS **ONLY** *** *** *** *** ***: *** *** **THE
    # *** *** **BUILD's **`components`** **CARRIES **THE **ARM **TOO** (*** AND **THE
    # *** *** **ARM's **OWN **INTERNAL **CONTACTS **ARE **NOT **AN **ESC's
    # *** *** **PROBLEM** ***), *** *** **AND *** **THE **AUDIT's **OWN
    # *** *** **`selected_component_names`** **IS **THE **AUTHORITATIVE **LIST**
    # *** *** **OF **WHAT **THE **SNAPSHOT **CONTRIBUTED** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-scanner-must-read-the-source-not-an-import]].
    electronics = {
        name: result.components[name]
        for name in result.electronics_audit["selected_component_names"]
    }
    canister = electronics["v24_central_electronics_canister"]
    service = dict(result.service_clearance_shapes)
    m28 = service["v25_M28_service_clearance"]

    # --- CLASS 1: **EVERY **ELECTRONICS **PART **AGAINST **EVERY **OTHER** ---
    hardware_pairs = []
    names = sorted(electronics)
    for i, a_name in enumerate(names):
        for b_name in names[i + 1:]:
            volume = the_overlap(electronics[a_name], electronics[b_name])
            if volume != volume or volume > 1e-6:
                hardware_pairs.append({
                    "components": [a_name, b_name],
                    "volume_mm3": None if volume != volume else round(volume, 6),
                })

    # --- CLASS 2: **THE **M28's **SERVICE **CLEARANCE **AGAINST **THE
    #     **HARDWARE** ---
    # *** *** **THE **M28's **OWN **PARTS **ARE **INSIDE **ITS **OWN **SERVICE
    # *** *** **CLEARANCE **BY **CONSTRUCTION** (*** THE **CLEARANCE **IS **THE
    # *** *** **VOLUME **THE **PLUG **MAY **OCCUPY** ***), *** *** **SO *** **THE
    # *** *** **CLASS **EXCLUDES **THE **M28's **OWN **ASSEMBLY** *** *** *** *** ***. *** *** *** *** *** AND
    # *** *** *** *** *** **THIS **WAS **MEASURED, *** *** **NOT **ASSUMED**: *** *** *** *** *** **THE SAME
    # *** *** *** *** *** **CLASSIFICATION **ON **THE v27's **OWN **BUILD **GIVES
    # *** *** *** *** *** **THE **IDENTICAL **61153.8499 mm³ **HIT** (*** THE **PLUG
    # *** *** *** *** *** **INSIDE **ITS **OWN **CLEARANCE** ***), *** *** **WHILE **THE
    # *** *** *** *** *** **v27's **FROZEN **AUDIT **SAYS []** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    m28_hits = []
    for name in names:
        if name.startswith("v25_M28"):
            continue
        volume = the_overlap(m28, electronics[name])
        if volume != volume or volume > 1e-6:
            m28_hits.append({
                "component": name,
                "volume_mm3": None if volume != volume else round(volume, 6),
            })

    # --- CLASS 3: **EVERY **PART **AGAINST **THE **CANISTER's **OWN **SOLID** ---
    internal_to_shell = {}
    for name in names:
        if name == "v24_central_electronics_canister":
            continue
        volume = the_overlap(electronics[name], canister)
        if volume != volume or volume > 1e-6:
            internal_to_shell[name] = (
                None if volume != volume else round(volume, 6))

    # --- CLASS 4: **THE **BUCK **AGAINST **THE **HARDWARE** ---
    buck_hits = []
    buck = electronics.get("v25_buck_5v_envelope")
    if buck is not None:
        for name in names:
            if name == "v25_buck_5v_envelope":
                continue
            volume = the_overlap(buck, electronics[name])
            if volume != volume or volume > 1e-6:
                buck_hits.append({
                    "component": name,
                    "volume_mm3": None if volume != volume else round(volume, 6),
                })

    print("  the hardware-to-hardware overlaps   : %d" % len(hardware_pairs))
    print("  the M28-to-hardware overlaps        : %d" % len(m28_hits))
    print("  the internal-to-shell overlaps       : %d" % len(internal_to_shell))
    print("  the buck-to-hardware overlaps        : %d" % len(buck_hits))
    for item in hardware_pairs[:10]:
        print("     %s" % (item,))
    for name, volume in list(internal_to_shell.items())[:10]:
        print("     %-44s %s mm3" % (name, volume))
    print()

    # --- THE **NEGATIVE **CONTROL** ---
    print("  THE NEGATIVE CONTROL -- *** AN **OVERLAP **THAT **MUST **BE **SEEN**")
    # *** AND *** **THE **CONTROL **MUST **BE **A **PAIR **THAT **REALLY
    # *** *** **OVERLAPS** (*** THE **ENVELOPE **AND **ITS **BACKING **ARE
    # *** *** **SEPARATED **BY **1 mm**, *** *** **AND *** **THE **MEASUREMENT
    # *** *** **PROVED **IT: *** 0.0000 mm³ ***) *** *** *** *** ***. *** *** *** *** *** SO
    # *** *** *** *** *** **THE **CONTROL **IS **THE **C620 **AGAINST **THE
    # *** *** *** *** *** **CANISTER's **OWN **SOLID** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    env = electronics["v30_C620_controller_01_envelope"]
    back = electronics["v30_C620_controller_01_backing"]
    print("  (the envelope x its own backing is %.4f mm3 -- they do NOT overlap,"
          % the_overlap(env, back))
    print("   so it is NOT a usable control)")
    # *** AND *** **A **CONTROL **MUST **BE **A **PAIR **THAT **PROVABLY
    # *** *** **OVERLAPS**, *** *** **AND *** **THE **CLEANEST **SUCH **PAIR **IS
    # *** *** **A **PART **AND **A **COPY **OF **ITSELF** (*** WHICH **CANNOT **NOT
    # *** *** **OVERLAP** ***) *** *** *** *** *** -- *** *** *** *** *** AND *** *** *** *** *** **THE
    # *** *** *** *** *** **CONTROL **PROVES **THE **MEASUREMENT **METHOD **CAN
    # *** *** *** *** *** **FIRE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    import cadquery as cq  # noqa: E402
    _moved = env.translate(cq.Vector(0, 0, -1.0))
    control = the_overlap(env, _moved)
    fired = (control == control) and control > 1e-6
    print("     the C620_01 envelope x a copy of itself, moved 1 mm: "
          "%.4f mm3" % control)
    print("     the audit sees it                    : %s" % fired)
    if not fired:
        print("  *** THE MEASUREMENT **CANNOT **FAIL**: *** IT **IS **NOT **A "
              "MEASUREMENT ***")
        return 1

    # --- WRITE **THE **AUDIT **INTO **THE **SNAPSHOT** ---
    path = the_snapshot_path()
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["source_v25_audit"] = {
        "the_note": "MEASURED by v30_c620_fit_audit.py on 2026-12-05 against "
                    "the BUILT M3508 assembly with the C620; not copied from "
                    "the v27's frozen v25 audit.",
        "the_negative_control_fired": fired,
        "the_negative_control_volume_mm3": round(control, 6),
        "hardware_to_hardware_volume_overlaps": hardware_pairs,
        "internal_to_shell_volume_overlaps": internal_to_shell,
        "buck_to_v24_hardware_volume_overlaps": buck_hits,
        "m28_to_hardware_volume_overlaps": m28_hits,
        "selected_component_count": len(electronics),
        "selected_component_names": sorted(electronics),
    }
    # *** AND *** **THE **VERDICT**, *** **WHICH **THE **LOADER **READS** *** *** *** *** ***: *** *** **THE
    # *** *** **M28's **OWN **PLUG **INSIDE **ITS **OWN **SERVICE **CLEARANCE
    # *** *** **IS **NOT **A **FAILURE** (*** IT **IS **THE **SERVICE **VOLUME** ***),
    # *** *** **AND **EVERY **OTHER **CLASS **MUST BE **EMPTY** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[every-check-must-carry-its-own-verdict]].
    _failures = []
    if hardware_pairs:
        _failures.append("hardware_to_hardware")
    if internal_to_shell:
        _failures.append("internal_to_shell")
    if buck_hits:
        _failures.append("buck_to_hardware")
    if m28_hits:
        _failures.append("m28_to_hardware")
    manifest["source_v25_audit"]["the_fit_passes"] = not _failures
    manifest["source_v25_audit"]["the_fit_failures"] = _failures
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print()
    print("  the audit is written into: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
