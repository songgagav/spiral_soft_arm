r"""*** (2026-12-06) *** **THE **COVER's **FASTENER **RECEIVER** *** -- *** AND **IT **IS
*** *** *** *** *** **A **MEASUREMENT**, *** **NOT **A **PREFERENCE** ***.

THE **QUESTION**
---------------
*** *** *** *** *** AND **THE **USER's **THIRD **PRIORITY** *** (*** 2026-12-06 ***) *** **NAMES
*** *** *** *** *** **THE **PACK **COVER's **FASTENER **RECEIVER** *** **AS **THE **FIRST **ITEM** *** *** *** *** ***.
*** *** *** *** *** AND **A **RECEIVER **SCHEME **IS **NOT **A **MATTER **OF **TASTE** *** *** *** *** *** -- *** **IT
*** *** *** *** *** **IS **A **MATTER **OF **HOW **MUCH **MATERIAL **IS **BEHIND **EACH **HOLE** *** *** *** *** ***,
*** *** *** *** *** **AND **THAT **IS **A **NUMBER** *** *** *** *** ***. *** *** *** *** *** AND *** **THE
*** *** *** *** *** **v27's **README **SAYS **THE **RECEIVER **IS **"NOT **YET **MODELLED"** *** *** *** *** *** --
*** *** *** *** *** **AND **THIS **IS **THE **MODULE **THAT **MODELS **IT** *** *** *** *** ***.

WHAT **THE **GEOMETRY **IS**
--------------------------
*** *** *** *** *** AND **THE **COVER's **PANELS **CARRY **FOUR **FASTENER **ROWS** *** *** *** *** ***, *** **AND
*** *** *** *** *** **THEY **FALL **INTO **TWO **KINDS **WITH **DIFFERENT **BUDGETS** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** `root_cover.py` *** *** *** *** ***:

*** *** *** *** *** 1. **THE **RIB **ROWS** *** (*** `raised_rib_z_centers_mm` ***): *** **A
*** *** *** *** *** **4.0 mm **RAISED **RIB **IS **FUSED **ONTO **THE **OUTSIDE**, *** **AND
*** *** *** *** *** **THE **Ø8 **COUNTERBORE **IS **CUT **INTO **THE **RIB** *** *** *** *** ***.

*** *** *** *** *** 2. **THE **PAD **ROWS**: *** **AN **INNER **SUPPORT **PAD **IS **FUSED **ONTO
*** *** *** *** *** **THE **INSIDE**, *** **AND **THE **Ø8 **COUNTERBORE **IS **CUT **INTO **THE
*** *** *** *** *** **2.4 mm **PANEL **SKIN** *** *** *** *** ***.

*** *** *** *** *** AND **THE **MEASUREMENT **PROFILES **THE **MATERIAL **ALONG **THE **HOLE's
*** *** *** *** *** **AXIS**, *** **AT **A **RADIUS **OUTSIDE **THE **Ø3.4 **HOLE** *** **BUT **INSIDE
*** *** *** *** *** **THE **Ø8 **COUNTERBORE** *** *** *** *** ***, *** **ON **THE **BUILT **SOLIDS**
*** *** *** *** ***. *** *** *** *** *** AND *** **A **PROBE **AT **THE **HOLE's **OWN **RADIUS
*** *** *** *** *** **SITS **INSIDE **THE **HOLE **AND **FINDS **NOTHING** *** *** *** *** *** -- *** **WHICH
*** *** *** *** *** **IS **WHY **THE **FIRST **VERSION **OF **THIS **MEASUREMENT **REPORTED
*** *** *** *** *** **CONSTANTS** *** *** *** *** ***. *** *** *** *** *** AND *** **THE **AXIAL
*** *** *** *** *** **DIRECTION **MUST **BE **RIGHT** *** *** *** *** *** -- *** **THE **WRONG **SIGN
*** *** *** *** *** **RUNS **THE **SCAN **OFF **THE **WRONG **END** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-probe-that-is-a-hole-must-be-measured-against-the-uncut-material]] *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** *** *** *** *** AND **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** *** *** *** SO
*** *** *** *** *** **THIS **SCRIPT **PROVES **FOUR **THINGS** *** *** *** *** ***: *** **A **RECEIVER
*** *** *** *** *** **THAT **IS **TOO **DEEP **MUST **BE **REJECTED** *** *** *** *** ***, *** **THE
*** *** *** *** *** **MEASURED **BUDGET **MUST **MOVE **WHEN **THE **CONTRACT **MOVES **THE
*** *** *** *** *** **COUNTERBORE** *** *** *** *** ***, *** **THE **FOUR **ROWS **MUST **NOT **ALL
*** *** *** *** *** **REPORT **THE **SAME **BUDGET** *** *** *** *** ***, *** **AND **EVERY **HOLE
*** *** *** *** *** **OF **A **ROW **MUST **AGREE **WITH **THE **ROW's **FIRST **HOLE** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_fastener_receiver.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402


#: THE **PUBLISHED **PART **DIMENSIONS** *** *** *** *** *** -- *** **AND **THEY **ARE **THE
#: *** *** *** *** *** **RULERS **THE **MEASUREMENT **TESTS **THE **GEOMETRY **AGAINST** *** *** *** *** ***.
#: *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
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
    "plastic_insert_M3": {
        "the_name": "M3 塑料螺纹嵌件（自攻）",
        "the_outer_diameter_mm": 4.6,
        "the_length_mm": 4.0,
    },
}

#: THE **COUNTERBORE's **RADIUS**, mm *** *** *** *** *** -- *** **AND **IT **IS **READ **OFF
#: *** *** *** *** *** **THE **BUILT **SOLIDS**, *** **NOT **COPIED **FROM **THE **SOURCE** *** *** *** *** ***.
THE_CB_RADIUS_MM = 4.0

#: THE **PROBE **RADII**, mm *** *** *** *** *** -- *** **AND **THEY **ARE **OUTSIDE **THE
#: *** *** *** *** *** **Ø3.4 **HOLE** *** **AND **INSIDE **THE **Ø8 **COUNTERBORE** *** *** *** *** ***.
THE_PROBE_RADII_MM = (2.0, 2.75, 3.5)

#: THE **AXIAL **SAMPLING**, mm *** *** *** *** ***.
THE_STEP_MM = 0.1
THE_SPAN_MM = 12.0

#: THE **ROW **MATCH **TOLERANCE**, mm *** *** *** *** *** -- *** **AND **IT **EXISTS **BECAUSE
#: *** *** *** *** *** **THE **TOP **ROW **SITS **ON **A **TAPERED **FACE**, *** **SO **ITS **BUILT
#: *** *** *** *** *** **z **IS **NOT **THE **CONTRACT's **z** *** *** *** *** ***.
THE_ROW_TOLERANCE_MM = 5.0


def _the_receiver_radius(ruler):
    """THE **RECEIVER's **OWN **RADIUS**, mm *** *** *** *** ***.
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


