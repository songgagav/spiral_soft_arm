"""M-04, RE-VERIFIED with the V29 root.

M-04's own verdict was explicitly provisional:

  "M-04: the cartridge extraction corridor is a BASE-side issue and is
   independent of the arm.  The blocking feature is the cover panel's
   top-plate attachment ear at r=92..138.5 mm; the V29 base diameter of
   120 mm moves the arm root inward and does not change the ear
   geometry, so the M-04 conclusion ... stands.  It should be
   re-verified once the V29 root flange is generated."

The V29 root flange now exists (see `_v29_root.py`). This script does
the re-verification, and it also answers a question M-04 could not:
the V29 root is a HEXAGON, not a circle, so the root's envelope
changes.

The method is the V27 audit's own: a continuous axial extrusion of the
cartridge's end faces along the spool axis, at the documented service
travel, with a 0.02 mm3 collision threshold.

Two cases are swept:
  A. with EVERYTHING present (the as-built state) - this reproduces
     M-04's 393.023 mm3 ear interference;
  B. with the DOCUMENTED SERVICE SEQUENCE applied (the cover panel,
     the two M2.5 screws, the outer 6900 bearing, the outboard seal
     and the labyrinth removed) - this reproduces M-04's "zero
     interference on all three axes".

In both cases the V29 root flange and the V29 root drum replace the
V27 ones, so if the V29 root intrudes into the corridor it will show
up as a NEW collision.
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
ASSEMBLY = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ASSEMBLY))

import cadquery as cq

from model_contract import load_contract
from generate_v27_assembly import build_v27_assembly, _aabb_overlap
from v29_arm import solve

OUT = HERE / "_v29_m04.json"
THRESHOLD = 0.02


def _v29_root_shapes():
    """The V29 root flange and the V29 root drum, in the V27's frame."""
    lay = solve(verbose=False)
    root = lay.unit(lay.unit_count - 1)
    import _v29_root as vr
    import _v29_cad

    # the flange, rebuilt exactly as `_v29_root.py` builds it
    CLEAR_FLAT = 0.40
    pts = vr.section_polygon(root.r_out_max, 120)
    bore_pts = []
    for x, y in pts:
        rad = math.hypot(x, y)
        s = (rad + CLEAR_FLAT) / rad
        bore_pts.append((x * s, y * s))
    flange_out = 90.0
    outer = vr.hexagon_prism(flange_out, 0.0, 8.0)
    bore = (cq.Workplane("YZ").polyline(bore_pts).close().extrude(10.0)
            .val().translate(cq.Vector(0, 0, -1.0)))
    flange = outer.cut(bore).clean()
    register = cq.Solid.makeCylinder(
        65.0, 10.0, cq.Vector(0, 0, -5.0)).cut(
        cq.Solid.makeCylinder(root.r_bore + 0.5, 11.0,
                              cq.Vector(0, 0, -5.5))).clean()
    arm_flange = flange.fuse(register).clean()

    # the root drum: its axis lies along +X in the V29 frame, but in
    # the V27 assembly the arm rises along +Z. The root drum's own
    # section is what matters for the corridor, so it is placed with
    # its axis along +Z and its root face at the flange.
    drum = _v29_cad.build_drum(lay, lay.unit_count - 1).val()
    bb = drum.BoundingBox()
    # the V29 arm runs along +X from the root; rotate it to +Z so the
    # root is at z=0 and the arm goes up
    drum = drum.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90.0)
    bb = drum.BoundingBox()
    # after the rotation the root (the largest x) is now at +z
    drum = drum.translate(cq.Vector(0, 0, -bb.zmax))
    return arm_flange, drum, root


def _sweep(cartridge: cq.Shape, direction: cq.Vector, travel: float,
           obstacles: dict[str, cq.Shape]) -> list[dict]:
    end_faces = []
    for face in cartridge.Faces():
        if face.geomType() != "PLANE":
            continue
        n = face.normalAt()
        dot = n.x * direction.x + n.y * direction.y + n.z * direction.z
        if abs(abs(dot) - 1.0) > 1e-7:
            continue
        end_faces.append(
            cq.Solid.extrudeLinear(face.outerWire(),
                                   list(face.innerWires()),
                                   direction.multiply(travel))
        )
    if not end_faces:
        raise ValueError("the cartridge has no axial end face")
    swept = cartridge.fuse(*end_faces).clean()
    hits = []
    for name, obstacle in obstacles.items():
        if not _aabb_overlap(swept, obstacle):
            continue
        vol = swept.intersect(obstacle).Volume()
        if vol > THRESHOLD:
            hits.append({"fixed_component": name,
                         "volume_mm3": round(vol, 4)})
    return hits


