r"""*** (2026-12-06) *** **THE **COVER's **PRINT-BED **CHECK** *** -- *** AND **IT
*** **MEASURES **THE **BUILT **SOLIDS**, *** *** **NOT **THE **CONTRACT** ***.

THE **PROBLEM**
--------------
*** **THE **COVER **IS **SIX **HEXAGONAL **SIDES**, *** *** **AND **EACH **SIDE
*** **IS **TWO **PRINTED **PANELS** (*** AN **UPPER **PLATE **AND **A **LOWER
*** **SERVICE **PLATE***), *** *** **AND **THE **COVER's **OWN **AUDIT
*** **REPORTS **THE **ASSEMBLED **ENVELOPE** *** *** *** **AS
*** `actual_panel_assembly_bounds_mm` *** *** *** *** *** -- *** AND **THAT
*** **NUMBER **IS **THE **COMPOUND **OF **TWELVE **PANELS**, *** *** **AND **THE
*** **COMPOUND **IS **NEVER **PRINTED** *** *** *** *** ***.

*** *** *** **SO **THE **QUESTION **THIS **SCRIPT **ANSWERS **IS **THE **ONE
*** **THAT **MATTERS**: *** *** **DOES **EACH **PANEL **-- **EACH **PIECE **THE
*** **USER **ACTUALLY **PUTS **ON **THE **BED** *** *** *** *** *** -- **FIT
*** **THE **Bambu **X1C's **256 mm **BED** *** *** *** *** ***?

THE **MEASUREMENT**
------------------
*** **EVERY **PANEL **IS **MEASURED **IN **ITS **OWN **FRAME**: *** *** **THE
*** **TANGENTIAL **EXTENT (*** ALONG **THE **HEXAGON's **SIDE***), *** *** **THE
*** **RADIAL **EXTENT (*** THROUGH **THE **FACE***), *** *** **AND **THE **AXIAL
*** **EXTENT (*** ALONG **Z ***) *** *** *** *** ***. *** *** AND **THE
*** **ENVELOPE **THAT **IS **CHECKED **AGAINST **THE **BED** **IS **THE **ONE
*** **THE **DESIGN **USES**: *** *** **THE **PANEL **LAID **FLAT**, *** *** **SO
*** **ITS **FOOTPRINT **IS **THE **TANGENTIAL **BY **THE **AXIAL **EXTENT** *** *** *** *** ***.

*** *** AND **THE **SCRIPT **ALSO **SEARCHES **THE **SIX **AXIS
*** **PERMUTATIONS**, *** *** **SO **A **PANEL **THAT **COULD **BE **RE-ORIENTED
*** **TO **FIT **IS **REPORTED **AS **SUCH** *** *** *** *** *** -- *** AND **THE
*** **BED's **USABLE **ENVELOPE **IS **THE **BED **MINUS **AN **INSET**, *** ***
*** **BECAUSE **THE **SQUIRTER, **THE **BRIM **AND **THE **PRINT **HEAD's
*** **HOME **POSITION **ALL **LIVE **INSIDE **IT** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** AND
*** **SO **THIS **SCRIPT **PROVES **THAT **THE **BED **LAW **CAN **FIRE** *** *** *** *** ***:
*** **IT **MEASURES **THE **COVER's **OWN **ASSEMBLED **COMPOUND** (*** WHICH
*** **IS **332 x 287.52 x 300 mm **AND **SO **DOES **NOT **FIT**) *** *** *** *** *** AND
*** **IT **CHECKS **THAT **THE **SAME **LAW **REJECTS **IT** *** *** *** *** ***. *** *** AND
*** **IT **ALSO **MEASURES **A **PANEL **WITH **AN **INFLATED **BED** (*** A **BED
*** **OF **64 mm**) *** *** *** *** *** -- *** **AND **THE **SAME **LAW **MUST
*** **REJECT **THAT **TOO** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_cover_bed_check.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
sys.path.insert(0, str(V27))
sys.path.insert(0, str(HERE))

import model_contract as mct  # noqa: E402
import root_cover as rct  # noqa: E402
import v30_check as ck  # noqa: E402
import cadquery as cq  # noqa: E402


#: *** THE **PANEL's **FACE **NORMAL **BY **ITS **INDEX** *** *** *** *** *** -- *** AND
#: *** **IT **IS **READ **FROM **THE **COVER's **OWN **LAYOUT **CONSTANT**, *** *** **NOT
#: *** **TYPED **INTO **A **SECOND **LIST** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_FACE_NORMALS_DEG = rct.THE_FACE_NORMALS_DEG


def the_panel_normal_deg(panel_name: str) -> float:
    """THE **PANEL's **FACE **NORMAL**, deg *** *** *** *** *** -- *** **AND **IT **IS
    *** **DERIVED **FROM **THE **NAME** *** *** *** *** ***."""
    index = int(panel_name.rsplit("_", 1)[1])
    if not 1 <= index <= len(THE_FACE_NORMALS_DEG):
        raise ValueError("the panel's index is outside the hexagon: %s" % panel_name)
    return THE_FACE_NORMALS_DEG[index - 1]


def the_candidates():
    """EVERY **CANDIDATE **THE **COVER **IS **BUILT **FOR** *** *** *** *** ***.

    *** AND **THE **v27 **IS **THE **BASE**, *** *** **AND **THE **M3508's
    *** **OVERLAY **GROWS **THE **COVER** (*** ITS **CHAMBER **IS **WIDER**),
    *** *** **AND **THE **SHORT **ARM **KEEPS **THE **v27's **COVER** *** *** *** *** ***.
    """
    yield ("v27", mct.load_contract())
    from v30_machine_contract import the_v30_machine_contract
    yield ("v30_m3508", mct.load_contract(overlay=the_v30_machine_contract()))
    from v30_short_arm_contract import the_short_arm_overlay
    yield ("v30_short_arm", mct.load_contract(overlay=the_short_arm_overlay()))


def the_panel_rows(result, bed_mm):
    """EVERY **PANEL's **MEASURED **ROW** *** *** *** *** *** -- *** AND **EVERY
    *** **NUMBER **IN **IT **IS **MEASURED **ON **THE **BUILT **SOLID** *** *** *** *** ***."""
    rows = []
    for name in result.panel_names:
        shape = result.components[name]
        normal_deg = the_panel_normal_deg(name)
        envelope = rct.the_panel_print_envelope_mm(shape, normal_deg, bed_mm)
        box = shape.BoundingBox()
        rows.append({
            "the_name": name,
            "the_face_normal_deg": normal_deg,
            "the_own_extents_mm": [
                round(value, 3) for value in envelope["the_own_extents_mm"]],
            "the_tangential_mm": round(envelope["the_tangential_mm"], 3),
            "the_radial_mm": round(envelope["the_radial_mm"], 3),
            "the_axial_mm": round(envelope["the_axial_mm"], 3),
            "the_assembly_bbox_mm": [
                round(box.xlen, 3), round(box.ylen, 3), round(box.zlen, 3)],
            "the_flat_on_bed_envelope_mm": [
                round(value, 3) for value in envelope["the_flat_on_bed_envelope_mm"]],
            "the_flat_on_bed_fits": bool(envelope["the_flat_on_bed_fits"]),
            "the_fits_in_some_posture": bool(envelope["the_fits"]),
            "the_solids": len(shape.Solids()),
        })
    return rows


def the_guard_rows(result, bed_mm):
    """THE **ROOT **GUARD's **ROW** *** *** *** *** *** -- *** AND **IT **IS **A
    *** **PRINTED **PIECE **TOO** *** *** *** *** ***."""
    shape = result.components[result.root_guard_name]
    box = shape.BoundingBox()
    usable = rct.the_usable_bed_mm(bed_mm)
    return {
        "the_name": result.root_guard_name,
        "the_assembly_bbox_mm": [
            round(box.xlen, 3), round(box.ylen, 3), round(box.zlen, 3)],
        "the_fits": bool(
            box.xlen <= usable[0] and box.ylen <= usable[1] and box.zlen <= usable[2]),
    }


def main() -> int:
    entries: list[dict] = []
    candidates: dict[str, dict] = {}

    for label, contract in the_candidates():
        bed_mm = rct.the_print_bed_mm(contract)
        usable = rct.the_usable_bed_mm(bed_mm)
        result = rct.build_root_cover(contract)
        rows = the_panel_rows(result, bed_mm)
        guard = the_guard_rows(result, bed_mm)
        candidates[label] = {
            "the_bed_mm": [round(value, 3) for value in bed_mm],
            "the_usable_bed_mm": [round(value, 3) for value in usable],
            "the_cover_outer_circumradius_mm": float(
                contract.integration["root_cover"]["outer_circumradius_mm"]),
            "the_panel_count": len(rows),
            "the_panels": rows,
            "the_root_guard": guard,
        }

        # *** *** **THE **PANEL **CHECK**, *** **ONE **ENTRY **PER **PANEL** *** *** *** *** *** --
        # *** **AND **IT **IS **THE **LAW **THE **BED **IS **THE **AUTHORITY **FOR** *** *** *** *** ***.
        for row in rows:
            entries.append(ck.the_measured(
                "the %s fits the bed, laid flat" % row["the_name"],
                "the flat-on-bed envelope is within the usable bed %s"
                % (["%.1f" % value for value in usable],),
                "%.2f x %.2f x %.2f mm"
                % tuple(row["the_flat_on_bed_envelope_mm"]),
                max(usable),
                "le",
            ))

        # *** AND **THE **ROOT **GUARD **IS **A **PRINTED **PIECE** *** *** *** *** *** -- *** AND
        # *** **IT **MUST **FIT **TOO** *** *** *** *** ***.
        entries.append(ck.the_measured(
            "the root guard fits the bed",
            "the assembly bbox is within the usable bed %s"
            % (["%.1f" % value for value in usable],),
            "%.2f x %.2f x %.2f mm"
            % tuple(guard["the_assembly_bbox_mm"]),
            max(usable),
            "le",
        ))

        # *** AND **THE **COVER **MUST **STILL **CLOSE **OVER **THE **CHAMBER** *** *** *** *** *** --
        # *** **AND **THE **CHAMBER **IS **A **CONTRACT **FACT**, *** *** **SO **THE **COVER's
        # *** **APOTHEM **MUST **STAY **OUTSIDE **THE **CHAMBER's **OUTER **RADIUS** *** *** *** *** ***.
        cover_apothem = float(
            contract.integration["root_cover"]["outer_circumradius_mm"]
        ) * math.cos(math.radians(30.0))
        chamber_outer = float(
            contract.integration["chamber_outer_radius_mm"])
        entries.append(ck.the_measured(
            "the %s cover still clears the chamber" % label,
            "the cover's apothem %.2f mm is outside the chamber's outer radius "
            "%.2f mm" % (cover_apothem, chamber_outer),
            "%.3f" % (cover_apothem - chamber_outer),
            0.0,
            "gt",
        ))

    # ---------- THE NEGATIVE CONTROL ----------
    # *** *** **THE **BED **LAW **MUST **BE **ABLE **TO **FIRE** *** *** *** *** *** -- *** AND
    # *** **THE **COVER's **OWN **ASSEMBLED **COMPOUND **IS **THE **CASE **THAT **PROVES
    # *** **IT**: *** **IT **IS **332 x 287.52 x 300 mm**, *** *** **AND **SO **IT **DOES
    # *** **NOT **FIT** *** *** *** *** *** -- *** AND **THE **SAME **LAW **MUST **SAY SO** *** *** *** *** ***.
    # *** AND **THE **COMPOUND **IS **MEASURED **ON **THE **TWELVE **BUILT **SOLIDS
    # *** **TOGETHER**, *** *** **AND **NOT **AS **THE **MAXIMUM **OF **THEIR
    # **INDIVIDUAL **BOXES** *** *** *** *** *** -- *** *** **BECAUSE **THE **COMPOUND
    # *** **IS **WHAT **THE **NUMBER **IN **THE **AUDIT **IS**, *** *** **AND **IT **MUST
    # *** **BE **THE **SAME **NUMBER** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    _v27_result = rct.build_root_cover(mct.load_contract())
    _compound_box = cq.Compound.makeCompound(
        [_v27_result.components[name] for name in _v27_result.panel_names]
    ).BoundingBox()
    compound = (
        _compound_box.xlen, _compound_box.ylen, _compound_box.zlen,
    )
    usable = rct.the_usable_bed_mm(rct.THE_PRINTER_BED_MM)
    compound_fits = (
        compound[0] <= usable[0] and compound[1] <= usable[1]
        and compound[2] <= usable[2]
    )
    entries.append(ck.the_measured(
        "NEGATIVE CONTROL: the assembled cover compound does NOT fit the bed",
        "the compound envelope %s is larger than the usable bed %s"
        % (["%.2f" % value for value in compound],
           ["%.1f" % value for value in usable]),
        "%.2f x %.2f x %.2f mm" % compound,
        max(usable),
        "gt",
    ))
    # *** AND **A **TINY **BED **MUST **REJECT **EVEN **A **SINGLE **PANEL** *** *** *** *** *** --
    # *** **AND **THE **LAW **MUST **BE **THE **SAME **ONE** *** *** *** *** *** -- *** AND
    # *** **THE **COVER **IS **BUILT **ONCE **AND **SHARED**, *** *** **SO **THE
    # **CONTROL **DOES **NOT **REBUILD **IT** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    tiny_bed = (64.0, 64.0, 64.0)
    tiny_fits = [
        name
        for name in _v27_result.panel_names
        if rct.the_panel_print_envelope_mm(
            _v27_result.components[name],
            the_panel_normal_deg(name),
            tiny_bed,
        )["the_fits"]
    ]
    entries.append(ck.the_measured(
        "NEGATIVE CONTROL: a 64 mm bed rejects every panel",
        "the number of panels that fit a 64 mm bed is zero",
        "%d" % len(tiny_fits),
        0.0,
        "le",
    ))

    artefact = ck.the_artefact(
        entries,
        the_note=(
            "MEASURED on the built solids, in each panel's own frame; the "
            "cover's assembled compound envelope is reported too, and it is "
            "NEVER printed."),
        the_printer="Bambu X1C",
        the_printer_bed_mm=list(rct.THE_PRINTER_BED_MM),
        the_usable_bed_mm=[round(value, 3)
                           for value in rct.the_usable_bed_mm(
                               rct.THE_PRINTER_BED_MM)],
        the_bed_inset_fraction=rct.THE_BED_INSET_FRACTION,
        the_negative_control_compound_mm=[round(value, 3) for value in compound],
        the_negative_control_compound_fits=bool(compound_fits),
        the_negative_control_tiny_bed_panels_that_fit=len(tiny_fits),
        # *** AND **THE **CONTROL's **OWN **FLAG, *** **AND **IT **IS **NOT
        # *** **THE **SAME **AS **THE **Two **FLAGS **ABOVE** *** *** *** *** ***.
        # *** AND **THE **TWO **FLAGS **ABOVE **ARE **BOTH **FALSE **ON
        # *** **PURPOSE**: *** **THE **COMPOUND **ENVELOPE **IS **332 × 287.52 ×
        # *** **300 mm**, *** **SO **IT **MUST **NOT **FIT**, *** **AND **A **64
        # *** **mm **BED **MUST **REJECT **EVERY **PANEL** *** **-- **SO **THEIR
        # *** **BEING **FALSE **IS **THE **CONTROL **FIRING** *** *** *** *** ***.
        # *** AND **THE **TRACKER **READS **A **FALSE **NEGATIVE **CONTROL **AS
        # *** **"THE **CONTROL **DID **NOT **FIRE"**, *** **WHICH **IS **THE
        # *** **OPPOSITE **OF **THE **TRUTH** *** *** *** *** ***.
        the_control_fired=(not compound_fits) and (len(tiny_fits) == 0),
        the_candidates=candidates,
    )
    path = HERE / "v30_cover_bed_check.json"
    path.write_text(
        json.dumps(artefact, ensure_ascii=False, indent=2, sort_keys=True,
                   allow_nan=False) + "\n",
        encoding="utf-8",
    )

    print("=" * 88)
    print("THE COVER's PRINT-BED CHECK -- MEASURED ON THE BUILT SOLIDS")
    print("=" * 88)
    print("  the printer's bed: %.1f x %.1f x %.1f mm"
          % rct.THE_PRINTER_BED_MM)
    print("  the usable bed (minus the %.4f inset): %.1f x %.1f x %.1f mm"
          % (rct.THE_BED_INSET_FRACTION, *usable))
    print()
    for label, data in candidates.items():
        print("  %s -- the cover's outer circumradius %.2f mm, %d panels"
              % (label, data["the_cover_outer_circumradius_mm"],
                 data["the_panel_count"]))
        for row in data["the_panels"]:
            print("     %-28s own(tan,rad,ax) = %6.2f %6.2f %6.2f  "
                  "flat-on-bed %6.2f x %6.2f x %6.2f  fits=%s"
                  % (row["the_name"], row["the_tangential_mm"],
                     row["the_radial_mm"], row["the_axial_mm"],
                     *row["the_flat_on_bed_envelope_mm"],
                     row["the_flat_on_bed_fits"]))
        print("     %-28s assembly bbox %6.2f x %6.2f x %6.2f  fits=%s"
              % (data["the_root_guard"]["the_name"],
                 *data["the_root_guard"]["the_assembly_bbox_mm"],
                 data["the_root_guard"]["the_fits"]))
        print()
    print("  the assembled compound envelope (NEVER printed): %s"
          % (["%.2f" % value for value in compound],))
    print("  the negative control -- the compound does NOT fit: %s" % (not compound_fits,))
    print("  the negative control -- a 64 mm bed rejects every panel: %s"
          % (len(tiny_fits) == 0,))
    print()
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                         artefact["the_n_failures"]))
    print("  written: %s" % path.name)
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
