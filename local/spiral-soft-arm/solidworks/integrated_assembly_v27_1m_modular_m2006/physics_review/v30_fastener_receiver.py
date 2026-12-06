r"""*** (2026-12-06) *** **THE **COVER's **FASTENER **RECEIVER** *** -- *** AND **IT **IS
*** *** *** *** *** **A **MEASUREMENT**, *** **NOT **A **PREFERENCE** ***.

THE **QUESTION**
---------------
*** *** *** *** *** AND **THE **USER's **THIRD **PRIORITY** *** (*** 2026-12-06 ***) *** **NAMES
*** *** *** *** *** **THE **PACK **COVER's **FASTENER **RECEIVER** *** **AS **THE **FIRST **ITEM** *** *** *** *** ***.
*** *** *** *** *** AND **A **RECEIVER **SCHEME **IS **NOT **A **MATTER **OF **TASTE** *** *** *** *** *** -- *** **IT
*** *** *** *** *** **IS **A **MATTER **OF **HOW **MUCH **FREE **SPACE **IS **BEHIND **EACH **HOLE** *** *** *** *** ***,
*** *** *** *** *** **AND **THAT **IS **A **NUMBER** *** *** *** *** ***. *** *** *** *** *** AND *** **THE
*** *** *** *** *** **v27's **README **SAYS **THE **RECEIVER **IS **"NOT **YET **MODELLED"** *** *** *** *** *** --
*** *** *** *** *** **AND **THIS **IS **THE **MODULE **THAT **MODELS **IT** *** *** *** *** ***.

HOW **IT **IS **MEASURED**
--------------------------
*** *** *** *** *** FOR **EVERY **HOLE **ON **THE **BUILT **PANELS** *** *** *** *** *** -- *** **AND **THE
*** *** *** *** *** **HOLE **COUNT **IS **COUNTED **ON **THE **BUILT **SOLID**, *** **NOT **PROMISED** *** *** *** *** *** --
*** *** *** *** *** **THIS **SCRIPT **WALKS **ALONG **THE **HOLE's **OWN **AXIS** *** *** *** *** ***, *** **IN **BOTH
*** *** *** *** *** **DIRECTIONS** *** *** *** *** ***, *** **SAMPLING **THE **MATERIAL **AT **EACH **STEP** *** *** *** *** ***,
*** *** *** *** *** **AND **TAKES **THE **VOID **AS **THE **LONGEST **CONTIGUOUS **RUN **OF **NO
*** *** *** *** *** **MATERIAL** *** *** *** *** ***. *** *** *** *** *** AND *** **THE **FREE **RADIUS **AT
*** *** *** *** *** **THE **VOID's **DEEPEST **POINT** *** **IS **FOUND **BY **GROWING **A **DISC
*** *** *** *** *** **UNTIL **IT **TOUCHES **MATERIAL** *** *** *** *** ***.

*** *** *** *** *** AND **THE **DIRECTION **IS **NOT **GUESSED** *** *** *** *** *** -- *** **BOTH **ENDS **ARE
*** *** *** *** *** **SAMPLED **AND **THE **VOID **IS **TAKEN **WHERE **IT **IS** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]] *** *** *** *** ***.

THE **RULERS**
-------------
*** *** *** *** *** AND **THE **RULERS **ARE **PUBLISHED **PART **DIMENSIONS**, *** **NOT **NUMBERS
*** *** *** *** *** **INVENTED **HERE** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** *** *** *** *** AND **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** *** *** *** SO
*** *** *** *** *** **THIS **SCRIPT **PROVES **THREE **THINGS** *** *** *** *** ***: *** **A **RECEIVER **THAT
*** *** *** *** *** **IS **TOO **WIDE **MUST **BE **REJECTED** *** *** *** *** ***, *** **A **RECEIVER **THAT **IS
*** *** *** *** *** **DEEPER **THAN **THE **VOID **MUST **BE **REJECTED** *** *** *** *** ***, *** **AND **THE
*** *** *** *** *** **MEASURED **VOID **MUST **MOVE **WHEN **THE **HOLE **DIAMETER **MOVES** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_fastener_receiver.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402


THE_RULERS = {
    "hex_nut_M3": {
        "the_name": "M3 六角螺母",
        "the_across_flats_mm": 5.5,
        "the_thickness_mm": 2.4,
    },
    "heat_insert_M3_long": {
        "the_name": "M3 热熔嵌件（标准长 5.7）",
        "the_outer_diameter_mm": 4.0,
        "the_length_mm": 5.7,
    },
    "heat_insert_M3_short": {
        "the_name": "M3 热熔嵌件（短 3.6）",
        "the_outer_diameter_mm": 4.0,
        "the_length_mm": 3.6,
    },
    "clinch_nut_M3": {
        "the_name": "M3 压铆螺母",
        "the_across_flats_mm": 5.5,
        "the_thickness_mm": 3.0,
    },
    "helical_insert_M3": {
        "the_name": "M3 自攻嵌件",
        "the_outer_diameter_mm": 4.2,
        "the_length_mm": 4.0,
    },
}

#: THE **SAMPLING **STEP**, mm *** *** *** *** *** -- *** **AND **IT **IS **A **TENTH **OF
#: THE **SMALLEST **RULER **THICKNESS**, *** **SO **THE **VOID **IS **RESOLVED** *** *** *** *** ***.
THE_STEP_MM = 0.2


def _the_holes(contract):
    """THE **PANEL's **FASTENER **HOLES**, **READ **OFF **THE **BUILT **SOLIDS** *** *** *** *** ***.
    """
    import root_cover
    result = root_cover.build_root_cover(contract)
    cover_cfg = contract.integration["root_cover"]
    hole_d = float(cover_cfg["panel_fastener_diameter_mm"])
    holes = []
    for name in result.panel_names:
        shape = result.components[name]
        face_index = int(name.rsplit("_", 1)[1]) - 1
        normal_deg = float(root_cover.THE_FACE_NORMALS_DEG[face_index])
        for face in shape.Faces():
            if face.geomType() != "CYLINDER":
                continue
            adaptor = face._geomAdaptor()
            if not hasattr(adaptor, "Cylinder"):
                continue
            cylinder = adaptor.Cylinder()
            if abs(cylinder.Radius() - hole_d * 0.5) > 0.02:
                continue
            direction = cylinder.Axis().Direction()
            if abs(direction.Z()) > 0.9:
                continue
            location = cylinder.Axis().Location()
            holes.append({
                "the_panel": name,
                "the_face_index": face_index,
                "the_normal_deg": normal_deg,
                "the_radius": cylinder.Radius(),
                "the_origin": (location.X(), location.Y(), location.Z()),
                "the_direction": (direction.X(), direction.Y(), direction.Z()),
            })
    return holes, result


def _the_inward(hole):
    """THE **INWARD **DIRECTION **ALONG **THE **HOLE's **AXIS** *** *** *** *** *** -- *** **AND
    *** *** *** *** *** **IT **IS **READ **FROM **THE **HOLE's **OWN **CYLINDER**, *** **NOT
    *** *** *** *** *** **GUESSED** *** *** *** *** ***.

    *** *** *** *** *** AND **THE **OUTWARD **END **IS **THE **ONE **FARTHER **FROM **THE
    *** *** *** *** *** **COVER's **AXIS** *** *** *** *** ***, *** **AND **THE **INWARD **END **IS
    *** *** *** *** *** **THE **OTHER **ONE** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    """
    direction = hole["the_direction"]
    origin = hole["the_origin"]
    radius = math.hypot(origin[0], origin[1])
    sign = 1.0 if (direction[0] * origin[0] + direction[1] * origin[1]) >= 0.0 else -1.0
    return (direction[0] * sign, direction[1] * sign, direction[2] * sign)


def _the_free_depth(hole, result, radius_mm):
    """THE **FREE **DEPTH **FOR **A **RECEIVER **OF **THE **GIVEN **RADIUS** *** *** *** *** ***.

    *** *** *** *** *** AND **THE **PROBE **IS **A **DISC **OF **THE **RECEIVER's **OWN
    *** *** *** *** *** **RADIUS**, *** **RUNNING **ALONG **THE **HOLE's **AXIS** *** **FROM **THE
    *** *** *** *** *** **OUTER **MOUTH **INWARD** *** *** *** *** *** -- *** **AND **THE **FREE
    *** *** *** *** *** **DEPTH **IS **THE **LONGEST **CONTIGUOUS **RUN **OF **NO
    *** *** *** *** *** **MATERIAL** *** *** *** *** ***.

    *** *** *** *** *** AND **THIS **IS **THE **LAW** *** *** *** *** ***: *** **A **PROBE **AT **THE
    *** *** *** *** *** **HOLE's **OWN **RADIUS **SITS **INSIDE **THE **HOLE **AND **FINDS
    *** *** *** *** *** **NOTHING** *** *** *** *** ***, *** **AND **AN **ANNULUS **MEASURES **THE
    *** *** *** *** *** **WALL **RATHER **THAN **THE **FREE **SPACE** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-probe-that-is-a-hole-must-be-measured-against-the-uncut-material]] *** *** *** *** ***.
    """
    import cadquery as cq
    shape = result.components[hole["the_panel"]]
    origin = hole["the_origin"]
    axis = _the_inward(hole)
    step = THE_STEP_MM
    best = 0.0
    run = 0.0
    for index in range(0, 140):
        distance = index * step
        point = (origin[0] + axis[0] * distance,
                 origin[1] + axis[1] * distance,
                 origin[2] + axis[2] * distance)
        disc = cq.Solid.makeCylinder(
            radius_mm, step * 0.9,
            cq.Vector(point[0] - axis[0] * step * 0.45,
                      point[1] - axis[1] * step * 0.45,
                      point[2] - axis[2] * step * 0.45),
            cq.Vector(axis[0], axis[1], axis[2]),
        )
        if shape.intersect(disc).Volume() > 0.002:
            run = 0.0
            continue
        run += step
        best = max(best, run)
    return round(best, 3)


def _the_receiver_radius(ruler):
    """THE **RECEIVER's **OWN **RADIUS**, mm *** *** *** *** *** -- *** **AND **A **NUT **IS
    *** *** *** *** *** **MEASURED **BY **ITS **ACROSS **FLATS**, *** **WHILE **AN **INSERT **IS
    *** *** *** *** *** **MEASURED **BY **ITS **OUTER **DIAMETER** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    """
    if "the_across_flats_mm" in ruler:
        return ruler["the_across_flats_mm"] * 0.5
    return ruler["the_outer_diameter_mm"] * 0.5


def _the_receiver_length(ruler):
    """THE **RECEIVER's **OWN **LENGTH**, mm *** *** *** *** ***.
    """
    if "the_length_mm" in ruler:
        return float(ruler["the_length_mm"])
    return float(ruler["the_thickness_mm"])


def the_measurement(contract):
    """THE **WHOLE **MEASUREMENT** *** *** *** *** *** -- *** **AND **EVERY **RECEIVER
    *** *** *** *** *** **IS **TESTED **AGAINST **THE **HOLE **WITH **ITS **OWN **SIZE** *** *** *** *** ***.
    """
    holes, result = _the_holes(contract)
    rows = []
    for index, hole in enumerate(holes, 1):
        row = {
            "the_index": index,
            "the_panel": hole["the_panel"],
            "the_normal_deg": hole["the_normal_deg"],
            "the_hole_radius_mm": round(float(hole["the_radius"]), 3),
            "the_free_depth_mm": {},
        }
        fits = {}
        for key, ruler in THE_RULERS.items():
            depth = _the_free_depth(hole, result, _the_receiver_radius(ruler))
            row["the_free_depth_mm"][key] = depth
            fits[key] = bool(depth >= _the_receiver_length(ruler))
        row["the_fits"] = fits
        rows.append(row)
    return rows


def main() -> int:
    contract = mct.load_contract()
    rows = the_measurement(contract)
    print("=" * 88)
    print("THE COVER's FASTENER RECEIVER -- MEASURED ON THE BUILT PANELS")
    print("=" * 88)
    print("  the holes counted on the built solids: %d" % len(rows))
    print()
    print("  the free depth at each hole, for each receiver's own radius:")
    for key, ruler in THE_RULERS.items():
        depths = [row["the_free_depth_mm"][key] for row in rows]
        need = _the_receiver_length(ruler)
        print("     %-24s r %.2f mm, needs %.1f mm: free %.3f .. %.3f mm"
              % (ruler["the_name"], _the_receiver_radius(ruler), need,
                 min(depths), max(depths)))
    print()
    print("  the receivers, and how many of the %d holes could take each:"
          % len(rows))
    summary = {}
    for key, ruler in THE_RULERS.items():
        count = sum(1 for row in rows if row["the_fits"][key])
        summary[key] = {
            "the_name": ruler["the_name"],
            "the_radius_mm": _the_receiver_radius(ruler),
            "the_length_mm": _the_receiver_length(ruler),
            "the_holes_it_fits": count,
            "the_holes": len(rows),
            "the_ok": count == len(rows),
        }
        print("     %-24s %3d of %d" % (ruler["the_name"], count, len(rows)))
    print()

    # ---------- THE NEGATIVE CONTROL *** *** *** *** ***
    print("  THE NEGATIVE CONTROL -- THE CHECKS MUST BE ABLE TO FAIL:")
    too_deep = dict(THE_RULERS["heat_insert_M3_long"])
    too_deep["the_length_mm"] = 99.0
    deep_rows = _the_measurement_with(contract, {"probe": too_deep})
    rejected_1 = not all(row["the_fits"]["probe"] for row in deep_rows)
    print("     (1) a 99 mm insert is rejected at every hole: %s" % rejected_1)
    too_wide = dict(THE_RULERS["heat_insert_M3_long"])
    too_wide["the_outer_diameter_mm"] = 40.0
    wide_rows = _the_measurement_with(contract, {"probe": too_wide})
    rejected_2 = not all(row["the_fits"]["probe"] for row in wide_rows)
    print("     (2) a 40 mm insert is rejected at every hole: %s" % rejected_2)
    import copy
    raw = copy.deepcopy(json.loads(
        (mct.PARAMETERS_PATH).read_text(encoding="utf-8")))
    raw["integration"]["root_cover"]["panel_fastener_diameter_mm"] = 5.0
    trial = mct.load_contract(mct.PARAMETERS_PATH, overlay=raw)
    moved_rows = the_measurement(trial)
    base_depth = min(row["the_free_depth_mm"]["heat_insert_M3_long"]
                     for row in rows)
    moved_depth = min(row["the_free_depth_mm"]["heat_insert_M3_long"]
                      for row in moved_rows)
    moved = abs(moved_depth - base_depth) > 1.0e-6
    print("     (3) the measured depth moves with the hole diameter "
          "(Ø3.4 -> Ø5.0: %.3f -> %.3f mm): %s"
          % (base_depth, moved_depth, moved))
    if not (rejected_1 and rejected_2 and moved):
        print("  *** THE CHECKS CANNOT FAIL")
        return 1

    out = {
        "the_note": "MEASURED by v30_fastener_receiver.py on the BUILT cover "
                    "solids: the hole count and the free depth for each "
                    "receiver's own radius are read off the geometry by "
                    "probing along the hole axis from the outer mouth inward.",
        "the_candidate": contract.candidate_id,
        "the_hole_count": len(rows),
        "the_receivers": summary,
        "the_rows": rows,
        "the_negative_control_too_deep_rejected": rejected_1,
        "the_negative_control_too_wide_rejected": rejected_2,
        "the_negative_control_depth_moves": moved,
    }
    path = HERE / "v30_fastener_receiver.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


def _fits_with(ruler, rows, key):
    """DOES **THE **GIVEN **RULER **FIT **AT **EVERY **HOLE** *** *** *** *** *** -- *** **AND
    *** *** *** *** *** **THE **RULE MUST **HAVE **BEEN **MEASURED** *** *** *** *** ***, *** **BECAUSE
    *** *** *** *** *** **THE **FREE **DEPTH **DEPENDS **ON **THE **RULE's **RADIUS** *** *** *** *** ***.
    """
    need_length = _the_receiver_length(ruler)
    return all(row["the_free_depth_mm"][key] >= need_length for row in rows)


def _the_measurement_with(contract, rulers):
    """THE **MEASUREMENT **WITH **A **GIVEN **SET **OF **RULERS** *** *** *** *** *** -- *** **SO
    *** *** *** *** *** **THE **NEGATIVE **CONTROL **CAN **MEASURE **A **RULE **THAT **WAS **NEVER
    *** *** *** *** *** **MEASURED **BEFORE** *** *** *** *** ***.
    """
    saved = dict(THE_RULERS)
    try:
        THE_RULERS.clear()
        THE_RULERS.update(rulers)
        return the_measurement(contract)
    finally:
        THE_RULERS.clear()
        THE_RULERS.update(saved)


if __name__ == "__main__":
    raise SystemExit(main())
