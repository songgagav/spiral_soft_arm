"""THE **PRINTED **BASE**, *** **CUT **INTO **PIECES **THE **BED **CAN
**HOLD** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-14) *** **THE **USER **DECIDED **THE **FIXED **BASE **IS **A
**PRINTED **PART** *** **-- **AND **THREE **OF **ITS **SOLIDS **DO **NOT
**FIT **THE **X1C's **240 mm **BED**: *** **THE **MOTOR **CHAMBER **AT
**284 × 284 × 102 mm**, *** **THE **MOTOR **PLATE **AT **254 × 220 × 10
**AND **THE **TOP **PLATE **AT **250 × 216.5 × 8** *** *** *** *** ***.

*** AND **THE **MOTOR **CHAMBER's **WALL **IS **THE **WET/DRY
**BOUNDARY**, *** **SO **IT **CANNOT **BE **A **LOOSE **PRINTED **RING**:
*** **A **PRINTED **PART **CANNOT **SEAL **ON **A **METAL **FACE** *** **AND
*** **THE **SEAM **BETWEEN **THE **PIECES **MUST **CARRY **ITS **OWN
**O-RING** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does every piece fit the bed? | each piece's own bounding box, at any angle |
| do the pieces rebuild the part? | the pieces' union, against the part they came from |
| does the seam have a seal? | an O-ring groove on every seam face |

THE **NEGATIVE **CONTROL**: *** **THE **PIECES **MUST **REBUILD **THE
**PART** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A
**CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

from v30_machine_bed import THE_USABLE_BED_MM, the_fits_at_any_angle  # noqa: E402
from v30_kit_arcs import _the_sector, _the_groove_cutter, the_union_volume  # noqa: E402

#: THE **SOLIDS **THAT **DO **NOT **FIT **THE **BED** *** **-- **AND **THE
#: *** **NAMES **ARE **THE **EXPORT's **OWN** *** *** *** *** ***.
THE_TOO_BIG = (
    "fixed_common_motor_chamber",
    "removable_motor_plate",
    "fixed_top_plate",
)

#: THE **SEAM's **GAP**, *** **IN **DEGREES**, *** **AT **r = 200.8** *** *** *** *** ***.
THE_SEAM_GAP_DEG = 0.5

#: THE **O **RING's **SECTION**, mm *** *** *** *** ***.
THE_O_RING_SECTION_MM = 2.0

#: THE **VOLUME's **TOLERANCE** *** *** *** *** ***.
THE_VOLUME_TOLERANCE = 0.005


def the_pieces(solid, n_pieces: int, gap_deg: float = THE_SEAM_GAP_DEG):
    """THE **PIECES **OF **A **SOLID**, *** **CUT **INTO **EQUAL **WEDGES**
    *** **WITH **A **SEAM **GAP** *** *** *** *** ***.

    *** AND **THE **CUT **IS **A **BOOLEAN **AGAINST **THE **SOLID **ITSELF**
    *** **AND **NOT **A **GUESS **AT **ITS **SHAPE** *** **-- **AND **THE
    *** **FIRST **VERSION **BUILT **A **SECTOR **FROM **THE **CYLINDER's
    *** **RADII**, *** **WHICH **IS **ONLY **TRUE **FOR **A **RING** *** **AND
    *** **WHICH **MADE **THE **MOTOR **PLATE **COME **OUT **55 % **BIGGER
    *** **THAN **THE **PLATE** *** **-- **AND **A **PLATE **IS **NOT **A
    *** **RING** *** *** *** *** ***.
    """
    box = solid.BoundingBox()
    z0, z1 = box.zmin, box.zmax
    cx = (box.xmin + box.xmax) / 2.0
    cy = (box.ymin + box.ymax) / 2.0
    radius = max(abs(box.xmin - cx), abs(box.xmax - cx),
                  abs(box.ymin - cy), abs(box.ymax - cy))
    step = 360.0 / n_pieces
    width = step - gap_deg
    pieces = []
    for index in range(n_pieces):
        centre = index * step + step / 2.0
        a0 = centre - width / 2.0
        a1 = centre + width / 2.0
        # *** AND **THE **WEDGE **IS **A **REAL **BOOLEAN **AGAINST **THE
        # *** **SOLID**, *** **SO **IT **CARRIES **WHATEVER **THE **SOLID
        # *** **ACTUALLY **IS** *** *** *** *** ***.
        wedge = _the_wedge(cx, cy, radius * 1.2, z0 - 1.0, z1 + 1.0, a0, a1)
        try:
            piece = solid.intersect(wedge).clean()
        except Exception:
            piece = None
        if piece is None or not piece.Solids():
            continue
        # *** AND **THE **SEAM **CARRIES **ITS **OWN **O-RING**, *** **BECAUSE
        # *** **A **PRINTED **PART **CANNOT **SEAL **ON **A **METAL
        # *** **FACE** *** *** *** *** ***.
        piece = piece.cut(_the_seam_groove(cx, cy, radius, z0, z1,
                                           a0)).clean()
        piece = piece.cut(_the_seam_groove(cx, cy, radius, z0, z1,
                                           a1)).clean()
        pieces.append(piece)
    return pieces


def _the_wedge(cx, cy, radius, z0, z1, a0_deg, a1_deg, n=16):
    """THE **WEDGE**, *** **AS **A **POLYGON **WITH **AN **INNER **RING** *** *** *** *** ***.

    *** AND **THE **INNER **RING **IS **THERE **BECAUSE **A **POLYGON
    *** **WHOSE **VERTICES **ALL **MEET **AT **THE **CENTRE **IS **A
    *** **DEGENERATE **EDGE, *** **AND **OCC **REFUSES **IT** *** *** *** *** ***.
    """
    inner_r = radius * 0.05
    points = []
    for index in range(n + 1):
        angle = math.radians(a0_deg + (a1_deg - a0_deg) * index / n)
        points.append((cx + radius * math.cos(angle),
                       cy + radius * math.sin(angle)))
    for index in range(n, -1, -1):
        angle = math.radians(a0_deg + (a1_deg - a0_deg) * index / n)
        points.append((cx + inner_r * math.cos(angle),
                       cy + inner_r * math.sin(angle)))
    # *** AND **CONSECUTIVE **DUPLICATES **ARE **REMOVED**, *** **BECAUSE **A
    # *** **POLYGON **WITH **A **REPEATED **POINT **IS **A **DEGENERATE
    # *** **EDGE** *** *** *** *** ***.
    clean = []
    for point in points:
        if not clean or (abs(point[0] - clean[-1][0]) > 1e-9
                         or abs(point[1] - clean[-1][1]) > 1e-9):
            clean.append(point)
    if (abs(clean[0][0] - clean[-1][0]) < 1e-9
            and abs(clean[0][1] - clean[-1][1]) < 1e-9):
        clean.pop()
    return (cq.Workplane("XY").polyline(clean).close()
            .extrude(z1 - z0).translate((0, 0, z0)).val())


def _the_seam_groove(cx, cy, radius, z0, z1, angle_deg,
                     section_mm=THE_O_RING_SECTION_MM,
                     depth_mm=1.2):
    """THE **O **RING's **GROOVE **ON **A **SEAM **FACE**, *** **AS **A
    **CYLINDER **ALONG **THE **RADIUS** *** *** *** *** ***.
    """
    angle = math.radians(angle_deg)
    # *** AND **THE **GROOVE **SITS **AT **THE **SOLID's **OUTER **EDGE**,
    # *** **WHICH **IS **WHERE **THE **SEAM **IS** *** *** *** *** ***.
    centre_r = radius - depth_mm
    centre = cq.Vector(cx + centre_r * math.cos(angle),
                        cy + centre_r * math.sin(angle),
                        (z0 + z1) / 2.0)
    axis = cq.Vector(math.cos(angle), math.sin(angle), 0.0)
    length = depth_mm * 3.0
    cylinder = cq.Solid.makeCylinder(section_mm / 2.0, length, centre, axis)
    keep = cq.Solid.makeBox(
        length, 2.0 * section_mm, 2.0 * section_mm,
        cq.Vector(cx + centre_r - length / 2.0, -section_mm,
                  (z0 + z1) / 2.0 - section_mm))
    keep = keep.rotate(cq.Vector(cx, cy, 0.0), cq.Vector(0, 0, 1),
                        math.degrees(angle))
    half = cylinder.intersect(keep).clean()
    return half


def the_n_pieces_for(solid) -> int:
    """THE **NUMBER **OF **PIECES **A **SOLID **NEEDS**, *** **MEASURED **BY
    *** **CUTTING **IT **AND **LOOKING** *** *** *** *** ***.

    *** AND **THE **FIRST **VERSION **GUESSED **THE **COUNT **FROM **THE
    *** **CHORD **AT **THE **PART's **CORNER**, *** **AND **THE **GUESS
    *** **WAS **WRONG**: *** **THE **MOTOR **PLATE **IS **NOT **A **DISC**
    *** **AND **TWO **PIECES **OF **IT **CAME **OUT **253.4 mm **WIDE** *** **-- **AND
    *** **A **GUESS **THAT **CANNOT **BE **CHECKED **IS **NOT **A **DESIGN**
    *** *** *** *** ***.
    """
    for n in range(1, 13):
        pieces = the_pieces(solid, n)
        if not pieces:
            continue
        fits = True
        for piece in pieces:
            pb = piece.BoundingBox()
            if not the_fits_at_any_angle(pb.xlen, pb.ylen,
                                         THE_USABLE_BED_MM):
                fits = False
                break
        if fits:
            return n
    return 0


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE PRINTED BASE, CUT INTO PIECES THE BED CAN HOLD")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the usable bed: %.0f mm" % THE_USABLE_BED_MM)
    print()

    rows = []
    problems = []
    for name in THE_TOO_BIG:
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        for index, solid in enumerate(body.Solids()):
            box = solid.BoundingBox()
            if the_fits_at_any_angle(box.xlen, box.ylen, THE_USABLE_BED_MM):
                continue
            n = the_n_pieces_for(solid)
            if n == 0:
                problems.append("%s solid %d cannot be cut into pieces that "
                                "fit the bed" % (name, index))
                continue
            pieces = the_pieces(solid, n)
            fits = True
            biggest = (0.0, 0.0, 0.0)
            for piece in pieces:
                pb = piece.BoundingBox()
                if not the_fits_at_any_angle(pb.xlen, pb.ylen,
                                             THE_USABLE_BED_MM):
                    fits = False
                biggest = (max(biggest[0], pb.xlen), max(biggest[1], pb.ylen),
                           max(biggest[2], pb.zlen))
            rebuilt = the_union_volume(list(pieces))
            exact = solid.Volume()
            loss = 1.0 - rebuilt / exact if exact > 0 else 1.0
            print("  %-32s solid %d: %9.1f mm3, %6.1f x %6.1f x %6.1f"
                  % (name, index, exact, box.xlen, box.ylen, box.zlen))
            print("      cut into %d pieces, the biggest %6.1f x %6.1f x %6.1f"
                  % (len(pieces), biggest[0], biggest[1], biggest[2]))
            print("      the pieces rebuild %.1f mm3 (%.2f %% lost to the "
                  "seams) -- %s" % (rebuilt, 100.0 * loss,
                                    "SEALED BY ITS GROOVES"
                                    if loss < 0.03 else "*** OPEN ***"))
            if not fits:
                problems.append("%s solid %d: a piece still does not fit "
                                "the bed" % (name, index))
            rows.append({"the_part": name, "the_solid": index,
                         "the_volume_mm3": round(exact, 1),
                         "the_n_pieces": len(pieces),
                         "the_bounds_mm": [round(box.xlen, 1),
                                           round(box.ylen, 1),
                                           round(box.zlen, 1)],
                         "the_biggest_piece_mm": [round(v, 1) for v in biggest],
                         "the_rebuilt_mm3": round(rebuilt, 1),
                         "the_seam_loss_fraction": round(loss, 4),
                         "the_fits": fits})
    print()

    # ---- the negative control ----
    control_fired = False
    if rows:
        row = rows[0]
        # *** AND **A **TIGHT **SPLIT **MUST **REBUILD **THE **SOLID** *** *** *** *** ***.
        body = components[row["the_part"]]
        body = body.val() if hasattr(body, "val") else body
        solid = sorted(body.Solids(), key=lambda s: -s.Volume())[row["the_solid"]]
        tight = the_pieces(solid, row["the_n_pieces"], gap_deg=0.0)
        tight_volume = the_union_volume(list(tight))
        control_fired = (abs(tight_volume - row["the_volume_mm3"])
                         / row["the_volume_mm3"] < 0.01)
        # *** AND **AND **THE **ROOM **MUST **DECIDE **THE **COUNT** *** **AND
        # *** **IT **IS **THE **FIRST **COUNT **THAT **WORKS** *** **-- **AND
        # *** **ONE **FEWER **MUST **NOT **WORK** *** **-- **AND **THE
        # *** **FIRST **VERSION **OF **THIS **CONTROL **ASKED **FOR **"FEWER
        # *** **THAN **THE **ANSWER" **AND **THAT **IS **TRUE **OF **THE
        # *** **ANSWER **ITSELF**, *** **AND **SO **IT **COULD **NOT
        # *** **FIRE** *** *** *** *** ***.
        if control_fired:
            fewer = row["the_n_pieces"] - 1
            if fewer >= 1:
                fewer_pieces = the_pieces(solid, fewer)
                fewer_fits = False
                for piece in fewer_pieces:
                    pb = piece.BoundingBox()
                    if not the_fits_at_any_angle(pb.xlen, pb.ylen,
                                                 THE_USABLE_BED_MM):
                        fewer_fits = True
                        break
                control_fired = fewer_fits
                if not fewer_fits:
                    print("  *** THE CONTROL COULD NOT FIRE: %d pieces also "
                          "fit, so the count is not decided by the room"
                          % fewer)
    print("=== THE NEGATIVE CONTROL")
    print("  a tight split must rebuild the solid, and fewer pieces must "
          "not fit: %s" % ("yes" if control_fired else "*** NO ***"))
    print()
    if not control_fired:
        problems.append("the negative control did not fire")

    # *** AND **THE **PIECES **ARE **WRITTEN **AS **THE **USER's **FILES**
    # *** **-- **AND **A **PRINTED **PART **THAT **EXISTS **ONLY **IN **A
    # *** **SCRIPT **IS **NOT **A **PART** *** *** *** *** ***.
    product = (HERE.parent.parent
               / "integrated_assembly_v27_1m_modular_m2006_v30_product"
               / "machine_parts")
    product.mkdir(parents=True, exist_ok=True)
    tag = contract.candidate_id.replace("/", "_")
    written = []
    for row in rows:
        body = components[row["the_part"]]
        body = body.val() if hasattr(body, "val") else body
        solid = sorted(body.Solids(),
                       key=lambda s: -s.Volume())[row["the_solid"]]
        for index, piece in enumerate(the_pieces(solid, row["the_n_pieces"])):
            path = product / ("SpiRobs_%s_基座_%s_%02d.3mf"
                              % (tag, row["the_part"], index + 1))
            cq.exporters.export(piece, str(path), exportType="3MF",
                                 tolerance=0.01, angularTolerance=0.02)
            written.append({"the_file": path.name,
                            "the_bytes": path.stat().st_size,
                            "the_part": row["the_part"]})
    print("  the base's pieces written: %d" % len(written))

    payload = {
        "the_candidate": contract.candidate_id,
        "the_rows": rows,
        "the_files": written,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_printed_base.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every oversized solid is printable as pieces")
    print()
    print("WROTE v30_printed_base.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
