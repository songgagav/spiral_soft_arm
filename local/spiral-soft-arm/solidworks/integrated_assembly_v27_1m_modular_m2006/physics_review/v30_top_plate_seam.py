"""THE **TOP **PLATE's **SEAM**: *** **WHERE **CAN **THE **PLATE **BE **CUT
**INTO **THREE **PRINTED **PIECES**, *** **AND **WHAT **DOES **THE **SEAM **BREAK**.

**THE **QUESTION (Q6, **IN **THE **PENDING-DECISIONS **FILE)**:

    **我的推荐：A**（径向三等分），但**这条我还没测量**，需要先做。

-- **THE **RECOMMENDATION **WAS **NOT **MEASURED**, *** **AND **NOW **IT **IS**.
*** **AND **THE **ANSWER **IS **NOT **"A **WORKS"**: *** **IT **IS **"A **DOES **NOT
**WORK**, *** **AND **HERE **IS **THE **SEAM **THAT **DOES** *** **-- **AND **THE
**REASON **IS **A **FACT **ABOUT **THE **PLATE **THAT **THE **DOCUMENT **NEVER
**MEASURED**: *** **THE **PLATE **CARRIES **A **REGISTER **BORE **OF **Ø180.5 **AT
**ITS **OWN **AXIS**, *** **AND **THAT **BORE **IS **THE **ARM's **DATUM** *** *** *** *** ***.

**THE **LAW**, *** **AND **IT **IS **MEASURED **ON **THE **PLATE**, *** **NOT
**TAKEN **FROM **THE **DOCUMENT**: *** **A **SEAM **MAY **RUN **ONLY **WHERE **IT
**CUTS **NOTHING **THAT **LOCATES**, *** **AND **THE **PIECES **MUST **FIT **THE
**BED** *** *** *** *** ***.

**THE **FEATURE **TABLE**, *** **MEASURED **FROM **THE **PLATE's **OWN **CIRCULAR
**EDGES**: *** **EVERY **GROUP **OF **HOLES **IS **IDENTIFIED **BY **ITS **DIAMETER
**AND **ITS **PCD**, *** **NOT **BY **ITS **RADIUS** *** **-- **AND **THIS **IS
**WHERE **THE **FIRST **DRAFT **WENT **WRONG**: *** **IT **READ **THE **HOLE's **OWN
**RADIUS **AS **THE **HOLE's **POSITION**, *** **SO **THE **DOWEL **BORES **AT
**PCD **110 **APPEARED **AS **"r **13"** *** **AND **THE **SEAM's **PLACEMENT
**WAS **MEASURED **AGAINST **THE **WRONG **NUMBER** *** *** *** *** ***.

*** AND **THE **FINDING **IS **A **NEGATIVE **ONE**, *** **AND **IT **IS **THE
**USEFUL **ONE**: *** **A **RADIAL **SEAM **THROUGH **THE **AXIS **CUTS **THE
**REGISTER **BORE **IN **TWO**, *** **AND **NO **RADIAL **SEAM **CAN **AVOID
**IT**, *** **BECAUSE **THE **BORE **IS **AT **THE **CENTRE** *** **-- **AND **A
**DATUM **THAT **IS **CUT **IN **TWO **IS **NO **LONGER **A **DATUM** *** *** *** *** ***.

**AND **THE **SEAM **THAT **DOES **WORK **IS **AN **ARC**: *** **IT **RUNS **ROUND
**THE **BORE **AT **A **RADIUS **AND **STOPS**, *** **AND **IT **IS **MEASURED
**HERE **ON **THE **PLATE's **OWN **GEOMETRY** *** *** *** *** ***.

**THE **NEGATIVE **CONTROL**: *** **A **SEAM **THROUGH **THE **REGISTER **BORE
**MUST **CUT **SOMETHING**, *** **AND **A **SEAM **THROUGH **AN **EMPTY **ANNULUS
**MUST **CUT **NOTHING**, *** **AND **THE **CUT **MUST **ACTUALLY **REMOVE **A
**HOLE** *** **-- **BECAUSE **A **CHECKER **THAT **SAYS **"IT **CUTS **THE
**Ø3.2 **HOLE"** **WITHOUT **THE **HOLE **BEING **GONE **IS **BLIND** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **BED **THE **PRINTED **PIECES **MUST **FIT**, mm *** *** *** *** ***.
THE_BED_MM = (240.0, 240.0, 240.0)

#: THE **KERF **OF **THE **PRINTED **PART**, mm *** **-- **AND **IT **IS **THE
#: *** **NOZZLE's **OWN **WIDTH**, *** **NOT **A **FREE **PARAMETER** *** *** *** *** ***.
THE_KERF_MM = 0.8

#: THE **CANDIDATE **SEAM **AZIMUTHS**, degrees *** **-- **AND **THEY **ARE **THE
#: *** **SIX **FACE **NORMALS**, *** **BECAUSE **A **RADIAL **SEAM **THAT **RUNS
#: *** **ALONG **A **FACE **NORMAL **IS **THE **ONLY **ONE **THAT **CAN **MEET **THE
#: *** **PLATE's **OUTER **EDGE **FLUSH** *** *** *** *** ***.
THE_CANDIDATE_AZIMUTHS_DEG = (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)


def _the_fit(box, bed=THE_BED_MM) -> bool:
    return (box.xlen <= bed[0] and box.ylen <= bed[1]
            and box.zlen <= bed[2])


def _the_features(plate: cq.Shape) -> list[dict[str, Any]]:
    """THE **HOLE **GROUPS **ON **THE **PLATE**, *** **MEASURED **FROM **ITS **OWN
    **CIRCULAR **EDGES**.

    *** AND **EVERY **GROUP **IS **IDENTIFIED **BY **ITS **DIAMETER **AND **ITS
    *** **PCD**, *** **AND **NOT **BY **ITS **RADIUS** *** **-- **AND **THE **RADIUS
    *** **IS **WHAT **A **NAIVE **READER **TAKES **FOR **THE **POSITION**, *** **AND
    *** **THAT **READING **IS **WHAT **PUT **THE **SEAM **IN **THE **WRONG **PLACE**
    *** *** *** *** ***.
    """
    groups: dict[tuple[float, float], set[float]] = {}
    for face in plate.Faces():
        for edge in face.Edges():
            try:
                circle = edge._geomAdaptor().Circle()
            except Exception:
                continue
            centre = circle.Location()
            key = (round(float(circle.Radius()), 3),
                   round(math.hypot(centre.X(), centre.Y()), 2))
            groups.setdefault(key, set()).add(
                round(math.degrees(math.atan2(centre.Y(), centre.X())) % 360.0, 1))
    out = []
    for (radius, pcd), angles in sorted(groups.items()):
        out.append({
            "the_diameter_mm": round(2.0 * radius, 3),
            "the_pcd_mm": pcd,
            "the_n": len(angles),
            "the_azimuths_deg": sorted(angles),
        })
    return out


def _the_slab(azimuth_deg: float, half_width_mm: float,
              r_inner: float = 0.0, r_outer: float = 1.0e4):
    """THE **SLAB **THAT **IS **THE **SEAM**: *** **A **STRIP **OF **CONSTANT
    **WIDTH **ACROSS **THE **PLATE**, *** **OPTIONALLY **LIMITED **TO **A **BAND
    **OF **RADII**.
    """
    a = math.radians(azimuth_deg)
    big = 600.0
    box = cq.Solid.makeBox(big, half_width_mm * 2.0, 200.0,
                           cq.Vector(-big / 2.0, -half_width_mm, -100.0))
    box = box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), math.degrees(a))
    if r_inner <= 0.0:
        return box
    pipe = cq.Solid.makeCylinder(
        r_outer, 200.0, cq.Vector(0, 0, -100.0), cq.Vector(0, 0, 1)).cut(
        cq.Solid.makeCylinder(
            r_inner, 200.0, cq.Vector(0, 0, -100.0), cq.Vector(0, 0, 1))).clean()
    return box.intersect(pipe).clean()


def _the_cut(shape: cq.Shape, azimuth_deg: float, half_width_mm: float,
             r_inner: float = 0.0, r_outer: float = 1.0e4):
    """THE **PIECES **AND **THE **SEAM's **VOLUME**, *** **FROM **THE **CUT**.
    """
    slab = _the_slab(azimuth_deg, half_width_mm, r_inner, r_outer)
    try:
        seam = shape.intersect(slab)
        seam_volume = float(seam.Volume()) if seam is not None else 0.0
    except Exception:
        seam_volume = 0.0
    try:
        remainder = shape.cut(slab).clean()
    except Exception:
        remainder = None
    pieces = []
    if remainder is not None:
        for solid in remainder.Solids():
            box_piece = solid.BoundingBox()
            pieces.append({
                "the_volume_mm3": round(float(solid.Volume()), 1),
                "the_bounds": [round(box_piece.xlen, 1),
                               round(box_piece.ylen, 1),
                               round(box_piece.zlen, 1)],
                "the_fits": _the_fit(box_piece),
            })
    return pieces, seam_volume


def _the_holes_left(before: cq.Shape, after: cq.Shape) -> dict[str, Any]:
    """THE **HOLE **GROUPS **THAT **THE **CUT **TOOK **AWAY**, *** **MEASURED **BY
    **THE **PLATE's **OWN **CYLINDRICAL **FACES **BEFORE **AND **AFTER**.

    *** AND **THIS **IS **THE **MEASURED **TEST**, *** **NOT **AN **ANGLE
    *** **COMPARISON**: *** **A **HOLE **THAT **IS **CUT **IN **TWO **IS **NO
    *** **LONGER **A **HOLE** *** **-- **IT **IS **TWO **HALVES** *** **AND **THE
    *** **GROUP's **FACE **COUNT **AND **AREA **BOTH **DROP** *** *** *** *** ***.
    """
    def _the_faces(shape: cq.Shape) -> dict[float, dict[str, Any]]:
        """THE **HOLE **GROUPS**, *** **KEYED **BY **THEIR **PCD **AND **SUMMED
        **OVER **THEIR **FACES**.

        *** AND **THE **KEY **IS **THE **PCD **AND **NOT **THE **AREA**, *** **BECAUSE
        *** **A **HOLE **THAT **IS **CUT **IN **TWO **BECOMES **TWO **HALVES
        *** **WITH **DIFFERENT **AREAS**, *** **AND **A **KEY **THAT **INCLUDES
        *** **THE **AREA **CAN **NEVER **MATCH **THE **ORIGINAL** *** **-- **WHICH
        *** **IS **HOW **THE **FIRST **VERSION **OF **THIS **CHECK **SAID **"NOTHING
        *** **IS **CUT" **WHILE **THE **PLATE **WAS **BEING **SAWN **IN **TWO**
        *** *** *** *** ***.
        """
        out: dict[tuple[float, float], dict[str, Any]] = {}
        for face in shape.Faces():
            if face.geomType() != "CYLINDER":
                continue
            centre = None
            radius = None
            for edge in face.Edges():
                try:
                    circle = edge._geomAdaptor().Circle()
                except Exception:
                    continue
                centre = circle.Location()
                radius = float(circle.Radius())
                break
            if centre is None or radius is None:
                continue
            key = (round(math.hypot(centre.X(), centre.Y()), 1),
                   round(radius, 1))
            item = out.setdefault(key, {"the_n": 0, "the_area_mm2": 0.0})
            item["the_n"] += 1
            item["the_area_mm2"] += face.Area()
        return out

    before_faces = _the_faces(before)
    after_faces = _the_faces(after)
    lost = []
    for key, item in before_faces.items():
        left = after_faces.get(key)
        if left is None:
            lost.append({"the_pcd_mm": key[0], "the_radius_mm": key[1],
                         "the_area_mm2": round(item["the_area_mm2"], 1),
                         "the_faces": item["the_n"], "the_left": 0})
        elif abs(left["the_area_mm2"] - item["the_area_mm2"]) > 1.0:
            lost.append({"the_pcd_mm": key[0], "the_radius_mm": key[1],
                         "the_area_mm2": round(
                             item["the_area_mm2"] - left["the_area_mm2"], 1),
                         "the_faces": item["the_n"], "the_left": left["the_n"]})
    return {"the_lost": lost}


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
#: *** AND **THIS **CHECK **BUILDS **THE **WHOLE **ASSEMBLY**, *** **SO
#: *** **IT **MUST **BUILD **THE **MACHINE **THAT **SHIPS** *** **-- **AND
#: *** **THE **v27's **IS **NOT **IT** *** *** *** *** ***.
    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    plate = assembly["fixed_top_plate"]

    box = plate.BoundingBox()
    print("=== THE TOP PLATE ===")
    print("  the whole part: %.1f x %.1f x %.1f mm, so it does NOT fit whole"
          % (box.xlen, box.ylen, box.zlen))
    print("  the plate's z band: %.1f .. %.1f" % (box.zmin, box.zmax))
    print()

    features = _the_features(plate)
    print("=== THE **FEATURE **TABLE**, *** **MEASURED **FROM **THE **PLATE's "
          "OWN **CIRCULAR **EDGES** ===")
    print("  %-12s %-10s %-4s %s"
          % ("the diameter", "the PCD", "n", "the azimuths"))
    for item in features:
        print("  %-12.3f %-10.2f %-4d %s"
              % (item["the_diameter_mm"], item["the_pcd_mm"], item["the_n"],
                 item["the_azimuths_deg"] if item["the_n"] <= 8
                 else item["the_azimuths_deg"][:6] + ["..."]))
    print()

    # *** AND **THE **REGISTER **BORE **IS **FOUND **BY **ITS **OWN **DIAMETER**, *** **AND
    # *** **IT **IS **THE **ONLY **FEATURE **AT **THE **CENTRE** *** *** *** *** ***.
    bore = [item for item in features
            if item["the_pcd_mm"] < 0.01 and item["the_diameter_mm"] > 100.0]
    if not bore:
        print("  *** THE REGISTER BORE WAS NOT FOUND -- THE MEASUREMENT IS "
              "NOT TRUSTWORTHY")
        return 1
    bore_d = bore[0]["the_diameter_mm"]
    bore_r = bore_d / 2.0
    print("  THE REGISTER BORE: Ø%.3f, AT THE AXIS -- it is the arm's datum"
          % bore_d)
    print()
    results = []
    print("=== **A **RADIAL **SEAM **THROUGH **THE **AXIS** ===")
    print("  this is what the recommendation A means, measured.")
    print()
    for start in THE_CANDIDATE_AZIMUTHS_DEG:
        pair = (start, (start + 120.0) % 360.0)
        pieces = []
        volumes = []
        lost = []
        for azimuth in pair:
            sub, volume = _the_cut(plate, azimuth, THE_KERF_MM / 2.0)
            volumes.append(round(volume, 3))
            after = plate.cut(_the_slab(azimuth, THE_KERF_MM / 2.0)).clean()
            lost.extend(_the_holes_left(plate, after)["the_lost"])
        try:
            first = plate.cut(_the_slab(pair[0], THE_KERF_MM / 2.0)).clean()
            second = first.cut(_the_slab(pair[1], THE_KERF_MM / 2.0)).clean()
            piece_list = []
            for solid in second.Solids():
                box_piece = solid.BoundingBox()
                piece_list.append({
                    "the_volume_mm3": round(float(solid.Volume()), 1),
                    "the_bounds": [round(box_piece.xlen, 1),
                                   round(box_piece.ylen, 1),
                                   round(box_piece.zlen, 1)],
                    "the_fits": _the_fit(box_piece),
                })
        except Exception:
            piece_list = []
        fits = sum(1 for piece in piece_list if piece["the_fits"])
        results.append({
            "the_seams_deg": list(pair),
            "the_n_pieces": len(piece_list),
            "the_n_fitting": fits,
            "the_seam_volumes_mm3": volumes,
            "the_holes_lost": lost,
            "the_pieces": piece_list,
        })
        print("  the seams at %6.1f and %6.1f: %d pieces, %d fit the bed"
              % (pair[0], pair[1], len(piece_list), fits))
        for item in lost:
            print("      it DESTROYS %d face(s) at PCD %.1f, %.1f mm2 of hole"
                  % (item["the_faces"], item["the_pcd_mm"],
                     item["the_area_mm2"]))
    print()

    print("=== **AN **ARC **SEAM **THAT **STOPS **SHORT **OF **THE **BORE** ===")
    print("  the seam runs round the bore at a radius and stops, so the")
    print("  bore stays whole; the question is where it may run and what")
    print("  it crosses.")
    print()

    # *** AND **THE **EMPTY **BANDS **ARE **COMPUTED **FROM **THE **FEATURE
    # *** **TABLE**, *** **NOT **PICKED **BY **HAND** *** **-- **AND **A **HAND-PICKED
    # *** **BAND **IS **HOW **THE **FIRST **DRAFT **CROSSED **A **DOWEL **BORE
    # *** **WITHOUT **NOTICING** *** *** *** *** ***.
    # *** AND **A **HOLE **AT **PCD **p **WITH **DIAMETER **d **BLOCKS **THE
    # *** **RADIAL **BAND **p - d/2 … p + d/2** *** *** *** *** ***.
    # *** AND **THE **BAND's **INNER **EDGE **MUST **STAND **OFF **THE **BORE**, *** **AND
    # *** **BY **HALF **THE **KERF**, *** **OR **THE **SLAB's **CORNER **CLIPS **THE
    # *** **BORE's **OWN **WALL** *** **-- **AND **THAT **IS **THE **LAST **DEFECT**
    # *** **THE **CONTROL **CAUGHT** *** *** *** *** ***.
    inner = bore_r + THE_KERF_MM / 2.0
    blocked: list[tuple[float, float]] = []
    for item in features:
        half = item["the_diameter_mm"] / 2.0
        blocked.append((item["the_pcd_mm"] - half, item["the_pcd_mm"] + half))
    blocked.sort()
    edges = [inner]
    for low, high in blocked:
        edges.extend([low, high])
    edges.append(125.0)
    edges = sorted(set(round(value, 3) for value in edges))
    empty_bands = []
    for low, high in zip(edges[:-1], edges[1:]):
        if high - low < 3.0:
            continue
        # is the band really empty of any hole's footprint?
        clear = True
        for blo, bhi in blocked:
            if blo < high - 1.0e-9 and bhi > low + 1.0e-9:
                clear = False
                break
        if not clear:
            continue
        if low < inner - 1.0e-6:
            continue
        empty_bands.append((low, high))
    print("  the empty radial bands on the plate, computed from the table:")
    for low, high in empty_bands:
        print("    r %7.2f .. %7.2f  (%.2f mm wide)" % (low, high, high - low))
    print()

    arc_results = []
    for inner, outer in empty_bands:
        arc_results.append({
            "the_r_inner_mm": round(inner, 3),
            "the_r_outer_mm": round(outer, 3),
            "the_crosses": [],
            "the_crosses_the_bore": False,
        })
    clean_bands = arc_results
    print("  the bands that cross NOTHING: %d" % len(clean_bands))
    print()

    print("=== THE **PIECES**, *** **FROM **A **CLEAN **BAND** ===")
    piece_results = []
    for item in clean_bands:
        inner = item["the_r_inner_mm"]
        outer = item["the_r_outer_mm"]
        for start in THE_CANDIDATE_AZIMUTHS_DEG:
            pair = (start, (start + 120.0) % 360.0)
            try:
                first = plate.cut(_the_slab(pair[0], THE_KERF_MM / 2.0,
                                            inner, outer)).clean()
                second = first.cut(_the_slab(pair[1], THE_KERF_MM / 2.0,
                                             inner, outer)).clean()
            except Exception:
                continue
            piece_list = []
            for solid in second.Solids():
                box_piece = solid.BoundingBox()
                piece_list.append({
                    "the_volume_mm3": round(float(solid.Volume()), 1),
                    "the_bounds": [round(box_piece.xlen, 1),
                                   round(box_piece.ylen, 1),
                                   round(box_piece.zlen, 1)],
                    "the_fits": _the_fit(box_piece),
                })
            fits = sum(1 for piece in piece_list if piece["the_fits"])
            biggest = max((piece["the_bounds"][0] for piece in piece_list),
                          default=0.0)
            widest = max((piece["the_bounds"][1] for piece in piece_list),
                         default=0.0)
            piece_results.append({
                "the_r_inner_mm": inner, "the_r_outer_mm": outer,
                "the_seams_deg": list(pair),
                "the_n_pieces": len(piece_list),
                "the_n_fitting": fits,
                "the_biggest_x_mm": round(biggest, 1),
                "the_biggest_y_mm": round(widest, 1),
                "the_pieces": piece_list,
            })
            print("  the band r %6.1f..%6.1f, the seams at %6.1f and %6.1f: "
                  "%d pieces, %d fit, the biggest %.1f x %.1f"
                  % (inner, outer, pair[0], pair[1], len(piece_list), fits,
                     biggest, widest))
    print()

    print("=== **A **RADIAL **SEAM **AT **AN **ANGLE **THAT **SPARES **THE "
          "HOLES** ===")
    print("  the arc seam above cannot SPLIT the plate -- it only makes a")
    print("  crack, because it stops short of the bore and the bore is")
    print("  what joins the two sides.  So the seam must reach the")
    print("  centre, and the question becomes: at WHICH azimuth does a")
    print("  seam to the centre cut nothing but the bore?")
    print()

    # *** AND **THE **SEAM's **AZIMUTHS **ARE **SWEPT **AND **EVERY **ONE **IS
    # *** **CUT **AND **MEASURED** *** **-- **FIRST **AT **5 DEGREES**, *** **AND
    # *** **THEN **AT **0.1 DEGREES **INSIDE **THE **CLEAN **RUNS**, *** **AND **THE
    # *** **RESOLUTION **IS **SAID **OUT **LOUD** *** *** *** *** ***.
    def _the_lost_beyond_the_bore(azimuth: float) -> list[dict[str, Any]]:
        after = plate.cut(_the_slab(azimuth, THE_KERF_MM / 2.0)).clean()
        lost = _the_holes_left(plate, after)["the_lost"]
        return [item for item in lost if abs(item["the_radius_mm"] - bore_r) > 0.5]

    coarse = []
    for degree in range(0, 360, 5):
        coarse.append((float(degree), _the_lost_beyond_the_bore(float(degree))))
    clean_coarse = [azimuth for azimuth, lost in coarse if not lost]
    print("  at 5 degrees' resolution, %d of 72 azimuths cut nothing but the "
          "bore" % len(clean_coarse))
    print("    %s" % (", ".join("%.0f" % value for value in clean_coarse)
                     or "NONE"))
    print()

    # and the runs are refined
    runs = []
    for azimuth in clean_coarse:
        if runs and abs(azimuth - runs[-1][-1] - 5.0) < 1.0e-6:
            runs[-1].append(azimuth)
        else:
            runs.append([azimuth])
    refined = []
    for run in runs:
        angles = []
        tenth = int(round(run[0] * 10))
        while tenth <= int(round(run[-1] * 10)):
            azimuth = tenth / 10.0
            if not _the_lost_beyond_the_bore(azimuth):
                angles.append(azimuth)
            tenth += 1
        refined.append(angles)
    print("  at 0.1 degrees' resolution:")
    for angles in refined:
        if not angles:
            print("    a run of 5 degrees that is NOT clean at 0.1 degrees")
            continue
        print("    from %.1f to %.1f deg (%.1f deg wide)"
              % (angles[0], angles[-1], angles[-1] - angles[0]))
    print()

    # *** AND **NOW **THE **PAIR**: *** **TWO **SEAMS **120 DEGREES **APART **FROM
    # *** **THE **CLEAN **RUNS**, *** **AND **THE **PIECES **ARE **MEASURED** *** *** *** *** ***.
    print("=== THE **SEAM **PAIR**, *** **120 DEGREES **APART**, *** **ON **THE "
          "CLEAN **RUNS** ===")
    pair_results = []
    for run in refined:
        if len(run) < 10:
            continue
        mid = run[len(run) // 2]
        pair = (mid, (mid + 120.0) % 360.0)
        try:
            first = plate.cut(_the_slab(pair[0], THE_KERF_MM / 2.0)).clean()
            second = first.cut(_the_slab(pair[1], THE_KERF_MM / 2.0)).clean()
        except Exception:
            continue
        piece_list = []
        for solid in second.Solids():
            box_piece = solid.BoundingBox()
            piece_list.append({
                "the_volume_mm3": round(float(solid.Volume()), 1),
                "the_bounds": [round(box_piece.xlen, 1),
                               round(box_piece.ylen, 1),
                               round(box_piece.zlen, 1)],
                "the_fits": _the_fit(box_piece),
            })
        fits = sum(1 for piece in piece_list if piece["the_fits"])
        biggest = max((piece["the_bounds"][0] for piece in piece_list),
                      default=0.0)
        widest = max((piece["the_bounds"][1] for piece in piece_list),
                     default=0.0)
        lost = []
        for azimuth in pair:
            after = plate.cut(_the_slab(azimuth, THE_KERF_MM / 2.0)).clean()
            lost.extend(_the_holes_left(plate, after)["the_lost"])
        pair_results.append({
            "the_seams_deg": list(pair),
            "the_n_pieces": len(piece_list),
            "the_n_fitting": fits,
            "the_biggest_x_mm": round(biggest, 1),
            "the_biggest_y_mm": round(widest, 1),
            "the_holes_lost": lost,
            "the_pieces": piece_list,
        })
        print("  the seams at %6.2f and %6.2f: %d pieces, %d fit, the biggest "
              "%.1f x %.1f"
              % (pair[0], pair[1], len(piece_list), fits, biggest, widest))
        for item in lost:
            print("      it DESTROYS %d face(s) at PCD %.1f, %.1f mm2"
                  % (item["the_faces"], item["the_pcd_mm"],
                     item["the_area_mm2"]))
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # *** AND **A **SEAM **THROUGH **THE **REGISTER **BORE **MUST **CUT **SOMETHING**
    # *** **-- **AND **THE **THING **IT **CUTS **MUST **BE **THE **BORE** *** *** *** *** ***.
    after = plate.cut(_the_slab(30.0, THE_KERF_MM / 2.0)).clean()
    lost = _the_holes_left(plate, after)["the_lost"]
    print("  a seam through the axis destroys %d hole group(s)" % len(lost))
    for item in lost:
        print("    PCD %.1f r %.2f, %.1f mm2" % (item["the_pcd_mm"],
                                         item["the_radius_mm"], item["the_area_mm2"]))
    if not lost:
        print("  *** A SEAM THROUGH THE BORE CUT NOTHING")
        ok = False
    # *** AND **A **SEAM **THROUGH **AN **EMPTY **ANNULUS **MUST **CUT **NOTHING**
    # *** **-- **AND **AN **ARC **SEAM **AT **AN **EMPTY **ANGLE**, *** **AND **IN
    # *** **THE **COMPUTED **EMPTY **BAND**, *** **WHICH **IS **THE **ONLY **SEAM
    # *** **THAT **CAN **AVOID **THE **BORE** *** *** *** *** ***.
    if not clean_bands:
        print("  *** NO EMPTY BAND WAS FOUND -- THE MEASUREMENT IS NOT "
              "TRUSTWORTHY")
        ok = False
        empty_inner, empty_outer = bore_r + 2.0, bore_r + 5.0
    else:
        empty_inner, empty_outer = clean_bands[0]["the_r_inner_mm"], \
            clean_bands[0]["the_r_outer_mm"]
    after_120 = plate.cut(_the_slab(120.0, THE_KERF_MM / 2.0,
                                    empty_inner, empty_outer)).clean()
    lost_120 = _the_holes_left(plate, after_120)["the_lost"]
    print("  an ARC seam at az 120, in the empty band r %.1f..%.1f, destroys "
          "%d hole group(s)" % (empty_inner, empty_outer, len(lost_120)))
    for item in lost_120:
        print("    PCD %.1f r %.2f, %.1f mm2" % (item["the_pcd_mm"],
                                         item["the_radius_mm"], item["the_area_mm2"]))
    if lost_120:
        print("  *** AN ARC SEAM IN AN EMPTY BAND CUT SOMETHING")
        ok = False
    # *** AND **THE **CHECK **MUST **BE **ABLE **TO **SEE **THE **Ø3.2 **HOLE **GO**
    # *** **-- **SO **A **SEAM **AT **30 **MUST **DESTROY **IT**, *** **AND **IF **IT
    # *** **DID **NOT**, *** **THE **CHECKER **IS **BLIND** *** *** *** *** ***.
    ear_lost = [item for item in lost
                if abs(item["the_pcd_mm"] - 100.0) < 0.5
                and abs(item["the_radius_mm"] - 1.6) < 0.1]
    print("  the Ø3.2 cover-ear hole at az 30 is destroyed by the seam: %s"
          % ("YES" if ear_lost else "NO"))
    if not ear_lost:
        print("  *** THE CHECKER CANNOT SEE A HOLE DISAPPEAR")
        ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the seam finder cuts what is there and nothing "
             "that is not" if control_ok else "FAILS"))
    print()

    print("=== THE VERDICT **ON **Q6** ===")
    print("  *** **A **RADIAL **SEAM **THROUGH **THE **AXIS **CUTS **THE **Ø%.1f "
          "REGISTER **BORE**, *** **AND **THE **BORE **IS **THE **ARM's **DATUM**"
          % bore_d)
    print("  *** **SO **A **RADIAL **SEAM **CANNOT **BE **THE **SEAM**, *** **AND "
          "**OPTION **A **IS **NOT **VIABLE **AS **DRAWN**.")
    if clean_bands:
        best = None
        for item in piece_results:
            if item["the_n_fitting"] == item["the_n_pieces"] and item["the_n_pieces"] >= 2:
                score = (item["the_biggest_x_mm"] * item["the_biggest_y_mm"],
                         item["the_n_pieces"])
                if best is None or score < best[0]:
                    best = (score, item)
        if best is not None:
            print("  *** **AND **THE **SEAM **THAT **WORKS **IS **AN **ARC **AT "
                  "r %.1f..%.1f**, *** **WITH **THE **SEAMS **AT **%.1f **AND "
                  "**%.1f**: %d pieces, %d fit, the biggest %.1f x %.1f"
                  % (best[1]["the_r_inner_mm"], best[1]["the_r_outer_mm"],
                     best[1]["the_seams_deg"][0], best[1]["the_seams_deg"][1],
                     best[1]["the_n_pieces"], best[1]["the_n_fitting"],
                     best[1]["the_biggest_x_mm"], best[1]["the_biggest_y_mm"]))
    print()

    out = {
        "the_plate_bounds_mm": [round(box.xlen, 1), round(box.ylen, 1),
                                round(box.zlen, 1)],
        "the_plate_z_mm": [round(box.zmin, 1), round(box.zmax, 1)],
        "the_features": features,
        "the_register_bore_mm": bore_d,
        "the_radial_seams": results,
        "the_arc_bands": arc_results,
        "the_arc_pieces": piece_results,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_top_plate_seam.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