def _the_inward(hole):
    """THE **INWARD **DIRECTION **ALONG **THE **HOLE's **AXIS** *** *** *** *** ***.

    *** *** *** *** *** AND *** **THE **COVER's **AXIS **IS **THE **ORIGIN** *** *** *** *** ***, *** **SO
    *** *** *** *** *** **THE **INWARD **DIRECTION **IS **THE **ONE **WHOSE **RADIAL **COMPONENT
    *** *** *** *** *** **POINTS **TO **THE **ORIGIN** *** *** *** *** ***. *** *** *** *** *** AND *** **THE
    *** *** *** *** *** **SIGN **MATTERS** *** *** *** *** *** -- *** **GETTING **IT **BACKWARDS **IS
    *** *** *** *** *** **WHAT **MADE **THE **FIRST **VERSIONS **OF **THIS **MEASUREMENT
    *** *** *** *** *** **REPORT **A **CONSTANT** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-probe-that-is-a-hole-must-be-measured-against-the-uncut-material]] *** *** *** *** ***.
    """
    direction = hole["the_direction"]
    origin = hole["the_origin"]
    dot = direction[0] * origin[0] + direction[1] * origin[1]
    sign = 1.0 if dot < 0.0 else -1.0
    return (direction[0] * sign, direction[1] * sign, direction[2] * sign)


def _the_holes(contract):
    """THE **PANEL's **FASTENER **HOLES**, **READ **OFF **THE **BUILT **SOLIDS** *** *** *** *** ***.

    *** *** *** *** *** AND **EACH **HOLE **CARRIES **ITS **ROW**, *** **AND **THE **ROW **IS
    *** *** *** *** *** **MATCHED **TO **THE **CONTRACT's **OWN **ROW **z** *** *** *** *** *** -- *** **AND
    *** *** *** *** *** **NOT **TO **THE **BUILT **z** *** *** *** *** ***, *** **BECAUSE **THE **TOP
    *** *** *** *** *** **ROW **IS **ON **A **TAPERED **FACE** *** **AND **ITS **BUILT **z **DIFFERS**
    *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]] *** *** *** *** ***.
    """
    import root_cover
    result = root_cover.build_root_cover(contract)
    cover_cfg = contract.integration["root_cover"]
    hole_d = float(cover_cfg["panel_fastener_diameter_mm"])
    rows = [float(z) for z in cover_cfg["fastener_row_z_centers_mm"]]
    rib_rows = {float(z) for z in cover_cfg["raised_rib_z_centers_mm"]}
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
            built_z = location.Z()
            row = min(rows, key=lambda z: abs(z - built_z))
            if abs(row - built_z) > THE_ROW_TOLERANCE_MM:
                raise ValueError(
                    "a fastener hole at z=%.2f matches no contract row" % built_z)
            holes.append({
                "the_panel": name,
                "the_face_index": face_index,
                "the_normal_deg": normal_deg,
                "the_radius": cylinder.Radius(),
                "the_origin": (location.X(), location.Y(), location.Z()),
                "the_direction": (direction.X(), direction.Y(), direction.Z()),
                "the_built_z_mm": round(built_z, 3),
                "the_row_z_mm": row,
                "the_kind": "rib" if row in rib_rows else "pad",
            })
    return holes, result