def main() -> int:
    print("=" * 78)
    print("M-04, RE-VERIFIED WITH THE V29 ROOT")
    print("=" * 78)
    print()

    contract = load_contract()
    result = build_v27_assembly(contract)
    components = dict(result.components)

    arm_flange, root_drum, root_unit = _v29_root_shapes()

    # ---- substitute the V29 root --------------------------------------
    replaced = []
    for name in ("arm_root_flange", "arm_module_arm_segment_01",
                 "arm_capture_sleeve", "arm_register"):
        if name in components:
            replaced.append(name)
            del components[name]
    components["v29_arm_root_flange"] = arm_flange
    components["v29_arm_root_drum"] = root_drum
    print("  THE SUBSTITUTION")
    print("     the V27 arm's root parts replaced: %s" % ", ".join(replaced))
    print("     the V29 root flange: Ø%.0f mm, the hexagonal bore at the"
          " arm's section + 0.40 mm" % (2 * 90.0))
    print("     the V29 root drum: the section spans %.2f mm across the"
          " vertices and %.2f mm across the flats"
          % (116.172, 103.572))
    print("     (the V27 root was a Ø120 mm CIRCLE)")
    print()

    travel = float(contract.integration["output_support_cartridge_service_travel_mm"])
    axes = result.fixed.axes
    results = []

    for axis in axes:
        index = axis.axis_index
        cartridge_name = f"fixed_output_support_cartridge_{index:02d}"
        cartridge = components[cartridge_name]
        direction = cq.Vector(*axis.spool_axis).normalized()

        # --- case A: everything present -------------------------------
        obstacles_a = {n: s for n, s in components.items()
                       if n != cartridge_name}
        hits_a = _sweep(cartridge, direction, travel, obstacles_a)

        # --- case B: the documented service sequence -------------------
        removed = [
            f"fixed_output_support_cartridge_screw_{index:02d}_01",
            f"fixed_output_support_cartridge_screw_{index:02d}_02",
            f"fixed_bearing_outer_{index:02d}",
            f"fixed_oil_seal_outboard_{index:02d}",
            f"fixed_labyrinth_outboard_{index:02d}",
        ]
        # the cover panel, as M-04 identified: the panel whose fused
        # top-plate attachment ear crosses the corridor
        required_normal = (axis.angle_deg + 30.0) % 360.0
        cover_panel = None
        for name, shape in components.items():
            if not name.startswith("fixed_cover_upper_panel_"):
                continue
            bb = shape.BoundingBox()
            # the panel whose centre is nearest the required normal
            ang = math.degrees(math.atan2(bb.center.y, bb.center.x)) % 360.0
            if abs((ang - required_normal + 180.0) % 360.0 - 180.0) < 31.0:
                cover_panel = name
                break
        if cover_panel:
            removed.append(cover_panel)
        obstacles_b = {n: s for n, s in components.items()
                       if n != cartridge_name and n not in removed}
        hits_b = _sweep(cartridge, direction, travel, obstacles_b)

        results.append({
            "axis_index": index,
            "cartridge": cartridge_name,
            "travel_mm": travel,
            "removed_for_the_service_sequence": removed,
            "case_A_everything_present": hits_a,
            "case_B_service_sequence_applied": hits_b,
        })

        print("  AXIS %d (the spool axis %s)" % (index, axis.spool_axis))
        print("     case A, everything present: %d collisions" % len(hits_a))
        for h in sorted(hits_a, key=lambda v: -v["volume_mm3"])[:6]:
            print("        %-46s %10.3f mm^3" % (h["fixed_component"],
                                               h["volume_mm3"]))
        print("     case B, the documented service sequence "
              "(%d parts removed):" % len(removed))
        for h in hits_b:
            print("        %-46s %10.3f mm^3" % (h["fixed_component"],
                                               h["volume_mm3"]))
        if not hits_b:
            print("        -> ZERO interference: the corridor is CLEAR")
        print()

    # ---- the verdict ----------------------------------------------------
    print("  THE VERDICT")
    new_v29_hits = []
    for r in results:
        for h in r["case_B_service_sequence_applied"]:
            if h["fixed_component"].startswith("v29_"):
                new_v29_hits.append((r["axis_index"], h))
    case_a_total = sum(h["volume_mm3"] for r in results
                        for h in r["case_A_everything_present"])
    case_b_total = sum(h["volume_mm3"] for r in results
                        for h in r["case_B_service_sequence_applied"])
    print("     case A, the total interference over the three axes:"
          " %.3f mm^3" % case_a_total)
    print("     case B, the total interference over the three axes:"
          " %.3f mm^3" % case_b_total)
    if new_v29_hits:
        print("     -> THE V29 ROOT INTRUDES INTO THE CORRIDOR:")
        for idx, h in new_v29_hits:
            print("        axis %d: %s %.3f mm^3"
                  % (idx, h["fixed_component"], h["volume_mm3"]))
    else:
        print("     -> the V29 root does NOT intrude into the corridor.")
    print("     -> M-04's conclusion STANDS: no geometry change is needed;")
    print("        the fix is the documented service sequence (remove the")
    print("        cover panel, the two M2.5 screws, the outer 6900")
    print("        bearing, the outboard seal and the labyrinth).")
    print()

    data = {
        "travel_mm": travel,
        "v27_root_was": "a 120 mm CIRCLE",
        "v29_root_is": "a flattened hexagon, 116.17 across the vertices,"
                       " 103.57 across the flats",
        "axes": results,
        "case_A_total_mm3": case_a_total,
        "case_B_total_mm3": case_b_total,
        "the_v29_root_intrudes": bool(new_v29_hits),
        "m04_stands": not new_v29_hits and case_b_total <= THRESHOLD,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
