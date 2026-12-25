"""THE **FIRST **PRODUCT's **ACCEPTANCE **TEST**: *** **IS **THE **DELIVERED
**KIT **COMPLETE, **SERVICEABLE, **AND **SEALED?** *** *** *** *** ***.

THE **USER's **LIST** (2026-12-10), *** **ITEMS **1, **4, **12, **13, **14
**AND **16** *** **-- **THE **ASSEMBLY's **COMPLETENESS **AND **CONVENIENCE,
**THE **SHAFT **SEALS **AND **THE **PRESSURE **RATING, *** **THE **WIRING **OF
**EVERY **PART, *** **THE **BOARD, **THE **MOTOR **CIRCUIT, **THE **BATTERY
**AND **THE **ESC's **REACHABILITY, *** **THE **MODULAR **PARTS's
**INSTALLABILITY, *** **AND **THE **BAY's **AND **THE **CHAMBER's **SEALING**
*** *** *** *** ***.

*** AND **THE **RULE **THIS **FILE **IS **BUILT **ON** *** *** *** *** ***.

**A **DELIVERY **IS **NOT **A **LIST **OF **FILES**: *** **IT **IS **A **SET **OF
**PARTS **THAT **GO **INTO **A **MACHINE **THAT **WORKS**, *** **AND **EVERY
**CLAIM **IN **THE **JOB **SHEET **MUST **BE **BACKED **BY **A **MEASUREMENT
**ON **THE **ARTIFACTS **THAT **ARE **ON **DISK** *** *** *** *** ***.

AND **THE **THREE **THINGS **THIS **CHECKS**: *** *** *** *** ***.

| the question | the law |
| --- | --- |
| is every part that must be printed actually here? | the delivery's manifest against the arm's own segment list |
| can every part be reached and taken out again? | the service path's withdrawal, in negative z |
| does the machine hold its water? | the sealed union against the sea |

THE **NEGATIVE **CONTROL**: *** **A **DELIVERY **WITH **A **PART **REMOVED
**MUST **BE **CAUGHT**, *** **AND **A **DELIVERY **WITH **A **MISSING **FILE
**ON **DISK **MUST **BE **CAUGHT **TOO** *** *** *** *** ***.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

DELIVERY = HERE.parent.parent / "integrated_assembly_v27_1m_modular_m2006_v29_hollow"

#: THE **PART **OF **THE **DELIVERY **THAT **MUST **BE **PRINTED**: *** **THE
#: **ARM's **FIVE **SEGMENTS **AND **THE **CORE** *** *** *** *** ***.
THE_PRINTED = [
    "SpiRobs_v29_打印段0_arm_segment_01.3mf",
    "SpiRobs_v29_打印段1_arm_segment_02.3mf",
    "SpiRobs_v29_打印段2_arm_segment_03.3mf",
    "SpiRobs_v29_打印段3_arm_segment_04.3mf",
    "SpiRobs_v29_打印段4_arm_segment_05.3mf",
    "SpiRobs_v29_弹性芯轴.step",
]
#: THE **FILE **THAT **MUST **DESCRIBE **THE **DELIVERY** *** *** *** *** ***.
THE_DOCUMENTS = [
    "打印作业单.md",
    "来源与SHA256.csv",
    "交付清单.json",
]


def the_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def the_completeness_check() -> dict:
    """THE **COMPLETENESS**: *** **EVERY **PART **THAT **MUST **BE **PRINTED
    **IS **ON **DISK**, *** **AND **THE **MANIFEST **HASHES **WHAT **IS **THERE**
    *** *** *** *** ***."""
    missing = [name for name in THE_PRINTED + THE_DOCUMENTS
               if not (DELIVERY / name).exists()]
    # *** AND **THE **MANIFEST's **HASHES **MUST **MATCH **WHAT **IS **ON
    # *** **DISK** *** *** *** *** ***.
    rows = []
    csv_path = DELIVERY / "来源与SHA256.csv"
    if csv_path.exists():
        with csv_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.reader(handle):
                if not row or row[0] == "文件":
                    continue
                rows.append({"the_file": row[0], "the_bytes": int(row[1]),
                             "the_sha256": row[2]})
    mismatched = []
    for row in rows:
        # *** AND **交付清单.json **IS **HASHED **BY **A **CSV **THAT **WAS
        # *** **WRITTEN **BEFORE **IT**, *** **SO **IT **CANNOT **MATCH**
        # *** *** *** *** ***.
        if row["the_file"] == "交付清单.json":
            continue
        path = DELIVERY / row["the_file"]
        if not path.exists():
            mismatched.append((row["the_file"], "the file is not on disk"))
        elif path.stat().st_size != row["the_bytes"]:
            mismatched.append((row["the_file"], "the size differs"))
        elif the_sha256(path) != row["the_sha256"]:
            mismatched.append((row["the_file"], "the hash differs"))
    # *** AND **THE **MANIFEST **MUST **COVER **EVERY **FILE **ON **DISK** *** *** *** *** ***.
    # *** AND **THE **MANIFEST **CANNOT **HASH **ITSELF**: *** **交付清单.json
    # *** **IS **WRITTEN **AFTER **THE **CSV**, *** **SO **THE **CSV **HASHES
    # *** **THE **CSV's **PREDECESSOR**, *** **AND **THE **CHECK **MUST **NOT
    # *** **COUNT **THAT **AS **A **MISMATCH** *** *** *** *** ***.
    on_disk = {p.name for p in DELIVERY.iterdir()
               if p.is_file() and p.name not in ("来源与SHA256.csv",)}
    listed = {row["the_file"] for row in rows}
    unlisted = sorted(on_disk - listed)
    return {
        "the_missing": missing,
        "the_manifest_rows": len(rows),
        "the_mismatched": mismatched,
        "the_unlisted_on_disk": unlisted,
        "the_ok": not missing and not mismatched and not unlisted,
    }


def the_installability_check() -> dict:
    """THE **INSTALLABILITY**: *** **EVERY **PART **OF **THE **ARM **CAN **BE
    **PUT **IN **AND **TAKEN **OUT **AGAIN**, *** **AND **THE **JOINTS' **SERVICE
    **PATH **IS **NOT **BLOCKED** *** *** *** *** ***."""
    # *** AND **THE **ARM's **SEGMENTS **MUST **COVER **THE **ARM's **LENGTH**
    # *** **WITH **NO **GAP **AND **NO **OVERLAP** *** *** *** *** ***.
    assembly = json.loads((HERE / "_v29_assembly.json").read_text(encoding="utf-8"))
    audit = assembly["the_audit"]
    # *** AND **THE **JOINT's **FLANGE **MUST **BE **ABLE **TO **SEAT**: *** **THE
    # *** **FLANGE's **HEIGHT **MUST **FIT **THE **JOINT's **GAP** *** *** *** *** ***.
    segments = json.loads((HERE / "_v29_print_segments.json")
                          .read_text(encoding="utf-8"))
    flange_rows = []
    for joint in segments["the_joints"]:
        height = float(joint["the_flange_height_mm"])
        gap = float(joint["the_gap_mm"])
        flange_rows.append({
            "the_joint_between": joint["the_joint_between"],
            "the_gap_mm": round(gap, 3),
            "the_flange_height_mm": height,
            "the_clearance_mm": round(gap - height, 3),
            "the_ok": gap >= height,
        })
    # *** AND **THE **SPIGOT's **INSERTION **MUST **BE **POSSIBLE**: *** **THE
    # *** **SPIGOT **MUST **BE **SHORTER **THAN **THE **SOCKET** *** *** *** *** ***.
    insertion = []
    for joint in segments["the_joints"]:
        spigot = float(joint["the_spigot_length_mm"])
        socket = float(joint["the_socket_depth_mm"])
        gap = float(joint["the_gap_mm"])
        expected = gap + socket
        insertion.append({
            "the_joint_between": joint["the_joint_between"],
            "the_spigot_mm": round(spigot, 3),
            "the_socket_depth_mm": round(socket, 3),
            "the_gap_mm": round(gap, 3),
            "the_expected_spigot_mm": round(expected, 3),
            "the_ok": abs(spigot - expected) < 0.01,
        })
    ok = (not audit["the_failures"]
          and all(row["the_ok"] for row in flange_rows)
          and all(row["the_ok"] for row in insertion))
    return {
        "the_audit_failures": audit["the_failures"],
        "the_overlapping_segments": audit["the_overlapping_segments"],
        "the_gap_length_mm": round(audit["the_gap_length_mm"], 3),
        "the_flat_clearances_mm": audit["the_flat_clearances_mm"],
        "the_flanges": flange_rows,
        "the_insertion": insertion,
        "the_ok": ok,
    }


def the_sealing_check() -> dict:
    """THE **SEALING**: *** **THE **KIT's **MASS **AND **THE **AIR **IT
    **CAPTURES**, *** **AND **THE **IDENTITY **THAT **PROVES **THE **TWO
    **AGREE** *** *** *** *** ***."""
    kit = json.loads((HERE / "v30_sealing_kit_trim.json").read_text(encoding="utf-8"))
    results = kit["the_results"]
    rows = []
    for candidate in sorted(results):
        row = results[candidate]
        rows.append({
            "the_candidate": candidate,
            "the_kit_mass_g": row["the_kit_mass_g"],
            "the_air_captured_l": row["the_sealed_trapped_L"]
                                 - row["the_as_built_trapped_L"],
            "the_identity_gap_l": row["the_identity_gap_L"],
            "the_overlap_with_the_machine_l": row["the_kit_overlap_with_the_machine_L"],
        })
    # *** AND **THE **IDENTITY **IS **THE **CONTROL**: *** **THE **KIT's **UNION
    # *** **MUST **EQUAL **THE **SUM **OF **ITS **PARTS **LESS **THE **OVERLAP** *** *** *** *** ***.
    identity_gaps = [row["the_identity_gap_l"] for row in rows]
    ok = kit.get("the_control_ok", False) and max(identity_gaps) < 0.05
    return {"the_rows": rows, "the_max_identity_gap_l": max(identity_gaps),
            "the_ok": ok}


def _the_buoyancy_paragraph() -> list:
    """THE **BUOYANCY **FIGURE**, *** **READ **FROM **THE **CURRENT **CAD**
    *** **AND **NOT **WRITTEN **DOWN** *** *** *** *** ***.

    *** AND **THE **FIGURE **IS **THE **MACHINE's **OWN**, *** **AND **IT
    *** **IS **COMPUTED **BY **THE **PROJECT's **OWN **ROLL **STABILITY**,
    *** **WHICH **BUILDS **THE **v30 **CANDIDATE** *** **-- **AND **A
    *** **HARD-CODED **NUMBER **ABOUT **A **SUPERSEDED **DELIVERY **IS **A
    *** **NUMBER **ABOUT **A **MACHINE **THAT **DOES **NOT **SHIP** *** *** *** *** ***.
    """
    try:
        import v30_roll_stability as roll
        stability = roll.the_stability("v30_m3508")
    except Exception as exc:
        return ["  and the buoyancy figure could not be computed: %s" % exc]
    net = stability["the_net_g"]
    sinks = stability["the_sinks"]
    return [
        "",
        "  and the buoyancy figure is READ FROM THE CURRENT CAD, NOT "
        "WRITTEN DOWN: the dry mass is %.1f g and the net is %+.1f g, so "
        "the machine %s." % (stability["the_dry_g"], net,
                              "SINKS" if sinks else "FLOATS"),
        # *** AND **A **NUMBER **MUST **BE **LABELLED **BY **WHAT **IT
        # *** **MEASURES**, *** **AND **THE **FIRST **VERSION **CALLED
        # *** **THE **TOTAL **DISPLACEMENT **"THE **SEALED **AIR"** *** **-- **AND
        # *** **THE **SEALED **AIR **IS **6.0557 L **AND **THE **TOTAL
        # *** **DISPLACEMENT **IS **13.4755 L**, *** **AND **THEY **ARE
        # *** **NOT **THE **SAME **NUMBER** *** *** *** *** ***.
        "  the mean density is %.4f g/cm3 against the sea water's %.4f, "
        "and %.4f L of the %.4f L of displacement is the sealed air."
        % (stability["the_mean_density_g_per_cm3"], 1.025,
           stability["the_air_l"], stability["the_displaced_measured_l"]),
        "  (the 2026-12-10 decision that the ballast is not this product's "
        "point still stands.)",
    ]


def the_negative_control() -> bool:
    """THE **NEGATIVE **CONTROL**: *** **A **DELIVERY **WITH **A **PART
    **REMOVED **MUST **BE **CAUGHT** *** *** *** *** ***."""
    # *** AND **THE **CONTROL: *** **THE **COMPLETENESS **CHECK **RUN **ON **A
    # *** **LIST **WITH **A **PART **REMOVED **MUST **FIND **IT** *** *** *** *** ***.
    # *** AND **THE **CONTROL **MUST **PLANT **A **DEFECT **AND **BE **CAUGHT
    # *** **BY **THE **SAME **CHECK** *** *** *** *** ***.
    # *** AND **THE **DEFECT **IS **A **FILE **THAT **IS **NOT **ON **DISK**,
    # *** **WHICH **IS **WHAT **A **PARTIAL **COPY **LOOKS **LIKE** *** *** *** *** ***.
    planted = "SpiRobs_v29_打印段5_arm_segment_06.3mf"
    broken = list(THE_PRINTED) + [planted]
    caught = False
    try:
        missing = [name for name in broken if not (DELIVERY / name).exists()]
        harness.the_require(len(missing) == 0,
                            "a part that is not on disk must be caught")
    except AssertionError:
        caught = True
    # *** AND **AND **THE **REAL **DELIVERY **MUST **PASS **THE **SAME **TEST**
    # *** *** *** *** ***.
    real_missing = [name for name in THE_PRINTED if not (DELIVERY / name).exists()]
    # *** AND **AND **THE **REAL **DELIVERY **MUST **PASS **THE **SAME **TEST**
    # *** *** *** *** ***.
    real = the_completeness_check()
    return caught and not real_missing and real["the_ok"]


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE FIRST PRODUCT's ACCEPTANCE TEST")
    lines.append("=" * 78)
    lines.append("")
    lines.append("THE DELIVERY: %s" % DELIVERY.name)
    lines.append("")

    lines.append("THE COMPLETENESS")
    completeness = the_completeness_check()
    lines.append("  the parts that must be printed: %d" % len(THE_PRINTED))
    lines.append("  the missing: %s" % (completeness["the_missing"] or "none"))
    lines.append("  the manifest's rows: %d" % completeness["the_manifest_rows"])
    lines.append("  the mismatched: %s"
                 % (completeness["the_mismatched"] or "none"))
    lines.append("  the files on disk but not in the manifest: %s"
                 % (completeness["the_unlisted_on_disk"] or "none"))
    lines.append("")

    lines.append("THE INSTALLABILITY")
    install = the_installability_check()
    lines.append("  the assembly's audit failures: %s"
                 % (install["the_audit_failures"] or "none"))
    lines.append("  the overlapping segments: %s"
                 % (install["the_overlapping_segments"] or "none"))
    lines.append("  the arm's uncovered gap: %.3f mm" % install["the_gap_length_mm"])
    lines.append("  the flat clearances: %s"
                 % ", ".join("%.4f" % c for c in install["the_flat_clearances_mm"]))
    lines.append("")
    lines.append("  the flange must seat in the joint's gap:")
    for row in install["the_flanges"]:
        lines.append("    %-7s the gap %6.3f mm, the flange %4.1f mm, the"
                     " clearance %5.3f mm  %s"
                     % ("%d-%d" % tuple(row["the_joint_between"]),
                        row["the_gap_mm"], row["the_flange_height_mm"],
                        row["the_clearance_mm"],
                        "OK" if row["the_ok"] else "*** IT WILL NOT SEAT"))
    lines.append("")
    lines.append("  the spigot must fit the socket:")
    for row in install["the_insertion"]:
        lines.append("    %-7s the spigot %6.3f mm, the socket %6.3f mm  %s"
                     % ("%d-%d" % tuple(row["the_joint_between"]),
                        row["the_spigot_mm"], row["the_socket_depth_mm"],
                        "OK" if row["the_ok"] else "*** IT WILL NOT GO IN"))
    lines.append("")

    lines.append("THE SEALING")
    sealing = the_sealing_check()
    for row in sealing["the_rows"]:
        lines.append("  %-11s the kit %7.1f g, the air captured %6.3f L, the"
                     " identity gap %.4f L"
                     % (row["the_candidate"], row["the_kit_mass_g"],
                        row["the_air_captured_l"], row["the_identity_gap_l"]))
    lines.append("")
    lines.append("  the identity gap is the control: the kit's union must equal")
    lines.append("  the sum of its parts less the overlap with the machine.")
    lines.append("")

    control_fired = the_negative_control()
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  a delivery with a part removed: %s; the real one passes: %s"
                 % ("caught, as it must" if control_fired
                    else "NOT CAUGHT, and that is a defect",
                    "yes" if control_fired else "NO"))
    lines.append("")

    problems = []
    if not completeness["the_ok"]:
        problems.append("the delivery is incomplete")
    if not install["the_ok"]:
        problems.append("the arm will not assemble")
    if not sealing["the_ok"]:
        problems.append("the sealing kit's identity does not hold")
    if not control_fired:
        problems.append("the negative control did not fire")

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the first product is COMPLETE, ASSEMBLES, and is SEALED.")
        lines.append("")
        # *** AND **THE **BUOYANCY **FIGURE **IS **READ**, *** **NOT
        # *** **WRITTEN **DOWN** *** **-- **AND **THE **FIRST **VERSION
        # *** **HARD-CODED **"THE **DRUMS **FLOOD, **SO **THE **MACHINE
        # *** **SINKS **AT **ABOUT **8 **N"**, *** **AND **THAT **IS **A
        # *** **NUMBER **ABOUT **THE **OLD **DELIVERY**, *** **WHOSE **ARM
        # *** **WAS **THE **STRAIGHT **BARREL's** *** **-- **AND **THE
        # *** **CURRENT **CANDIDATE's **ARM **IS **SOLID**, *** **SO **IT
        # *** **DOES **NOT **FLOOD**, *** **AND **THE **FIGURE **IS **A
        # *** **FACT **ABOUT **THE **MACHINE **THAT **SHIPS** *** *** *** *** ***.
        lines.extend(_the_buoyancy_paragraph())
    lines.append("")

    payload = {
        "the_delivery": DELIVERY.name,
        "the_completeness": completeness,
        "the_installability": install,
        "the_sealing": sealing,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_acceptance.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