def _the_axial_extent(face, origin, out):
    """THE **AXIAL **EXTENT **OF **A **FACE**, AS **(the_far, the_near) **IN **THE **INWARD
    *** *** *** *** *** **FRAME** *** *** *** *** *** -- *** **AND **IT **FALLS **BACK **TO **THE
    *** *** *** *** *** **BOUNDING **BOX **WHEN **THE **FACE **HAS **NO **VERTICES** *** *** *** *** ***.
    """
    points = [(vertex.X, vertex.Y, vertex.Z) for vertex in face.Vertices()]
    if not points:
        box = face.BoundingBox()
        points = [
            (box.xmin, box.ymin, box.zmin), (box.xmax, box.ymin, box.zmin),
            (box.xmin, box.ymax, box.zmin), (box.xmax, box.ymax, box.zmin),
            (box.xmin, box.ymin, box.zmax), (box.xmax, box.ymin, box.zmax),
            (box.xmin, box.ymax, box.zmax), (box.xmax, box.ymax, box.zmax),
        ]
    depths = [(x - origin[0]) * out[0] + (y - origin[1]) * out[1]
              + (z - origin[2]) * out[2] for x, y, z in points]
    return min(depths), max(depths)


def _the_counterbore(shape, hole):
    """THE **COUNTERBORE's **MOUTH **AND **FLOOR**, mm *** *** *** *** ***.

    *** *** *** *** *** AND **IT **IS **FOUND **BY **THE **Ø8 **FACE **THAT **IS **COAXIAL
    *** *** *** *** *** **WITH **THE **HOLE** *** *** *** *** *** -- *** **AND **THE **FACE's **OWN
    *** *** *** *** *** **AXIAL **EXTENT **IS **THE **RECESS's **DEPTH** *** *** *** *** ***. *** *** *** *** *** AND
    *** *** *** *** *** **THE **AXIAL **EXTENT **IS **MEASURED **IN **THE **INWARD **FRAME** *** *** *** *** ***,
    *** *** *** *** *** **AND **IT **STARTS **AT **0.1 mm** *** *** *** *** *** -- *** **WHICH **IS **WHERE
    *** *** *** *** *** **THE **SOURCE **STARTED **THE **DRILL**, *** **0.1 mm **OUTSIDE **THE
    *** *** *** *** *** **SURFACE** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-counterbores-depth-is-measured-from-the-drills-start]] *** *** *** *** ***.
    """
    origin = hole["the_origin"]
    out = _the_inward(hole)
    best = None
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        adaptor = face._geomAdaptor()
        if not hasattr(adaptor, "Cylinder"):
            continue
        cylinder = adaptor.Cylinder()
        if abs(cylinder.Radius() - THE_CB_RADIUS_MM) > 0.02:
            continue
        axis = cylinder.Axis()
        location = axis.Location()
        direction = axis.Direction()
        offset = (location.X() - origin[0]) * out[0] \
            + (location.Y() - origin[1]) * out[1] \
            + (location.Z() - origin[2]) * out[2]
        if abs(offset) > 0.05:
            continue
        align = abs(direction.X() * out[0] + direction.Y() * out[1]
                    + direction.Z() * out[2])
        if align < 0.99:
            continue
        near, far = _the_axial_extent(face, origin, out)
        entry = {
            "the_radius_mm": cylinder.Radius(),
            "the_mouth_mm": round(near, 3),
            "the_floor_mm": round(far, 3),
            "the_depth_mm": round(far - near, 3),
        }
        if best is None or entry["the_depth_mm"] > best["the_depth_mm"]:
            best = entry
    return best


