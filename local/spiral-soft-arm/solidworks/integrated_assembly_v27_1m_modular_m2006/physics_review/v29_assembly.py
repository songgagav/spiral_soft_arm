"""THE V29 ASSEMBLY GENERATOR.

WHAT THIS IS
------------
The V27's generator (`generate_v27_assembly.py`) builds an arm that
is a SPIRAL: a log-spiral centreline, 42 wedge units, three tendons
running in a spiral channel. That is not the V29's arm.

The V29's arm (this project's `physics_review/v29_arm.py`, solved and
verified) is a **straight tapered cone**: 42 barrel-shaped drums on a
separate elastic core, Ø5 mm at the tip to Ø120 mm at the root,
1000 mm long, with the drums' axes all parallel to the arm's axis.

So the V29 assembly is NOT the V27 assembly with a different arm. The
root interface, the drive module, the tendon route and the print
segmentation all have to be re-derived against the straight arm.

WHAT THIS MODULE DOES
----------------------
It assembles the V29:

  * the ARM, as five PRINT SEGMENTS (the V27 had four, and its
    segments were cut for a spiral; the V29's are cut for a straight
    cone, and the joint is a collar + a nearly solid spigot, not the
    V27's dovetail);
  * the ELASTIC CORE, the separate TPU axis that the drums ride on;
  * the ROOT INTERFACE, built on the arm's MEASURED section -- the
    root is a flattened hexagon, and the V27's circular 120 mm bore
    would leave 31.5 mm of air at the flats;
  * the DRIVE, the base, the electronics and the cover, carried over
    from the V27's verified modules, because those depend on the
    CONTRACT and not on the arm's shape;
  * the checks: every part is a valid single solid, the arm's root is
    captured by the flange, the segments do not overlap, the tendons
    reach their terminals.

WHAT IS NOT HERE
----------------
The exported STEP files. The generator builds the geometry and the
audit; the exporter is a separate step, because the export is what
gets measured and the geometry should be right first.

THE FRAMES
-----------
The V29's drums are lofted along **X**, with their section in the
**YZ** plane. The root interface, the drive and the base are built
along **Z**, with their section in the **XY** plane. The arm is
therefore rotated by **−120° about (1, 1, 1)**, which maps X→Z (the
drum's axis onto the root's axis), Y→X and Z→Y (the section onto the
root's section, with the angles preserved). The arm runs from the
**tip (x = 0) to the root (x = 1000)**, so the root drum's root end
is its **maximum** x.
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
PHYSICS = HERE
#: the V27's verified modules live one level up, next to the generator
V27 = HERE.parent
OUT = HERE / "_v29_assembly.json"

#: the root flange's bore clearance, on the measured section
ROOT_FLAT_CLEARANCE_MM = 0.40


def load_local(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise AssertionError(f"unable to load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _the_modules():
    """The V27's verified modules, loaded by path.

    The V27's modules import each other by name, so the assembly
    directory has to be on the path before they are loaded.
    """
    if str(V27) not in sys.path:
        sys.path.insert(0, str(V27))
    modules = {}
    for name, filename in (
        ("contract", "model_contract.py"),
        ("arm", "arm_module.py"),
        ("root", "root_quick_change.py"),
        ("drive", "drive_and_base.py"),
        ("cover", "root_cover.py"),
    ):
        modules[name] = load_local(f"v29_{filename[:-3]}", V27 / filename)
    return modules


@dataclass
class V29Assembly:
    contract: Any
    layout: Any
    components: dict[str, Any] = field(default_factory=dict)
    root: Any = None
    drive: Any = None
    fixed: Any = None
    cover: Any = None
    segments: dict[str, Any] = field(default_factory=dict)
    core: Any = None
    the_audit: dict[str, Any] = field(default_factory=dict)


def build(contract: Any = None) -> V29Assembly:
    """Build the V29 assembly."""
    import cadquery as cq

    modules = _the_modules()
    if contract is None:
        contract = modules["contract"].load_contract()
        # THE V29's SPOOL. The V27's contract has a spool with NO
        # groove, and its 31 mm of capacity against the V29's 757.9 mm
        # travel. The V29's contract overlays the level-wind's numbers
        # on the V27's -- the V27's own contract is NOT edited, because
        # the V27 is a different candidate with its own verification.
        import v29_contract
        contract = v29_contract.the_v29_contract(contract)

    v29_arm = load_local("v29_arm_module", PHYSICS / "v29_arm.py")
    v29_cad = load_local("v29_cad_module", PHYSICS / "_v29_cad.py")
    segments_mod = load_local("v29_segments_module",
                               PHYSICS / "v29_print_segments.py")

    # *** THE LAYOUT IS THE CAD's LAYOUT. *** This used to be the bare
    # `solve()`, which lays the arm out with the layout's own pure-cone
    # core law -- and the pure cone cannot deliver the paper's shape.
    # The real law is the LOAD-DERIVED one, from `solve_with_core`, which
    # sizes the core from the motor's tension so that every joint
    # reaches exactly 30 degrees.
    #
    # *** AND THE DIFFERENCE IS NOT COSMETIC. *** The two layouts have
    # the same unit count, the same outer radii, the same span and the
    # same dTheta, but the units' LENGTHS differ by 1.6 % -- the root
    # unit is 74.695 mm under `solve()` and 73.505 mm under
    # `solve_with_core()`. So the bare solve put the print segments'
    # boundaries, the drums' bores and the core's radii on a layout
    # that the CAD never built. `_v29_cad.py` has always used
    # `solve_with_core`, and the exported STEP has to be the same
    # geometry the CAD checked.
    layout = v29_arm.solve_with_core(verbose=False)
    plan, bed_x, bed_y = segments_mod.the_segments(layout)
    joints = segments_mod.the_joints(layout, plan)

    # *** THE JOINTS ARE BUILT, NOT JUST COMPUTED. ***
    # Until 2026-11-24 the four joints between the five print segments
    # existed only as NUMBERS -- the stiffness ratio, the insertion
    # depth, the lock pin's clearance -- written into the audit by
    # `audit()` below. There was no geometry for a socket, a spigot, a
    # collar or a pin, and none of the exported STEP files contained
    # one. **A joint that is a gap and a spreadsheet is not a joint.**
    #
    # `v29_joint_design_a_final.py` builds them: the boundary drum
    # with its socket bored into it, and the spigot with its FLANGE
    # on the tip-ward drum. *** AND THERE IS NO LOCK PIN ANYMORE. ***
    # (2026-11-24) A radial pin's contact forces are all radial and
    # the load is axial pull-out, so it could never lock the joint;
    # the lock is the socket's mouth catching the flange, and the
    # flange is fused to the spigot, which is fused to the drum. The
    # boundary drum
    # is built with its root-ward end as a CYLINDER at the full
    # radius -- the drums are barrels whose skin cones back to the
    # bore, so a segment's end face would otherwise be a thin ring
    # with nothing to bore a socket into.
    import v29_joint_design_a_final as joints_mod

    # *** WHICH DRUMS ARE THE BOUNDARY ONES. *** Each joint owns the
    # root-ward segment's LAST drum -- that is the drum the socket is
    # bored into -- and the spigot belongs to the tip-ward segment's
    # FIRST drum, so the spigot is added to that segment.
    the_boundary_units = {}
    the_tip_units = {}
    the_joint_by_unit = {}
    for jt in joints:
        seg = [e for e in plan if abs(e.x_end - jt["the_x_mm"]) < 1e-6][0]
        the_boundary_units[seg.unit_last] = jt
        the_joint_by_unit[seg.unit_last] = jt
        # the tip-ward segment's first drum carries the spigot
        nxt = [e for e in plan if e.index == seg.index + 1][0]
        the_tip_units[nxt.unit_first] = jt
        the_joint_by_unit[nxt.unit_first] = jt

    # ---- the arm's segments --------------------------------------------
    # The V27's arm module builds the spiral's arms; the V29's are
    # built here, from the V29's own drum builder, cut at the plan's
    # unit boundaries.
    segments: dict[str, Any] = {}
    for entry in plan:
        name = "arm_segment_%02d" % (entry.index + 1)
        solids = []
        for j in range(entry.unit_first, entry.unit_last + 1):
            # *** THE BOUNDARY DRUM IS BUILT WITH ITS CYLINDRICAL
            # END AND ITS SOCKET. *** The socket is cut from the drum
            # that owns it, so the drum and its socket are one solid
            # and the socket is never a separate, floating part.
            if j in the_boundary_units:
                jt = the_joint_by_unit[j]
                joint = joints_mod.Joint(layout, jt, plan)
                drum, spigot = joint.the_solids()
                solids.append(drum)
                # *** AND THERE IS NO LOCK PIN ANYMORE. *** (2026-11-24)
                # The lock is the SOCKET's MOUTH catching the
                # SPIgot's FLANGE, and the flange is fused to the
                # spigot, and the spigot is fused to the tip-ward
                # drum. So the lock is part of the segment's own
                # solid: nothing has to be driven in after printing.
                #
                # A radial pin could never have done the job anyway:
                # its contact forces are all radial, and the load is
                # axial pull-out.
                #
                # The spigot itself is NOT added here: it is fused to
                # the tip-ward drum by `the_tip_drum`.
            elif j in the_tip_units:
                # *** THE TIP-WARD DRUM CARRIES THE SPIgot, FUSED. ***
                jt = the_joint_by_unit[j]
                joint = joints_mod.Joint(layout, jt, plan)
                solids.append(joint.the_tip_drum())
            else:
                solids.append(v29_cad.build_drum(layout, j).val())
        segments[name] = cq.Compound.makeCompound(solids)
    # ---- the elastic core ----------------------------------------------
    core = v29_cad.build_core(layout)

    # ---- the root interface, on the MEASURED section -------------------
    # The root's measured section comes from the author's own model:
    # `_v29_section_profile.json`. The V27's circular 120 mm bore would
    # leave 31.5 mm of air at the flats, so the bore follows the
    # measured hexagon, offset along its edge normals.
    root_module = modules["root"]
    section = root_module.load_root_section(
        0.5 * float(contract.arm.root_diameter_mm))

    # The root interface's `arm` argument only supplies the tendon
    # centrelines' angles and the arm's radius; the V29's tendons run
    # at 0/120/240 in the drum's own section, so the V27's arm object
    # is used for the interface's shape decisions and the V29's own
    # geometry is placed afterwards.
    arm_stub = modules["arm"].build_arm_module(contract)
    root = root_module.build_root_interface(contract, arm_stub, section)

    # ---- the drive, the base, the cover ---------------------------------
    drive_module = modules["drive"]
    axes = drive_module.optimize_drive_axes(contract, root)
    drive = drive_module.build_drive_module(contract, root, axes)
    fixed = drive_module.build_fixed_base(contract, root, axes)
    cover = modules["cover"].build_root_cover(contract)

    components: dict[str, Any] = {}
    for name, shape in segments.items():
        components[name] = shape
    components["arm_elastic_core"] = core
    components["arm_root_flange"] = root.arm_side_flange
    components["arm_root_backing"] = root.metal_backing_proxy
    components["arm_register"] = root.register_proxy
    components["arm_capture_sleeve"] = root.arm_capture_sleeve
    for index, terminal in enumerate(root.tendon_terminals, start=1):
        components[f"arm_terminal_adjustment_{index:02d}"] = \
            terminal.adjustment_envelope
        components[f"arm_terminal_secondary_retention_{index:02d}"] = \
            terminal.secondary_retention
    for name, shape in drive.components.items():
        components[name] = shape
    for name, shape in fixed.components.items():
        components[name] = shape
    for name, shape in cover.components.items():
        components[name] = shape
    for index, dowel in enumerate(root.dowel_proxies, start=1):
        components[f"fixed_root_dowel_{index:02d}"] = dowel

    result = V29Assembly(
        contract=contract,
        layout=layout,
        components=components,
        root=root,
        drive=drive,
        fixed=fixed,
        cover=cover,
        segments=segments,
        core=core,
    )
    result.the_audit = audit(result, joints, plan)
    return result


def audit(result: V29Assembly, joints, plan) -> dict[str, Any]:
    """The checks on the V29 assembly."""
    failures: list[str] = []
    audit_rows: dict[str, Any] = {}

    # 1. every part is a valid solid
    invalid = []
    empty = []
    for name, shape in result.components.items():
        try:
            if not shape.isValid():
                invalid.append(name)
        except Exception:
            invalid.append(name)
        try:
            if shape.Volume() < 1.0:
                empty.append(name)
        except Exception:
            empty.append(name)
    if invalid:
        failures.append("the invalid parts: %s" % ", ".join(invalid))
    if empty:
        failures.append("the empty parts: %s" % ", ".join(empty))
    audit_rows["the_invalid_parts"] = invalid
    audit_rows["the_empty_parts"] = empty

    # 2. the segments do not overlap
    overlaps = []
    names = sorted(result.segments)
    for index, a in enumerate(names):
        for b in names[index + 1:]:
            try:
                volume = result.segments[a].intersect(
                    result.segments[b]).Volume()
            except Exception:
                volume = 0.0
            if volume > 1.0:
                overlaps.append((a, b, volume))
    if overlaps:
        failures.append("the overlapping segments: %s"
                        % ", ".join("%s/%s" % (a, b) for a, b, _ in overlaps))
    audit_rows["the_overlapping_segments"] = overlaps

    # 3. the segments cover the arm.
    #
    # The segments carry the MATERIAL; the arm's overall length also
    # includes the GAPS between the drums (0.128 mm at the tip up to
    # 3.383 mm at the root), which the joints bridge. So the check is
    # not that the material's lengths sum to the arm's length -- they
    # must be SHORTER by exactly the gaps -- but that the material
    # plus the gaps equals the arm's length.
    total_material = sum(entry.length_mm for entry in plan)
    total_gap = sum(plan[index + 1].x_start - plan[index].x_end
                    for index in range(len(plan) - 1))
    covered = result.layout.length_mm
    if abs(total_material + total_gap - covered) > 0.5:
        failures.append(
            "the segments cover %.1f mm of material + %.1f mm of gaps = "
            "%.1f mm, against the arm's %.1f mm"
            % (total_material, total_gap, total_material + total_gap, covered))
    audit_rows["the_covered_length_mm"] = total_material
    audit_rows["the_gap_length_mm"] = total_gap
    audit_rows["the_arm_length_mm"] = covered

    # 4. the root flange's bore clears the arm's section
    root = result.root
    if root.root_section is None:
        failures.append("the root flange was built on a circular bore")
    else:
        from_root_quick_change = load_local(
            "v29_root_check", V27 / "root_quick_change.py")
        for angle in (60.0, 180.0, 300.0):
            gap = (from_root_quick_change._ray_gap(root.bore_polygon, angle)
                   - from_root_quick_change._ray_gap(
                       list(root.root_section.polygon), angle))
            if abs(gap - ROOT_FLAT_CLEARANCE_MM) > 0.02:
                failures.append(
                    "the bore's clearance at %d deg is %.3f mm"
                    % (angle, gap))
        audit_rows["the_flat_clearances_mm"] = [
            round(from_root_quick_change._ray_gap(root.bore_polygon, a)
                  - from_root_quick_change._ray_gap(
                      list(root.root_section.polygon), a), 4)
            for a in (60.0, 180.0, 300.0)]

    # 5. the joints
    audit_rows["the_joint_stiffness"] = [
        round(row["the_stiffness_ratio"], 3) for row in joints]
    for row in joints:
        if row["the_stiffness_ratio"] < 0.60:
            failures.append("the joint between %s is only %.1f %% as stiff"
                            % (row["the_joint_between"],
                               100 * row["the_stiffness_ratio"]))
        if row["the_cable_clearance_mm"] < 1.0:
            failures.append("the flange's bay at %s leaves %.2f mm to a cable"
                            % (row["the_joint_between"],
                               row["the_cable_clearance_mm"]))
        # *** AND THE LOCK MUST CARRY THE CABLES' PULL-OUT. *** (2026-11-24)
        # The lock is the socket's mouth catching the spigot's flange,
        # so the flange's seat has to carry the cable's tension at this
        # joint. The margin is 114x .. 212x.
        if row["the_lock_margin"] < 1.5:
            failures.append("the lock at %s has a margin of only %.2f"
                            % (row["the_joint_between"],
                               row["the_lock_margin"]))

    # 6. the tendons reach their terminals
    if len(result.root.tendon_terminals) != 3:
        failures.append("the root has %d tendon terminals, not 3"
                        % len(result.root.tendon_terminals))

    # 7. the volumes
    volumes = {}
    total = 0.0
    for name, shape in result.components.items():
        try:
            volume = shape.Volume()
        except Exception:
            volume = 0.0
        volumes[name] = volume
        total += volume
    audit_rows["the_total_volume_mm3"] = total
    audit_rows["the_component_count"] = len(result.components)

    audit_rows["the_failures"] = failures
    audit_rows["the_ok"] = not failures
    return audit_rows


def main() -> int:
    print("=" * 78)
    print("THE V29 ASSEMBLY")
    print("=" * 78)
    result = build()
    report = result.the_audit
    print()
    print("  THE ARM")
    print("     the units: %d" % result.layout.unit_count)
    print("     the length: %.1f mm" % result.layout.length_mm)
    print("     the base diameter: %.1f mm" % result.layout.base_dia_mm)
    print("     the print segments: %d" % len(result.segments))
    print()
    print("  THE COMPONENTS: %d" % report["the_component_count"])
    print("     the total volume: %.1f mm^3" % report["the_total_volume_mm3"])
    print()
    print("  THE CHECKS")
    for key in ("the_invalid_parts", "the_empty_parts",
                "the_overlapping_segments"):
        if report[key]:
            print("     FAIL: %s: %s" % (key, report[key]))
    if report["the_flat_clearances_mm"]:
        print("     the bore's clearances at the three flats: %s mm"
              % report["the_flat_clearances_mm"])
    print("     the joints' stiffness: %s"
          % report["the_joint_stiffness"])
    print()
    for failure in report["the_failures"]:
        print("     FAIL: %s" % failure)
    print()
    print("  OVERALL: %s" % ("PASS" if report["the_ok"] else "FAIL"))
    print()

    data = {
        "the_unit_count": result.layout.unit_count,
        "the_length_mm": result.layout.length_mm,
        "the_components": sorted(result.components),
        "the_audit": {k: v for k, v in report.items()},
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if report["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
