"""EXPORT THE V29 ASSEMBLY TO STEP, FOR SOLIDWORKS.

WHY
---
The user wants to see the LATEST model in SolidWorks, and the file
that was open in SW was the V27's -- the one whose arm is a spiral
whose profile is REVOLVED WHOLE around its axis, which is exactly
the construction the project ruled out.

So this exports the V29: a straight tapered cone of 42 barrel drums
on a separate elastic core, each drum's section the author's own
MEASURED flattened hexagon (the vertices at r = 60 mm, the flats at
r = 28.5 mm, the long flats at 60/180/300 deg).

WHAT IS WRITTEN
----------------
  * `SpiRobs_v29_1m模块化总装.step` -- the whole assembly,
  * `SpiRobs_v29_1m_臂体五段.step`   -- the five print segments,
  * `SpiRobs_v29_弹性芯轴.step`      -- the elastic core.

THE FRAMES
----------
The V29's drums are lofted along X with their section in the YZ
plane; the root interface, the drive and the base are built along Z
with their section in the XY plane. So the ARM is rotated by
**-120 deg about (1, 1, 1)**, which maps X->Z (the drum's axis onto
the root's axis), Y->X and Z->Y (the section onto the root's
section, with the angles preserved).

THE ARM RUNS UPWARD
--------------------
The arm runs from the TIP (x = 0) to the ROOT (x = 1000), and x
maps to +z. So after the rotation the root is at the top and the tip
at the bottom -- and the whole arm is then shifted so that its ROOT
END sits at z = 0, at the flange.

That is the same way the V27's arm sits: its root is at z = 0, at
the flange, and its tip is at z = 1000.

**NO 180 deg TURN IS NEEDED, AND ADDING ONE WOULD BE WRONG.** It
would send the arm's azimuths from {0,120,240} to {0,240,120} -- the
same set, so the section would LOOK right -- but it would also send
the arm downward and put the root's end face 1000 mm below the
flange. An earlier version of this script did exactly that, and the
result looked plausible in a section view.

THE SIZES
---------
The V29's arm is 1000 mm long and its root is 120 mm across. The
whole assembly is therefore about 1200 mm tall and 250 mm wide, so
it will NOT fit on a 250 mm bed -- but it is a reference model, not a
print. The five print segments are the ones that get printed, and
each is written to its own file.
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
OUT_DIR = HERE.parent
OUT_DIR.mkdir(exist_ok=True)

#: the rotation that takes the V29's drums (axis X, section YZ) into
#: the assembly's frame (axis Z, section XY), with the arm standing
#: UP from the flange.
#:
#: It is two rotations, applied in this order:
#:
#:   1. **-120 deg about (1, 1, 1)**. This is the one that carries the
#:      section across: it maps X -> Z, Y -> X and Z -> Y, so the
#:      drum's axis lies on the root's axis and the section's angles
#:      are preserved exactly -- 0 -> 0, 60 -> 60, 120 -> 120, and so
#:      on.
#:
#:   2. **180 deg about X**. This flips the arm over, so that it
#:      stands UP from the flange instead of hanging down through the
#:      base.
#:
#: WHY THE FLIP IS SAFE. The flip reverses the section's azimuth: 0
#: -> 0, 60 -> 300, 120 -> 240, 180 -> 180, 240 -> 120, 300 -> 60.
#: The VERTICES at {0, 120, 240} map to {0, 240, 120} -- the same set
#: -- and the FLATS at {60, 180, 300} map to {300, 180, 60} -- the
#: same set. So the three tendons' azimuths, the cable bores and the
#: lock pin's position are all unchanged. The section is not
#: symmetric, but it is symmetric under this particular flip.
#:
#: The alternatives do NOT work:
#:   * +120 deg about (1, 1, 1) maps X -> Y, not Z.
#:   * 180 deg about Y maps the vertices to {180, 60, 300} -- the
#:     FLATS' set. That would put the tendons on the flats, which is
#:     a different machine.
#:
#: The net effect: X -> -Z, so the arm's TIP (x = 0) lands at the top
#: and its ROOT (x = 1000) at the bottom, and the arm is then shifted
#: so that its root end sits at z = 0, at the flange.
ARM_ROTATION_FIRST = ((1.0, 1.0, 1.0), -120.0)
ARM_ROTATION_SECOND = ((1.0, 0.0, 0.0), 180.0)
ARM_ROTATION = (1.0, 1.0, 1.0)
ARM_ROTATION_DEG = -120.0

#: the cache of the built drums, in BREP. The drums are the whole
#: cost -- 42 lofts of 2100 faces each -- and they do not change
#: between exports, so they are cached on disk.
CACHE_DIR = HERE / "_v29_cache"


def the_cached_drum(v29_cad, layout, j: int):
    """One drum, cached on disk.

    THE DRUMS ARE THE WHOLE COST. Building the 42 lofts takes about
    ten minutes, and an export that changes nothing but the file
    format should not pay that again. The BREP is OCCT's native
    format: it round-trips exactly, and it is about 1/40 the size of
    the STEP.

    *** THE CACHE IS THE CAD's CACHE, AND IT IS KEYED THE SAME WAY. ***
    This used to build its own path, `drum_%02d.brep`, keyed on the
    drum's INDEX alone -- which is exactly the defect that was just
    fixed in `_v29_cad.py`: a geometry change left the old file in
    place and the export silently used the OLD drum. **So the export
    now asks the CAD for the cache's name**, and the CAD's own
    signature decides it. One cache, one key, one truth.
    """
    CACHE_DIR.mkdir(exist_ok=True)
    # *** THE LAYOUT GOES INTO THE SIGNATURE. *** The CAD's key now
    # covers each unit's length, bore and outer radius as well as the
    # shape constants, because the drum is lofted BETWEEN the layout's
    # numbers. Calling `_drum_signature()` with no layout -- as this
    # did -- would ask for the OLD, layout-free key and find the
    # stale files, or none.
    path = CACHE_DIR / ("drum_%02d_%s.brep"
                        % (j, v29_cad._drum_signature(layout)))
    if path.exists():
        try:
            import cadquery as cq
            # `importBrep` RETURNS A WORKPLANE, not a Shape.
            shape = cq.importers.importBrep(str(path))
            if (shape is not None and shape.val() is not None
                    and not shape.val().isNull()
                    and len(shape.solids().vals()) > 0):
                return shape.val()
        except Exception:
            pass
    solid = v29_cad.build_drum(layout, j).val()
    try:
        solid.exportBrep(str(path))
    except Exception:
        pass
    return solid


def the_arm_placed(shape):
    """The arm's shape, in the assembly's frame, standing UP.

    Two rotations: -120 deg about (1, 1, 1), which carries the drum's
    axis onto the root's axis and preserves the section's angles, and
    180 deg about X, which turns the arm over so it rises from the
    flange rather than hanging down through the base.
    """
    import cadquery as cq
    axis, deg = ARM_ROTATION_FIRST
    moved = shape.rotate(cq.Vector(0.0, 0.0, 0.0), cq.Vector(*axis), deg)
    axis, deg = ARM_ROTATION_SECOND
    moved = moved.rotate(cq.Vector(0.0, 0.0, 0.0), cq.Vector(*axis), deg)
    return moved


def the_export(v29_assembly, out_dir=OUT_DIR):
    """Build and export the V29."""
    import cadquery as cq

    print("=" * 78)
    print("THE V29 EXPORT")
    print("=" * 78)
    print()
    print("  building the assembly ...")
    result = v29_assembly.build()
    report = result.the_audit
    print("    the components: %d" % report["the_component_count"])
    print("    the total volume: %.1f mm^3" % report["the_total_volume_mm3"])
    print()

    # ---- the arm's placement ------------------------------------------
    # The arm is built along X; the assembly is built along Z. The
    # rotation maps X->Z exactly (and Y->X, Z->Y, so the section's
    # angles are preserved).
    #
    # THE FIRST VERSION OF THIS SCRIPT TOOK THE BOUNDING BOX OF THE
    # FIRST SEGMENT ONLY -- the tip's segment -- so it shifted the arm
    # by the wrong amount and left the root floating 785 mm above the
    # flange. The box has to be the WHOLE arm's.
    print("  placing the arm in the assembly's frame ...")
    arm_names = [name for name in result.segments]
    arm_solids = [the_arm_placed(result.segments[name]) for name in arm_names]
    core = the_arm_placed(result.core)

    # the WHOLE arm's bounding box, not one segment's
    whole = cq.Compound.makeCompound(arm_solids)
    box = whole.BoundingBox()
    print("    after the rotation the arm spans z = %.1f .. %.1f mm"
          % (box.zmin, box.zmax))

    # THE ARM STANDS UP FROM THE FLANGE.
    #
    # After the two rotations the arm's ROOT end (the drum's maximum
    # x) is at the BOTTOM, at z = -1000, and its TIP is at z = 0. So
    # the arm is shifted UP by its own length, and the root end sits
    # at z = 0, right at the flange.
    #
    # This is the V27's posture: the V27's assembly runs z = -316.5 to
    # +1000, with the arm's tip at the top.
    dz = -box.zmin
    arm_solids = [s.translate(cq.Vector(0.0, 0.0, dz)) for s in arm_solids]
    core = core.translate(cq.Vector(0.0, 0.0, dz))
    box = cq.Compound.makeCompound(arm_solids).BoundingBox()
    print("    the arm's root end is now at z = %.2f, the tip at z = %.1f mm"
          % (box.zmin, box.zmax))
    print("    the arm's span: %.1f x %.1f x %.1f mm"
          % (box.xlen, box.ylen, box.zlen))
    print()

    # ---- the components -------------------------------------------------
    components = dict(result.components)
    for index, name in enumerate(arm_names):
        components[name] = arm_solids[index]
    components["arm_elastic_core"] = core

    # ---- the exports ----------------------------------------------------
    print("  exporting ...")
    assembly = cq.Compound.makeCompound(list(components.values()))
    assembly_path = out_dir / "SpiRobs_v29_1m模块化总装.step"
    cq.exporters.export(cq.Workplane("XY").newObject(list(components.values())),
                         str(assembly_path))
    print("    written: %s  (%.1f MB)"
          % (assembly_path.name, assembly_path.stat().st_size / 1e6))

    arm_path = out_dir / "SpiRobs_v29_1m_臂体五段.step"
    cq.exporters.export(cq.Workplane("XY").newObject(arm_solids), str(arm_path))
    print("    written: %s  (%.1f MB)"
          % (arm_path.name, arm_path.stat().st_size / 1e6))

    # THE FIVE SEGMENTS, ONE FILE EACH. The whole assembly is a
    # 1200 mm tall object that SolidWorks has to tessellate on open,
    # and the five segments are what actually get printed -- so each
    # one is written on its own, in the position it occupies, and the
    # user can open any of them directly.
    segment_files = []
    for index, name in enumerate(arm_names):
        path = out_dir / ("SpiRobs_v29_打印段%d_%s.step" % (index, name))
        cq.exporters.export(cq.Workplane("XY").newObject([arm_solids[index]]),
                             str(path))
        segment_files.append(path.name)
        print("    written: %s  (%.1f MB)"
              % (path.name, path.stat().st_size / 1e6))

    core_path = out_dir / "SpiRobs_v29_弹性芯轴.step"
    cq.exporters.export(cq.Workplane("XY").add(core), str(core_path))
    print("    written: %s  (%.1f MB)"
          % (core_path.name, core_path.stat().st_size / 1e6))
    print()

    # ---- the 3MF, WHICH IS WHAT ACTUALLY GETS PRINTED ------------------
    # The STEP is for SolidWorks: a review model, and an enormous one.
    # The 3MF is for the slicer: it carries millimetres explicitly, it
    # is 55 times smaller, and it is the format the print bed's
    # slicer takes directly.
    print("  exporting the 3MF (for the slicer) ...")
    mf_path = out_dir / "SpiRobs_v29_1m模块化总装.3mf"
    cq.exporters.export(cq.Workplane("XY").newObject(list(components.values())),
                         str(mf_path), exportType="3MF")
    print("    written: %s  (%.1f MB)"
          % (mf_path.name, mf_path.stat().st_size / 1e6))

    for index, name in enumerate(arm_names):
        path = out_dir / ("SpiRobs_v29_打印段%d_%s.3mf" % (index, name))
        cq.exporters.export(cq.Workplane("XY").newObject([arm_solids[index]]),
                             str(path), exportType="3MF")
        print("    written: %s  (%.2f MB)"
              % (path.name, path.stat().st_size / 1e6))
    print()

    # ---- the posture check ----------------------------------------------
    # THE ARM MUST STAND UP, AND ITS ROOT MUST BE CAPTURED BY THE
    # FLANGE.
    #
    # The V27's assembly runs z = -316.5 to +1000, with the arm's tip
    # at the TOP. If the V29's arm hangs down, it runs through the
    # base and the electronics bay -- and the model still LOOKS right
    # in a section view, because the section is symmetric under the
    # flip. So it is checked, not eyeballed.
    #
    # THE ROOT END IS *INSIDE* THE FLANGE, AND THAT IS CORRECT. The
    # flange is an annulus from z = 0 to z = 8 whose bore is the
    # measured section, and the root drum is placed so that the
    # flange grips the drum's last 8 mm. So the arm's root end at
    # z = 0 is INSIDE the flange's bore, not below it. The check is
    # therefore that the arm's root is captured -- the flange's top
    # is ABOVE the arm's root end -- and that the arm does not reach
    # down into the base.
    print("  checking the posture ...")
    problems = []
    if box.zmin < -1.0:
        problems.append("the arm reaches down to z = %.1f, through the base"
                        % box.zmin)
    if abs(box.zmax - 1000.0) > 5.0:
        problems.append("the arm's tip is at z = %.1f, not 1000"
                        % box.zmax)
    flange = None
    for name, shape in result.components.items():
        if name == "arm_root_flange":
            flange = shape.BoundingBox()
            break
    if flange is not None:
        print("    the arm's root end at z = %.2f, the flange's bore from"
              " z = %.2f to z = %.2f" % (box.zmin, flange.zmin, flange.zmax))
        # THE ROOT END MUST BE INSIDE THE FLANGE'S BORE, AND THAT IS
        # CORRECT: the flange is an annulus whose bore IS the measured
        # section, and the root drum is placed so that the flange
        # grips its last 8 mm. The arm's root end at z = 0 is at the
        # BOTTOM of that grip, not below it.
        if box.zmin < flange.zmin - 0.5:
            problems.append("the arm's root end is %.2f mm below the"
                            " flange" % (flange.zmin - box.zmin))
        if box.zmin > flange.zmax + 0.5:
            problems.append("the arm's root end is %.2f mm above the"
                            " flange's top, so the flange does not capture"
                            " it" % (box.zmin - flange.zmax))
        if box.zmax <= flange.zmax:
            problems.append("the arm's tip at z = %.1f is not above the"
                            " flange's top at z = %.1f, so the flange"
                            " captures nothing"
                            % (box.zmax, flange.zmax))
    if problems:
        for problem in problems:
            print("    FAIL: %s" % problem)
        posture_ok = False
    else:
        print("    PASS: the arm stands up from the flange, its root is")
        print("           captured by the flange, and its tip is at"
              " z = %.1f" % box.zmax)
        posture_ok = True
    print()

    data = {
        "the_components": sorted(components),
        "the_audit": report,
        "the_files": [assembly_path.name, arm_path.name, core_path.name],
        "the_segment_files": segment_files,
        "the_3mf_files": [mf_path.name],
        "the_arm_z_bounds_mm": [box.zmin, box.zmax],
        "the_posture_ok": posture_ok,
    }
    out = HERE / "_v29_export.json"
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  OVERALL: %s" % ("PASS" if report["the_ok"] and posture_ok
                              else "FAIL"))
    print("written: %s" % out.name)
    return bool(report["the_ok"] and posture_ok)


def main() -> int:
    import v29_assembly
    ok = the_export(v29_assembly)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