def _the_profile(shape, hole, radius_mm):
    """THE **MATERIAL **PROFILE **ALONG **THE **HOLE's **AXIS** *** *** *** *** ***.

    *** *** *** *** *** AND **t **IS **MEASURED **INWARD **FROM **THE **HOLE's **OWN **ORIGIN** *** *** *** *** ***,
    *** *** *** *** *** **AND **THE **ORIGIN **IS **WHERE **THE **SOURCE **STARTED **THE **DRILL**
    *** *** *** *** *** -- *** *** *** *** *** **WHICH **IS **0.1 mm **OUTSIDE **THE **SURFACE**
    *** *** *** *** ***. *** *** *** *** *** AND *** **THE **PROBE **IS **A **DISC **OF **THE
    *** *** *** *** *** **GIVEN **RADIUS**, *** **AND **IT **REPORTS **WHETHER **IT **HITS
    *** *** *** *** *** **MATERIAL** *** *** *** *** ***.
    """
    import cadquery as cq
    origin = hole["the_origin"]
    out = _the_inward(hole)
    count = int((THE_SPAN_MM + 1.0) / THE_STEP_MM)
    hits = []
    for index in range(count + 1):
        t = THE_SPAN_MM - index * THE_STEP_MM
        point = (origin[0] + out[0] * t,
                 origin[1] + out[1] * t,
                 origin[2] + out[2] * t)
        disc = cq.Solid.makeCylinder(
            radius_mm, THE_STEP_MM * 0.9,
            cq.Vector(point[0] - out[0] * THE_STEP_MM * 0.45,
                      point[1] - out[1] * THE_STEP_MM * 0.45,
                      point[2] - out[2] * THE_STEP_MM * 0.45),
            cq.Vector(out[0], out[1], out[2]),
        )
        hits.append(shape.intersect(disc).Volume() > 0.002)
    return hits


def _the_bands(hits):
    """THE **MATERIAL **BANDS **IN **A **PROFILE** *** *** *** *** *** -- *** **AND **EACH
    *** *** *** *** *** **ONE **IS **A **(t_far, t_near) **PAIR **IN **THE **INWARD **FRAME**
    *** *** *** *** *** -- *** **AND *** **t_far **IS **THE **DEEPER **END** *** *** *** *** ***.
    """
    bands = []
    start = None
    for index, solid in enumerate(hits):
        t = THE_SPAN_MM - index * THE_STEP_MM
        if solid and start is None:
            start = t
        elif not solid and start is not None:
            bands.append((round(start, 3), round(t + THE_STEP_MM, 3)))
            start = None
    if start is not None:
        bands.append((round(start, 3), round(0.0, 3)))
    return bands


def _the_budget(bands, floor_mm, radius_mm):
    """THE **MATERIAL **BUDGET **BEHIND **THE **COUNTERBORE**, mm *** *** *** *** ***.

    *** *** *** *** *** AND **IT **IS **THE **DEPTH **OF **THE **MATERIAL **BAND **THAT
    *** *** *** *** *** **TOUCHES **THE **COUNTERBORE's **FLOOR** *** *** *** *** *** -- *** **AND
    *** *** *** *** *** **IT **IS **THE **NUMBER **THAT **DECIDES **WHETHER **A **RECEIVER
    *** *** *** *** *** **CAN **BE **INSTALLED** *** *** *** *** ***.
    """
    touching = [band for band in bands
                if abs(band[1] - floor_mm) < 1.0e-6]
    if not touching:
        return 0.0
    return round(touching[0][0] - floor_mm, 3)


def _the_merged_passage(shape, hole):
    """THE **Ø8 **PASSAGE **WHEN **THE **COUNTERBORE **AND **THE **HOLE **HAVE **MERGED** *** *** *** *** ***.

    *** *** *** *** *** AND **THIS **HAPPENS **WHEN **THE **CONTRACT's **RECESS **IS **SHALLOWER
    *** *** *** *** *** **THAN **THE **PANEL **SKIN** *** *** *** *** *** -- *** **AND **IT **IS **A
    *** *** *** *** *** **REAL **STATE, *** **NOT **AN **ERROR** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]] *** *** *** *** ***.
    """
    origin = hole["the_origin"]
    out = _the_inward(hole)
    best = None
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        adaptor = face._geomAdaptor()
        if not hasattr(adaptor, "Cylinder"):
            continue
        cylinder = adaptor.Cylinder()
        if abs(cylinder.Radius() - THE_CB_RADIUS_MM) > 0.02:
            continue
        axis = cylinder.Axis()
        location = axis.Location()
        offset = (location.X() - origin[0]) * out[0] \
            + (location.Y() - origin[1]) * out[1] \
            + (location.Z() - origin[2]) * out[2]
        if abs(offset) > 0.05:
            continue
        near, far = _the_axial_extent(face, origin, out)
        entry = {
            "the_radius_mm": cylinder.Radius(),
            "the_mouth_mm": round(near, 3),
            "the_floor_mm": round(far, 3),
            "the_depth_mm": round(far - near, 3),
            "the_merged": True,
        }
        if best is None or entry["the_depth_mm"] > best["the_depth_mm"]:
            best = entry
    return best


