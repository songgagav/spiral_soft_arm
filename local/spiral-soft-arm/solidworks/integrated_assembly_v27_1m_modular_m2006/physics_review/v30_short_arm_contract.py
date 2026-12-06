r"""*** (2026-12-06) *** **THE **M2006 **SHORT **ARM's **CONTRACT** *** -- *** AND
*** **IT **IS **AN **OVERLAY**, *** **NOT **AN **EDIT** ***.

WHY **THIS **MODULE **EXISTS**
------------------------------
THE USER's REQUIREMENT (*** 2026-12-05 ***) *** IS ***** : *** "需要可更换的机械臂体和电机模块化
设计，M2006电机用于较短机械臂，M3508电机用于较长机械臂" *** *** *** *** ***. *** *** *** *** *** AND
*** **THIS **MODULE **IS **THE **SHORT **ARM's **HALF **OF **THAT** *** *** *** *** *** -- *** THE
*** **M3508's **HALF **IS `v30_machine_contract.py`** *** *** *** *** ***.

*** *** *** *** *** AND *** **THE **SHORT **ARM **IS **NOT **A **TRUNCATED **LONG
*** *** *** *** *** **ARM** *** *** *** *** *** -- *** **IT **IS **A **SECOND **INSTANCE **OF
*** *** *** *** *** **THE **PAPER's **SPIRAL** *** *** *** *** ***, *** **AT **THE **SAME
*** *** *** *** *** **JOINT **ANGLE (*** 30.9185 deg, *** MEASURED **OFF **THE v27's **OWN
*** *** *** *** *** **SPIRAL***), *** **THE **SAME **ROOT **AND **TIP **WIDTHs** *** *** *** *** ***, *** **AND
*** *** *** *** *** **A **DIFFERENT **UNIT **COUNT** *** *** *** *** *** -- *** **AND **THAT **IS
*** *** *** *** *** **WHY **ITS **LENGTH **IS **543.9 mm AND **NOT **516.0 mm** *** *** *** *** *** (*** THE
*** *** *** *** *** **516 **IS **WHAT **A **30-UNIT **ARM **OF **THE **v27's **OWN **SPIRAL
*** *** *** *** *** **WOULD **BE, *** **AND **THAT **IS **A **DIFFERENT **SPIRAL** ***) *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-cell-law-is-the-law-that-fits-the-author]] *** *** *** *** ***.

*** *** *** *** *** AND *** **THE **UNIT **COUNT **AND **THE **LENGTH **ARE **NOT
*** *** *** *** *** **TYPED **IN** *** *** *** *** *** -- *** **THEY **ARE **THE **PAPER's
*** *** *** *** *** **OWN **LAW**, *** **SOLVED **WITH **THE **REPO's **OWN
*** *** *** *** *** **`derive_paper_spiral`** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.

THE **PRINT **SEGMENTATION**
----------------------------
*** *** *** *** *** AND *** **THE **SEGMENTATION **IS **A **SEARCH**, *** **NOT **A
*** *** *** *** *** **CHOICE** *** *** *** *** *** -- *** **AND **IT **MUST **BE **RUN **ON **THE
*** *** *** *** *** **SHORT **ARM's **OWN **SPIRAL**, *** **BECAUSE **THE **TIP's
*** *** *** *** *** **INTEGRITY **IS **A **FUNCTION **OF **THE **ARM** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[v30-x1c-segmentation]] *** *** *** *** ***.

Run:  python.exe -X utf8 v30_short_arm_contract.py
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import spiral_parameters as sp  # noqa: E402
import v30_arm_configurations as cfg  # noqa: E402
import v30_x1c_segmentation as seg  # noqa: E402


#: *** (2026-12-06) *** **THE **SHORT **ARM's **UNIT **COUNT** *** *** *** *** *** -- *** AND **IT **IS
#: *** **A **NUMBER **BECAUSE **THE **MOTOR's **DOMAIN **AND **THE **PRINT **SEGMENT's
#: *** **COUNT **BOTH **DEPEND **ON **IT** *** *** *** *** ***, *** **AND **IT **IS **THE
#: *** **POINT **WHERE **THE **M2006 **STOPS **BEING **THE **RIGHT **CHOICE** *** *** *** *** ***.
#: *** *** *** *** *** AND *** **AT **30 **UNITS** (*** 543.9 mm***), *** **THE **ARM **NEEDS
#: *** **THREE **PRINT **SEGMENTS** *** *** *** *** *** -- *** **ONE **MORE **JOINT **THAN **THE
#: *** **28-UNIT **ARM**, *** **WHICH **IS **THE **LONGEST **ARM **THAT **FITS **TWO
#: *** *** *** *** *** **SEGMENTS** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-segment-count-is-the-lever]] *** *** *** *** ***.
THE_SHORT_ARM_UNITS = 30

#: *** **THE **SHORT **ARM's **CANDIDATE **ID** *** *** *** *** *** -- *** **AND **IT **MUST
#: *** **SAY **WHICH **MOTOR**, *** **BECAUSE **A **STAMP **THAT **DISAGREES **WITH **THE
#: *** **GEOMETRY **IS **WORSE **THAN **NO **STAMP** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]] *** *** *** *** ***.
THE_SHORT_ARM_ID = "V30-SHORT-M2006"


def the_short_arm_overlay(base=None):
    """THE **SHORT **ARM's **OVERLAY** *** *** *** *** *** -- *** **THE **v27's **CONTRACT
    *** *** *** *** *** **WITH **A **SECOND **PAPER **INSTANCE **AND **THE **v27's **OWN
    *** *** *** *** *** **MOTOR** *** *** *** *** ***.

    *** *** *** *** *** AND *** **IT **DOES **NOT **TOUCH **THE v27's **CONTRACT** *** *** *** *** ***.
    """
    if base is None:
        base = mct.load_contract()
    raw = copy.deepcopy(mct.the_motor_neutral(
        json.loads((mct.PARAMETERS_PATH).read_text(encoding="utf-8"))))

    joint_angle = cfg.the_v27_joint_angle_deg(base)
    length = cfg.the_length_for(
        THE_SHORT_ARM_UNITS, joint_angle,
        float(base.arm.tip_diameter_mm), float(base.arm.root_diameter_mm))

    raw["arm"]["the_paper_instance"] = "a_second_instance"
    raw["arm"]["unit_count"] = THE_SHORT_ARM_UNITS
    raw["arm"]["nominal_length_mm"] = length
    raw["candidate_id"] = THE_SHORT_ARM_ID
    # *** (2026-12-06) *** AND **THE **DELIVERY **SUFFIX **IS **DECLARED **HERE** *** *** *** *** ***.
    # *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    raw["output_directory_suffix"] = "_short"
    raw["release_status"] = (
        "v30 short-arm candidate: the M2006 drive with a %d-unit spiral at "
        "%.4f deg per joint; the segmentation is searched for the printer's "
        "bed" % (THE_SHORT_ARM_UNITS, joint_angle))

    # *** *** *** *** *** AND *** **THE **SEGMENTATION **IS **SEARCHED **HERE** *** *** *** *** *** --
    # *** *** *** *** *** **NOT **READ **FROM **A **FILE** *** *** *** *** *** -- *** **BECAUSE **A
    # *** *** *** *** *** **CROSS-VALIDATION **THAT **READS **A **FILE **IS **STALE
    # *** *** *** *** *** **BY **DESIGN** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.
    trial = mct.load_contract(mct.PARAMETERS_PATH, overlay=raw)
    search = seg.the_search(trial, verbose=False)
    chosen = None
    for row in search["the_results"]:
        if row.get("the_best"):
            chosen = row
            break
    if chosen is None:
        raise ValueError(
            "the X1C segmentation search found no solution for the short arm")
    raw["arm"]["segment_count"] = int(chosen["the_segment_count"])
    raw["arm"]["split_unit_indices"] = tuple(
        int(b["the_unit"]) for b in chosen["the_boundaries"])
    raw["arm"]["split_unit_offsets_mm"] = tuple(
        float(b["the_offset_mm"]) for b in chosen["the_boundaries"])
    raw["arm"]["max_segment_height_mm"] = float(search["the_bed_z_mm"])
    return raw


def main() -> int:
    base = mct.load_contract()
    overlay = the_short_arm_overlay(base)
    contract = mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)
    print("=" * 88)
    print("THE M2006 SHORT ARM's CONTRACT")
    print("=" * 88)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the paper instance: %s" % contract.arm.the_paper_instance)
    print("  the units: %d   the length: %.3f mm"
          % (contract.arm.unit_count, contract.arm.nominal_length_mm))
    print("  the motor: %s" % contract.drive.motor_model)
    print()
    print("  *** AND **THE **SHORT **ARM **KEEPS **THE **v27's **MOTOR **AND **THE v27's **ESC** ***")
    print("      -- *** SO **IT **IS **A **REAL **M2006 **MACHINE**, *** **NOT **A")
    print("          **M3508 **WITH **A **SHORTER **ARM** ***")
    print("      the motor's own numbers, from the v27's contract:")
    for key in ("motor_total_length_mm", "motor_output_projection_mm",
                "motor_output_shaft_diameter_mm", "motor_crosshole_diameter_mm",
                "motor_crosshole_center_from_tip_mm"):
        print("        drive.%-40s %s" % (key, getattr(contract.drive, key)))
    print("      and the ESC comes from the v27's OWN electronics snapshot:")
    print("        the snapshot: %s"
          % contract.source_specs["electronics_snapshot_manifest"]["path"])
    print("        (the C610 -- and the overlay does NOT repoint it, so the")
    print("         short arm inherits the v27's ESC unchanged)")
    print()
    print("  *** AND **THE **SHORT **ARM **INHERITS **THE v27's **CHAMBER **AND **COVER UNTOUCHED** ***")
    print("      -- *** BECAUSE **THE M2006 **FITS **THE v27's **CHAMBER** *** (*** 2.04 mm")
    print("          **OF **CLEARANCE***), *** **AND **THE v27's **COVER **IS **THE **ONE **THAT")
    print("          **FITS **THE **X1C** *** *** *** *** ***.")
    print("      the chamber's inner radius: %.1f mm"
          % float(contract.integration["chamber_inner_radius_mm"]))
    print("      the cover's outer circumradius: %.1f mm"
          % float(contract.integration["root_cover"]["outer_circumradius_mm"]))
    print()

    # ---------- THE **SHORT **ARM's **OWN **SEGMENTATION** ---------- *** *** *** *** ***
    # *** *** *** *** *** AND *** **THE **SEARCH **RUNS **ON **THE **SHORT **ARM's **OWN
    # *** *** *** *** *** **SPIRAL** *** *** *** *** *** -- *** **BECAUSE **THE **TIP's
    # *** *** *** *** *** **INTEGRITY **IS **A **FUNCTION **OF **THE **ARM** *** *** *** *** ***.
    print("  THE SHORT ARM's OWN PRINT SEGMENTATION (searched, not typed in):")
    search = seg.the_search(contract, verbose=True)
    chosen = None
    for row in search["the_results"]:
        if row.get("the_best"):
            chosen = row
            break
    if chosen is None:
        print("  *** NO SEGMENTATION FITS THE X1C FOR THE SHORT ARM ***")
        return 1
    print()
    print("     the chosen: %d segments, the tallest %.3f mm (the bed %.1f mm)"
          % (chosen["the_segment_count"], chosen["the_tallest_mm"],
             search["the_bed_z_mm"]))
    print("     the boundaries: %s"
          % ", ".join("unit %d @ %+.1f -> z %.3f"
                      % (b["the_unit"], b["the_offset_mm"], b["the_z_mm"])
                      for b in chosen["the_boundaries"]))
    print("     the built heights: %s"
          % ", ".join("%.3f" % h for h in chosen["the_heights_mm"]))
    print()

    # *** *** *** *** *** AND *** **THE **CONTRACT **MUST **AGREE **WITH **THE
    # *** *** *** *** *** **SEARCH** *** *** *** *** *** -- *** **BECAUSE **THE
    # *** *** *** *** *** **OVERLAY **CARRIES **THE **SEGMENTATION** *** *** *** *** ***, *** **AND
    # *** *** *** *** *** **A **CONTRACT **THAT **DISAGREES **WITH **ITS **OWN **SEARCH
    # *** *** *** *** *** **IS **A **STAMP **THAT **LIES** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-stamp-must-carry-the-same-numbers-the-geometry-uses]] *** *** *** *** ***.
    if int(contract.arm.segment_count) != chosen["the_segment_count"]:
        raise ValueError(
            "the overlay's segment count %d is not the searched %d"
            % (contract.arm.segment_count, chosen["the_segment_count"]))
    if tuple(contract.arm.split_unit_indices) != tuple(
            b["the_unit"] for b in chosen["the_boundaries"]):
        raise ValueError("the overlay's split is not the searched one")
    print("     the contract carries the same segmentation: %d segments, the "
          "split %s" % (contract.arm.segment_count,
                        ", ".join(str(i)
                                  for i in contract.arm.split_unit_indices)))
    print()

    out = {
        "the_note": "COMPUTED by v30_short_arm_contract.py: the short arm is a "
                    "SECOND INSTANCE of the paper's spiral at the v27's own "
                    "measured joint angle, and its segmentation is SEARCHED "
                    "on its own solid -- the tip's integrity is a function of "
                    "the arm, not of the long arm.",
        "the_candidate_id": THE_SHORT_ARM_ID,
        "the_unit_count": int(contract.arm.unit_count),
        "the_length_mm": round(float(contract.arm.nominal_length_mm), 4),
        "the_joint_angle_deg": round(
            cfg.the_v27_joint_angle_deg(base), 6),
        "the_motor": contract.drive.motor_model,
        "the_segment_count": int(contract.arm.segment_count),
        "the_split_unit_indices": list(contract.arm.split_unit_indices),
        "the_split_unit_offsets_mm": list(contract.arm.split_unit_offsets_mm),
        "the_built_heights_mm": chosen["the_heights_mm"],
        "the_tallest_mm": chosen["the_tallest_mm"],
        "the_bed_z_mm": search["the_bed_z_mm"],
        "the_tip_integrity_sound_boundaries": sum(
            1 for row in search["the_grid"] if row["the_ok"]),
        "the_tip_integrity_measured_boundaries": len(search["the_grid"]),
        "the_inherits_the_v27s_chamber_and_cover": True,
    }
    path = HERE / "v30_short_arm_contract.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
