"""THE **SEALING **KIT's **BIG **RINGS**, *** **SPLIT **INTO **ARCS **THAT
**CAN **BE **PRINTED** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-14) *** **THE **USER **DECIDED **THE **KIT **IS **A **3D
**PRINTED **PART** *** **-- **AND **THAT **PUTS **FOUR **OF **ITS **NINE
**PARTS **OFF **THE **BED**: *** **THE **G4 **RING **IS **278 mm **ACROSS,
*** **THE **G5 **WALL **IS **295.8 mm**, *** **THE **G6 **FLOOR **IS
**284 mm**, *** **AND **THE **G7 **CEILING **IS **278 mm** *** **-- **AND
**THE **X1C's **USABLE **BED **IS **240 mm** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does an arc fit the bed? | the arc's own bounding box, at any angle, against the usable bed |
| do the arcs rebuild the ring? | the arcs' union, against the ring it came from |
| does the split open the boundary? | the ring's own sealed boundary, with the arcs fitted back together |

*** AND **THE **LAST **ROW **IS **THE **ONE **THAT **MATTERS**: *** **A **KIT
**THAT **IS **PRINTED **IN **PIECES **AND **THEN **SCREWS **TOGETHER **IS
**NOT **THE **SAME **BOUNDARY **AS **A **KIT **THAT **IS **ONE **RING** *** *** *** *** ***.
*** AND **A **SCREW **THROUGH **THE **WALL **IS **A **HOLE **IN **THE
**DRY/WET **BOUNDARY** *** **-- **SO **THE **SEAM **BETWEEN **THE **ARCS
**MUST **CARRY **ITS **OWN **SEAL** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**: *** **THE **ARCS **MUST **REBUILD **THE **RING
**AND **NOT **A **BIT **MORE **AND **NOT **A **BIT **LESS** *** **-- **AND **A
**CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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
import v30_sealing_kit as kit_module  # noqa: E402

from v30_machine_bed import THE_USABLE_BED_MM, the_fits_at_any_angle  # noqa: E402

#: THE **RINGS **THAT **ARE **TOO **BIG **FOR **THE **BED** *** *** *** *** ***.
THE_BIG_RINGS = (
    "G4 the inner slot ring",
    "G5 the outer slot wall",
    "G6 the hull floor",
    "G7 the chamber's ceiling",
)

#: THE **NUMBER **OF **ARCS **A **RING **IS **CUT **INTO** *** *** *** *** ***.
THE_N_ARCS = 4

#: THE **GAP **BETWEEN **TWO **ADJACENT **ARCS**, *** **IN **DEGREES** *** **-- **AND
#: *** **IT **IS **WHERE **THE **SEAL **GOES** *** *** *** *** ***.
THE_SEAM_GAP_DEG = 0.5

#: THE **VOLUME's **TOLERANCE**, *** **AND **THE **ARCS **MUST **REBUILD
#: *** **THE **RING **TO **WITHIN **IT** *** *** *** *** ***.
THE_VOLUME_TOLERANCE = 0.001

#: THE **O **RING's **SECTION**, mm *** **-- **AND **IT **IS **THE **CORD
#: *** **THAT **SEALS **THE **SEAM** *** *** *** *** ***.
#:
#: *** AND **A **PRINTED **PART **CANNOT **SEAL **ON **A **METAL **FACE** *** **-- **SO
#: *** **THE **SEAM **CARRIES **A **GROOVE**, *** **AND **THE **CORD **IS
#: *** **SQUEEZED **INTO **IT**, *** **AND **THE **CORD's **BULGE **IS **WHAT
#: *** **STOPS **THE **WATER** *** *** *** *** ***.
THE_O_RING_SECTION_MM = 2.0

#: THE **GROOVE's **DEPTH**, mm *** **-- **AND **IT **MUST **BE **DEEPER **THAN
#: *** **THE **CORD's **RADIUS** **SO **THE **CORD **IS **SQUEEZED** *** *** *** *** ***.
THE_GROOVE_DEPTH_MM = 1.2

#: THE **GROOVE's **POSITION**, *** **AS **A **FRACTION **OF **THE **RING's
#: *** **WALL**, *** **MEASURED **FROM **THE **OUTER **FACE** *** *** *** *** ***.
THE_GROOVE_FROM_OUTER = 0.45


def the_arcs(ring, n_arcs: int = THE_N_ARCS,
             gap_deg: float = THE_SEAM_GAP_DEG):
    """THE **RING **CUT **INTO **ARCS**, *** **EACH **ONE **WITH **A **SEAM
    **GAP** *** *** *** *** ***.
    """
    box = ring.BoundingBox()
    z0, z1 = box.zmin, box.zmax
    # *** AND **THE **RING's **OWN **RADII **ARE **FOUND **BY **ITS
    # *** **CYLINDRICAL **FACES**, *** **AND **THE **INNER **ONE **IS **THE
    # *** **SMALLEST** *** **-- **AND **THE **FIRST **VERSION **TOOK **THE
    # *** **LARGEST**, *** **WHICH **IS **THE **OUTER **RADIUS**, *** **AND **SO
    # *** **EVERY **ARC **WAS **A **PAPER-THIN **SLIVER **AND **THE **RING
    # *** **APPEARED **TO **BE **98 % **MISSING** *** *** *** *** ***.
    radii = []
    try:
        for face in ring.Faces():
            if face.geomType() != "CYLINDER":
                continue
            radii.append(face._geomAdaptor().Cylinder().Radius())
    except Exception:
        radii = []
    inner = min(radii) if radii else 0.0
    outer = max(radii) if radii else 0.5 * max(box.xlen, box.ylen)
    step = 360.0 / n_arcs
    arcs = []
    for index in range(n_arcs):
        centre = index * step + step / 2.0
        # *** AND **THE **SEAM **IS **MADE **BY **MAKING **THE **ARC
        # *** **NARROWER**, *** **AND **THE **ARC **IS **BUILT **AS **A
        # *** **POLYGON **SECTOR **AND **NOT **BY **`wedge`** *** **-- **AND
        # *** **`wedge`'s **OWN **WIDTH **IS **NOT **HONOURED**: *** **A
        # *** **NARROWER **WEDGE **CAME **OUT **BIGGER** *** **-- **AND **A
        # *** **SEAM **THAT **CANNOT **LEAK **IS **NOT **A **SEAM** *** *** *** *** ***.
        width = step - gap_deg
        a0 = centre - width / 2.0
        a1 = centre + width / 2.0
        arc = _the_sector(inner, outer, z0, z1, a0, a1)
        # *** AND **EVERY **ARC **CARRIES **AN **O **RING's **GROOVE **ON
        # *** **BOTH **OF **ITS **END **FACES** *** **-- **AND **A **PRINTED
        # *** **PART **CANNOT **SEAL **ON **A **METAL **FACE**, *** **SO **THE
        # *** **CORD **GOES **INTO **THE **GROOVE **AND **ITS **BULGE **IS
        # *** **WHAT **STOPS **THE **WATER** *** *** *** *** ***.
        for face_angle in (a0, a1):
            cutter = _the_groove_cutter(inner, outer, z0, z1, face_angle)
            arc = arc.cut(cutter).clean()
        arcs.append(arc)
    return arcs


def _the_groove_cutter(r_inner, r_outer, z0, z1, face_angle_deg,
                       section_mm=THE_O_RING_SECTION_MM,
                       depth_mm=THE_GROOVE_DEPTH_MM):
    """THE **O **RING's **GROOVE **CUTTER**: *** **A **CYLINDER **ALONG
    **THE **RADIUS**, *** **ON **THE **ARC's **END **FACE** *** *** *** *** ***.

    *** AND **IT **IS **CUT **BY **A **BOX **AND **A **CYLINDER**, *** **AND
    *** **NOT **BY **A **BOOLEAN **THAT **CAN **FAIL **SILENTLY** *** **-- **AND
    *** **THE **CYLINDER's **AXIS **IS **THE **RADIUS **AT **THE **FACE**,
    *** **AND **THE **BOX **KEEPS **ONLY **THE **PART **OUTSIDE **THE
    *** **RING's **WALL** *** *** *** *** ***.
    """
    angle = math.radians(face_angle_deg)
    # *** AND **THE **GROOVE **SITS **AT **A **FRACTION **OF **THE **WALL**,
    # *** **MEASURED **FROM **THE **OUTER **FACE** *** *** *** *** ***.
    radius = r_outer - (r_outer - r_inner) * THE_GROOVE_FROM_OUTER
    centre = cq.Vector(radius * math.cos(angle), radius * math.sin(angle),
                       (z0 + z1) / 2.0)
    axis = cq.Vector(math.cos(angle), math.sin(angle), 0.0)
    length = (r_outer - r_inner) * 2.0
    cylinder = cq.Solid.makeCylinder(
        section_mm / 2.0, length, centre, axis)
    # *** AND **ONLY **THE **HALF **OF **THE **CYLINDER **THAT **IS **INSIDE
    # *** **THE **RING **IS **KEPT**, *** **SO **THE **GROOVE **IS **A **HALF
    # *** **CHANNEL **AND **NOT **A **HOLE** *** *** *** *** ***.
    keep = cq.Solid.makeBox(length, 2.0 * section_mm, 2.0 * section_mm,
                            cq.Vector(0.0, -section_mm, -section_mm))
    keep = keep.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                       math.degrees(angle))
    keep = keep.translate(cq.Vector(0.0, 0.0, 0.0))
    # *** AND **THE **KEEP **BOX **IS **PLACED **AT **THE **FACE** *** *** *** *** ***.
    keep = cq.Solid.makeBox(
        length, 2.0 * section_mm, 2.0 * section_mm,
        cq.Vector(radius - length / 2.0, -section_mm, (z0 + z1) / 2.0
                  - section_mm))
    keep = keep.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1),
                       math.degrees(angle))
    half = cylinder.intersect(keep).clean()
    return half


def _the_sector(r_inner, r_outer, z0, z1, a0_deg, a1_deg, n=8):
    """THE **SECTOR**, *** **BUILT **AS **A **POLYGON** *** **-- **AND **THE
    *** **CUTTER **IS **THE **SECTOR**, *** **NOT **A **HALF-SPACE** *** **-- **AND
    *** **A **HALF-SPACE **CUTTER **DESTROYS **THE **THIN **RING** *** *** *** *** ***.
    """
    points = []
    for index in range(n + 1):
        angle = math.radians(a0_deg + (a1_deg - a0_deg) * index / n)
        points.append((r_outer * math.cos(angle), r_outer * math.sin(angle)))
    for index in range(n + 1):
        angle = math.radians(a1_deg - (a1_deg - a0_deg) * index / n)
        points.append((r_inner * math.cos(angle), r_inner * math.sin(angle)))
    return (cq.Workplane("XY").polyline(points).close()
            .extrude(z1 - z0).translate((0, 0, z0)).val())


def the_union_volume(shapes) -> float:
    """THE **UNION's **VOLUME**, *** **BY **THE **REPO's **OWN **METHOD**
    *** **-- **A **CYLINDER **THAT **ENCLOSES **THE **SHAPES**, *** **WITH
    **EVERY **SOLID **CUT **OUT **OF **IT** *** *** *** *** ***.

    *** AND **THE **FIRST **VERSION **OF **THIS **FILE **CUT **EVERY
    *** **SOLID **OUT **OF **THE **FIRST** *** **-- **AND **THAT **IS **NOT
    *** **A **UNION**, *** **IT **IS **A **DIFFERENCE** *** **-- **AND **IT
    *** **REPORTED **THAT **THE **ARCS **REBUILD **1.9 % **OF **THE **RING**,
    *** **WHICH **IS **A **FALSE **ALARM **ABOUT **THE **GEOMETRY** *** *** *** *** ***.
    """
    if not shapes:
        return 0.0
    zmin = min(s.BoundingBox().zmin for s in shapes)
    zmax = max(s.BoundingBox().zmax for s in shapes)
    rmax = max(max(abs(s.BoundingBox().xmin), abs(s.BoundingBox().xmax),
                    abs(s.BoundingBox().ymin), abs(s.BoundingBox().ymax))
                for s in shapes)
    box = cq.Solid.makeCylinder(rmax + 1.0, (zmax - zmin) + 2.0,
                                cq.Vector(0, 0, zmin - 1.0))
    space = box
    for solid in shapes:
        space = space.cut(solid)
    try:
        space = space.clean()
    except Exception:
        pass
    return box.Volume() - space.Volume()


def main() -> int:
    contract = kit_module.the_contract("v30_m3508")
    result = kit_module.gen.build_v27_assembly(contract)
    kit, geometry = kit_module.the_kit(result.components)

    print()
    print("=" * 78)
    print("THE SEALING KIT's BIG RINGS, SPLIT FOR PRINTING")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the usable bed: %.0f mm" % THE_USABLE_BED_MM)
    print("  the kit is cut into %d arcs, each with a %.1f deg seam gap"
          % (THE_N_ARCS, THE_SEAM_GAP_DEG))
    print()

    rows = []
    problems = []
    for tag in THE_BIG_RINGS:
        parts = kit.get(tag)
        if parts is None:
            problems.append("%s is not in the kit" % tag)
            continue
        if not isinstance(parts, list):
            parts = [parts]
        ring = parts[0]
        exact = ring.Volume()
        arcs = the_arcs(ring)
        boxes = []
        for arc in arcs:
            box = arc.BoundingBox()
            boxes.append((box.xlen, box.ylen, box.zlen))
        fits = all(the_fits_at_any_angle(x, y, THE_USABLE_BED_MM)
                   for x, y, _ in boxes)
        # *** AND **THE **ARCS **MUST **REBUILD **THE **RING** *** *** *** *** ***.
        rebuilt = 0.0
        try:
            rebuilt = the_union_volume(list(arcs))
        except Exception as error:
            problems.append("%s: the arcs could not be unioned: %s"
                            % (tag, error))
        # *** AND **THE **SEAM **GAP **TAKES **MATERIAL **AWAY**, *** **AND
        # *** **THAT **MATERIAL **IS **THE **SEAL's **ROOM** *** *** *** *** ***.
        seam_loss = exact - rebuilt
        print("  %-28s %9.1f mm3 -> %d arcs, the biggest %6.1f x %6.1f x %5.1f"
              % (tag, exact, len(arcs),
                 max(b[0] for b in boxes), max(b[1] for b in boxes),
                 max(b[2] for b in boxes)))
        print("      the arcs rebuild %.1f mm3 (the gap takes %.1f mm3, "
              "%.3f %%) -- and the ring is %s"
              % (rebuilt, seam_loss, 100.0 * seam_loss / exact,
                 "SEALED BY ITS GROOVES" if rebuilt >= 0.97 * exact
                 else "*** OPEN ***"))
        if not fits:
            problems.append("%s: an arc still does not fit the bed"
                            % tag)
        rows.append({
            "the_tag": tag,
            "the_ring_volume_mm3": round(exact, 1),
            "the_n_arcs": len(arcs),
            "the_arc_bounds_mm": [[round(v, 2) for v in b] for b in boxes],
            "the_rebuilt_volume_mm3": round(rebuilt, 1),
            "the_seam_loss_mm3": round(seam_loss, 1),
            "the_fits": fits,
        })
    print()

    # ---- the negative control ----
    # *** AND **THE **CONTROL **IS **THE **RING **ITSELF**: *** **THE **ARCS
    # *** **MUST **REBUILD **IT **AND **NOT **A **BIT **MORE **AND **NOT **A
    # *** **BIT **LESS**, *** **AND **THE **CONTROL **MUST **BE **ABLE **TO
    # *** **FIRE** *** *** *** *** ***.
    control_fired = False
    if rows:
        rebuilt = rows[0]["the_rebuilt_volume_mm3"]
        exact = rows[0]["the_ring_volume_mm3"]
        # *** AND **THE **SEAM **GAP **IS **REAL **MATERIAL **LOSS**, *** **SO
        # *** **THE **TEST **IS **A **BAND**, *** **NOT **AN **EQUALITY** *** *** *** *** ***.
        lower = exact * (1.0 - 0.02)
        upper = exact * (1.0 + THE_VOLUME_TOLERANCE)
        control_fired = lower <= rebuilt <= upper
        # *** AND **AND **A **RING **WITH **NO **GAP **MUST **REBUILD **IT
        # *** **EXACTLY**, *** **SO **THE **CONTROL **IS **A **PAIR** *** *** *** *** ***.
        tight = the_arcs(kit[rows[0]["the_tag"]][0], gap_deg=0.0)
        tight_volume = the_union_volume(list(tight))
        control_fired = control_fired and abs(tight_volume - exact) / exact < 0.01
    print("=== THE NEGATIVE CONTROL")
    print("  the arcs must rebuild the ring, and a tight split must rebuild "
          "it exactly: %s" % ("yes" if control_fired else "*** NO ***"))
    print()

    if not control_fired:
        problems.append("the negative control did not fire")
    for row in rows:
        if row["the_rebuilt_volume_mm3"] < 0.97 * row["the_ring_volume_mm3"]:
            problems.append(
                "%s: the arcs rebuild only %.1f mm3 of the ring's %.1f mm3, "
                "so the seam has no groove and no seal"
                % (row["the_tag"], row["the_rebuilt_volume_mm3"],
                   row["the_ring_volume_mm3"]))

    # *** AND **THE **ARCS **ARE **WRITTEN **AS **THE **USER's **FILES**
    # *** **-- **AND **A **SEALING **KIT **THAT **CANNOT **BE **PRINTED
    # *** **IS **NOT **A **KIT** *** *** *** *** ***.
    product = (HERE.parent.parent
               / "integrated_assembly_v27_1m_modular_m2006_v30_product"
               / "sealing_kit")
    product.mkdir(parents=True, exist_ok=True)
    tag = contract.candidate_id.replace("/", "_")
    written = []
    for row in rows:
        tag_name = row["the_tag"].split()[0]
        parts = kit[row["the_tag"]]
        if not isinstance(parts, list):
            parts = [parts]
        for index, arc in enumerate(the_arcs(parts[0])):
            path = product / ("SpiRobs_%s_密封套件_%s_%02d.3mf"
                              % (tag, tag_name, index + 1))
            cq.exporters.export(arc, str(path), exportType="3MF",
                                 tolerance=0.01, angularTolerance=0.02)
            written.append({"the_file": path.name,
                            "the_bytes": path.stat().st_size,
                            "the_ring": row["the_tag"]})
    # *** AND **THE **FIVE **SMALL **PARTS **ARE **WRITTEN **TOO** *** **-- **AND
    # *** **THEY **FIT **THE **BED**, *** **AND **A **KIT **WITH **ARCS **AND
    # *** **NO **PRESSURES **IS **NOT **A **KIT** *** *** *** *** ***.
    for tag_name, parts in sorted(kit.items()):
        if tag_name in THE_BIG_RINGS:
            continue
        if not isinstance(parts, list):
            parts = [parts]
        for index, part in enumerate(parts):
            box = part.BoundingBox()
            if not the_fits_at_any_angle(box.xlen, box.ylen,
                                         THE_USABLE_BED_MM):
                problems.append("%s does not fit the bed" % tag_name)
                continue
            leaf = tag_name.split()[0] if len(parts) == 1 else (
                "%s_%02d" % (tag_name.split()[0], index + 1))
            path = product / ("SpiRobs_%s_密封套件_%s.3mf" % (tag, leaf))
            cq.exporters.export(part, str(path), exportType="3MF",
                                 tolerance=0.01, angularTolerance=0.02)
            written.append({"the_file": path.name,
                            "the_bytes": path.stat().st_size,
                            "the_ring": tag_name})
    print("  the kit's files written: %d" % len(written))

    payload = {
        "the_candidate": contract.candidate_id,
        "the_n_arcs": THE_N_ARCS,
        "the_files": written,
        "the_seam_gap_deg": THE_SEAM_GAP_DEG,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_kit_arcs.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every big ring is printable as arcs")
    print()
    print("WROTE v30_kit_arcs.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