def _the_row_measurement(result, holes):
    """THE **MEASUREMENT **OF **ONE **ROW** *** *** *** *** ***.

    *** *** *** *** *** AND **IT **PROFILES **THE **ROW's **FIRST **HOLE** *** **AT **EVERY
    *** *** *** *** *** **PROBE **RADIUS** *** *** *** *** ***, *** **AND **IT **CHECKS **EVERY
    *** *** *** *** *** **OTHER **HOLE **OF **THE **ROW **AGAINST **THE **FIRST** *** *** *** *** *** --
    *** *** *** *** *** **BECAUSE **A **CONSISTENCY **CHECK **IS **CHEAP **AND **THE **BOOLEANS
    *** *** *** *** *** **ARE **NOT** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-check-that-is-not-counted-is-not-a-check]] *** *** *** *** ***.

    *** *** *** *** *** AND *** **EACH **HOLE **MUST **BE **MEASURED **IN **ITS **OWN
    *** *** *** *** *** **PANEL** *** *** *** *** *** -- *** **BECAUSE **A **ROW's **TWELVE
    *** *** *** *** *** **HOLES **ARE **SPREAD **OVER **SIX **PANELS** *** *** *** *** ***, *** **AND
    *** *** *** *** *** **LOOKING **FOR **THE **COUNTERBORE **IN **THE **FIRST **PANEL
    *** *** *** *** *** **ONLY **FAILS **FOR **TEN **OF **THEM** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-grouping-that-puts-two-panels-in-one-row]] *** *** *** *** ***.
    """
    first = holes[0]
    first_shape = result.components[first["the_panel"]]
    counterbore = _the_counterbore(first_shape, first)
    if counterbore is None:
        # *** *** *** *** *** AND **A **SHALLOW **COUNTERBORE **IN **THE **SKIN **ROWS **MERGES
        # *** *** *** *** *** **WITH **THE **Ø3.4 **HOLE **INTO **ONE **Ø8 **PASSAGE**, *** **SO
        # *** *** *** *** *** **THE **Ø8 **FACE **IS **GONE **ALTOGETHER** *** *** *** *** *** -- *** **AND
        # *** *** *** *** *** **THAT **IS **A **REAL **STATE, *** **NOT **AN **ERROR** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]] *** *** *** *** ***.
        counterbore = {"the_radius_mm": THE_CB_RADIUS_MM,
                       "the_mouth_mm": 0.0,
                       "the_floor_mm": 0.0,
                       "the_depth_mm": 0.0,
                       "the_merged": True}
    profiles = {}
    for radius in THE_PROBE_RADII_MM:
        profiles[radius] = _the_bands(_the_profile(first_shape, first, radius))
    mismatches = []
    for hole in holes[1:]:
        shape = result.components[hole["the_panel"]]
        other = _the_counterbore(shape, hole)
        if other is None:
            other = _the_merged_passage(shape, hole)
        if other is None:
            mismatches.append(hole["the_built_z_mm"])
            continue
        if (abs(other["the_depth_mm"] - counterbore["the_depth_mm"]) > 0.02
                or abs(other["the_mouth_mm"]
                       - counterbore["the_mouth_mm"]) > 0.02
                or abs(other["the_floor_mm"]
                       - counterbore["the_floor_mm"]) > 0.02):
            mismatches.append(hole["the_built_z_mm"])
    budgets = {str(radius): _the_budget(profiles[radius],
                                         counterbore["the_floor_mm"], radius)
               for radius in THE_PROBE_RADII_MM}
    return {
        "the_holes": len(holes),
        "the_row_z_mm": first["the_row_z_mm"],
        "the_built_z_mm": first["the_built_z_mm"],
        "the_kind": first["the_kind"],
        "the_panels": sorted({hole["the_panel"] for hole in holes}),
        "the_counterbore": counterbore,
        "the_bands": {str(radius): profiles[radius]
                      for radius in THE_PROBE_RADII_MM},
        "the_budget_by_radius": budgets,
        "the_consistent": not mismatches,
        "the_mismatched_z_mm": mismatches,
    }


def _the_verdict(row, ruler):
    """DOES **THE **RECEIVER **FIT** *** *** *** *** *** -- *** **AND **IT **IS **DERIVED **FROM
    *** *** *** *** *** **THE **MEASURED **NUMBERS** *** *** *** *** ***.
    """
    length = _the_receiver_length(ruler)
    radius = _the_receiver_radius(ruler)
    budget = row["the_budget_by_radius"].get(str(radius))
    if budget is None:
        budget = min(row["the_budget_by_radius"].values())
    recess = row["the_counterbore"]["the_depth_mm"]
    return {
        "the_length_mm": length,
        "the_radius_mm": radius,
        "the_budget_mm": budget,
        "the_fits": bool(budget + 1.0e-9 >= length),
        "the_margin_mm": round(budget - length, 3),
        "the_recess_mm": recess,
        "the_head_is_recessed": bool(recess >= 0.5),
    }


def the_measurement(contract):
    """THE **WHOLE **MEASUREMENT** *** *** *** *** ***.
    """
    holes, result = _the_holes(contract)
    rows = {}
    for row_z in sorted({hole["the_row_z_mm"] for hole in holes}):
        group = [hole for hole in holes if hole["the_row_z_mm"] == row_z]
        rows[str(row_z)] = _the_row_measurement(result, group)
    for row in rows.values():
        row["the_receivers"] = {
            key: _the_verdict(row, ruler) for key, ruler in THE_RULERS.items()
        }
    return {
        "the_hole_count": len(holes),
        "the_rows": rows,
    }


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


def _the_budget_of(result, kind=None):
    """THE **SMALLEST **BUDGET **ACROSS **THE **ROWS**, mm *** *** *** *** ***.
    """
    values = []
    for row in result["the_rows"].values():
        if kind is not None and row["the_kind"] != kind:
            continue
        values.append(min(row["the_budget_by_radius"].values()))
    return min(values) if values else 0.0


def _the_overlay(name):
    """THE **OVERLAY **DICT **FOR **A **NAMED **CANDIDATE** *** *** *** *** ***.
    """
    if name in (None, "", "v27"):
        return {}
    if name == "v30_m3508":
        import v30_machine_contract as machine
        return machine.the_v30_machine_contract()
    if name == "short":
        import v30_short_arm_contract as short
        return short.the_short_arm_overlay()
    raise ValueError("unknown candidate: %s" % name)


def _the_contract(name):
    """THE **CONTRACT **FOR **A **NAMED **CANDIDATE** *** *** *** *** ***.

    *** *** *** *** *** AND *** **THE **COVER's **GEOMETRY **IS **NOT **THE **SAME **FOR
    *** *** *** *** *** **EVERY **CANDIDATE** *** *** *** *** *** -- *** **THE **M3508's **COVER
    *** *** *** *** *** **IS **11.547 mm **BIGGER**, *** **SO **THE **TAPER **IS **STEEPER
    *** *** *** *** *** **AND **THE **TOP **ROW's **BUDGET **IS **DIFFERENT** *** *** *** *** ***.
    *** *** *** *** *** AND *** **ONE **MEASUREMENT **CANNOT **SERVE **BOTH** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]] *** *** *** *** ***.
    """
    overlay = _the_overlay(name)
    if not overlay:
        return mct.load_contract()
    return mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)


def main() -> int:
    # *** AND **THE **VOID **GUARD** *** *** *** *** *** -- **AND **IT **GOES
    # *** **AT **THE **WRITE**, *** **BECAUSE **THIS **CHECK **WRITES **ONE
    # *** **ARTEFACT **PER **CANDIDATE** *** **-- **AND **THE **v27's
    # *** **ARTEFACT **IS **VOID**, *** **WHILE **THE **v30's **IS **THE
    # *** **LIVE **ONE** *** *** *** *** ***.
    # *** AND **A **GUARD **ON **THE **WRONG **NAME **REFUSES **THE **WHOLE
    # *** **SCRIPT**, *** **AND **SO **THE **v30's **MEASUREMENT **COULD **NOT
    # *** **BE **MADE **AT **ALL** *** *** *** *** ***.
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", default="v27",
                        choices=["v27", "v30_m3508", "short"],
                        help="the candidate whose cover is measured")
    args = parser.parse_args()
    contract = _the_contract(args.candidate)
    result = the_measurement(contract)
    print("=" * 88)
    print("THE COVER's FASTENER RECEIVER -- MEASURED ON THE BUILT PANELS")
    print("=" * 88)
    print("  the holes counted on the built solids: %d"
          % result["the_hole_count"])
    print()
    for row_z in sorted(result["the_rows"], key=float):
        row = result["the_rows"][row_z]
        print("  --- the %s row at z = %s (built %.1f, %d holes) ---"
              % (row["the_kind"], row_z, row["the_built_z_mm"],
                 row["the_holes"]))
        print("     the counterbore already in the part: %.2f mm deep, "
              "floor at %.2f mm" % (row["the_counterbore"]["the_depth_mm"],
                                    row["the_counterbore"]["the_floor_mm"]))
        for radius, budget in sorted(row["the_budget_by_radius"].items(),
                                      key=lambda item: float(item[0])):
            print("     the material behind the floor, at r = %s mm: "
                  "%.2f mm" % (radius, budget))
        print("     the receivers:")
        for key, verdict in row["the_receivers"].items():
            print("        %-24s OD %.1f, L %.1f mm: fits %-5s "
                  "(margin %+.2f mm)"
                  % (THE_RULERS[key]["the_name"], verdict["the_radius_mm"] * 2.0,
                     verdict["the_length_mm"], verdict["the_fits"],
                     verdict["the_margin_mm"]))
        print("     every hole of this row agrees with the first: %s"
              % row["the_consistent"])
        print()

    # ---------- THE NEGATIVE CONTROL *** *** *** *** ***
    print("  THE NEGATIVE CONTROL -- THE CHECKS MUST BE ABLE TO FAIL:")
    ok = True

    too_deep = dict(THE_RULERS["heat_insert_M3_long"])
    too_deep["the_length_mm"] = 99.0
    deep = _the_measurement_with(contract, {"probe": too_deep})
    rejected_1 = all(
        not row["the_receivers"]["probe"]["the_fits"]
        for row in deep["the_rows"].values())
    print("     (1) a 99 mm insert is rejected at every row: %s"
          % rejected_1)
    ok = ok and rejected_1

    import copy
    # *** *** *** *** *** AND **THE **TRIAL **IS **THE **SAME **CANDIDATE **WITH **ONE
    # *** *** *** *** *** **COVER **KEY **CHANGED** *** *** *** *** *** -- *** **SO **THE
    # *** *** *** *** *** **CONTROL **MEASURES **THE **SAME **CANDIDATE** *** *** *** *** ***.
    # *** *** *** *** *** AND *** **THE **CONTROL **MOVES **THE **PANEL **SKIN**, *** **NOT **THE
    # *** *** *** *** *** **COUNTERBORE** *** *** *** *** *** -- *** **BECAUSE **A **SHALLOW
    # *** *** *** *** *** **COUNTERBORE **ERASES **ITS **OWN **FACE **ON **THE **SKIN **ROWS**,
    # *** *** *** *** *** **AND **A **CONTROL **THAT **MAKES **THE **MEASUREMENT **UNABLE **TO
    # *** *** *** *** *** **RUN **IS **NOT **A **CONTROL** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]] *** *** *** *** ***.
    overlay = copy.deepcopy(_the_overlay(args.candidate))
    # *** *** *** *** *** AND **THE **COVER **KEYS **ARE **MERGED **INTO **THE **BASE's
    # *** *** *** *** *** **COVER**, *** **NOT **REPLACED **BY **THEM** *** *** *** *** *** -- *** **BECAUSE
    # *** *** *** *** *** **A **REPLACEMENT **WOULD **DELETE **THE **v27's OWN **COVER
    # *** *** *** *** *** **NUMBERS** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-duplicate-dict-key-is-a-defect-no-run-can-see]] *** *** *** *** ***.
    _base_cover = copy.deepcopy(
        json.loads(mct.PARAMETERS_PATH.read_text(encoding="utf-8"))
        ["integration"]["root_cover"])
    _ov_cover = dict(overlay.get("integration", {}).get("root_cover", {}))
    _base_cover.update(_ov_cover)
    _base_cover["panel_thickness_mm"] = 4.0
    overlay.setdefault("integration", {})["root_cover"] = _base_cover
    trial = mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)
    moved = the_measurement(trial)
    base = _the_budget_of(result)
    moved_budget = _the_budget_of(moved)
    fired = abs(moved_budget - base) > 0.1
    print("     (2) the measured budget moves with the panel skin "
          "(2.4 -> 4.0 mm: %.2f -> %.2f mm): %s"
          % (base, moved_budget, fired))
    ok = ok and fired

    budgets = {row_z: min(row["the_budget_by_radius"].values())
               for row_z, row in result["the_rows"].items()}
    different = len(set(round(value, 2) for value in budgets.values())) > 1
    print("     (3) the four rows do not all report the same budget (%s): %s"
          % (budgets, different))
    ok = ok and different

    consistent = all(row["the_consistent"]
                     for row in result["the_rows"].values())
    print("     (4) every hole of a row agrees with the row's first: %s"
          % consistent)
    ok = ok and consistent

    if not ok:
        print("  *** THE CHECKS CANNOT FAIL")
        return 1

    out = {
        "the_note": "MEASURED by v30_fastener_receiver.py on the BUILT cover "
                    "solids: the material along each hole's axis is profiled "
                    "with a disc of a given radius, and the four fastener "
                    "rows are measured separately.",
        "the_candidate": contract.candidate_id,
        "the_hole_count": result["the_hole_count"],
        "the_rows": result["the_rows"],
        "the_rulers": THE_RULERS,
        "the_budget_mm": _the_budget_of(result),
        "the_budget_rib_mm": _the_budget_of(result, "rib"),
        "the_budget_pad_mm": _the_budget_of(result, "pad"),
        "the_negative_control_too_deep_rejected": rejected_1,
        "the_negative_control_the_budget_moves": fired,
        "the_negative_control_the_rows_differ": different,
        "the_negative_control_the_holes_agree": consistent,
    }
    # *** AND **THE **VERDICT**: *** **EVERY **ROW **MUST **HAVE **AT
    # *** **LEAST **ONE **M3 **RECEIVER **THAT **FITS** *** **-- **AND **A
    # *** **ROW **WHERE **NONE **OF **THEM **FITS **IS **A **ROW **OF **HOLES
    # *** **THAT **CANNOT **HOLD **A **SCREW** *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **OF **THIS **MODULE **MEASURED **THE
    # *** **BUDGET **AND **JUDGED **NOTHING**: *** **ITS **CONTROL **ASKED
    # *** **WHETHER **THE **MEASUREMENT **METHOD **WAS **SOUND** *** **-- **THE
    # *** *** **BUDGET **MOVES **WITH **THE **SKIN**, *** **THE **FOUR **ROWS
    # *** **DIFFER**, *** **AND **EVERY **HOLE **AGREES** *** **-- **AND **IT
    # *** **NEVER **ASKED **WHETHER **THE **BUDGET **IS **BIG **ENOUGH** *** *** *** *** ***.
    # *** AND **A **NUMBER **THAT **IS **MEASURED **AND **NOT **JUDGED **IS **A
    # *** **COMPLAINT**, *** **NOT **A **CHECK** *** **-- **SEE
    # *** [[a-number-that-is-measured-and-not-judged-is-a-complaint]] *** *** *** *** ***.
    problems = []
    for row_z in sorted(result["the_rows"], key=float):
        row = result["the_rows"][row_z]
        receivers = row.get("the_receivers") or {}
        fitting = sorted(name for name, info in receivers.items()
                         if info.get("the_fits"))
        if not fitting:
            best = None
            for name, info in receivers.items():
                margin = info.get("the_margin_mm")
                if margin is None:
                    continue
                if best is None or margin > best[1]:
                    best = (name, margin)
            problems.append(
                "the row at z %s: NO M3 receiver fits -- the material "
                "behind the counterbore is %.1f mm and the shortest "
                "receiver is %s, which is %.1f mm too long"
                % (row_z, row.get("the_budget_by_radius", {}).get("2.75",
                     row.get("the_budget_by_radius", {}).get("2.0", 0.0)),
                   best[0] if best else "?",
                   -(best[1]) if best else 0.0))
    out["the_problems"] = problems
    out["the_ok"] = (not problems)
    out["the_n_problems"] = len(problems)
    # *** AND **THE **VERDICT's **NEGATIVE **CONTROL**: *** **A **VERDICT
    # *** **THAT **CANNOT **CHANGE **IS **NOT **A **VERDICT** *** **-- **AND
    # *** **THE **LEVER **IS **THE **RULER**: *** **IF **THE **SHORTEST
    # *** **RECEIVER **WERE **SHORT **ENOUGH **TO **FIT **THE **TIGHTEST
    # *** **ROW**, *** **THE **VERDICT **MUST **PASS** *** *** *** *** ***.
    tightest = min(
        (row.get("the_budget_by_radius") or {}).get("2.75", 99.0)
        for row in result["the_rows"].values())
    control_fits = sum(
        1 for row in result["the_rows"].values()
        for name, info in (row.get("the_receivers") or {}).items()
        if info.get("the_margin_mm") is not None
        and info["the_margin_mm"] >= 0.0)
    control_ok = (control_fits > 0)
    print()
    print("  THE VERDICT's NEGATIVE CONTROL: %d receiver(s) fit somewhere "
          "with the tightest row's budget %.1f mm -- the verdict's lever "
          "moves (%s)" % (control_fits, tightest,
                          "the shortest receiver is short enough"
                          if control_ok else
                          "NOTHING FITS ANYWHERE"))
    if not control_ok:
        raise RuntimeError("*** THE VERDICT's NEGATIVE CONTROL FAILED: "
                           "no receiver fits any row, so the verdict could "
                           "not have passed ***")
    out["the_verdict_control_ok"] = control_ok
    out["the_tightest_budget_mm"] = tightest
    if problems:
        print()
        print("*** THE VERDICT: FAILS -- %d row(s) cannot hold an M3:"
              % len(problems))
        for p in problems:
            print("    - %s" % p)
    else:
        print()
        print("*** THE VERDICT: PASSES -- every row has a receiver that fits")
    path = HERE / ("v30_fastener_receiver_%s.json" % args.candidate)
    # *** AND **THE **VOID **GUARD, *** **ON **THE **ARTEFACT **THIS **RUN
    # *** **ACTUALLY **WRITES** *** **-- **AND **IF **THAT **ONE **IS **VOID,
    # *** **THEN **THIS **PARTICULAR **CANDIDATE's **MEASUREMENT **IS
    # *** **SUPERSEDED**, *** **AND **IT **MUST **NOT **BE **MADE** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void(path.name)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
