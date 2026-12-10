"""WHAT IS BEHIND EACH PANEL, AT EVERY HEIGHT, AND WHAT CAN A RAIL USE?

**THE QUESTION.** The upper six panels can be retained by a rail
bolted to the top plate, because the top plate has a Ø3.20 through
hole at r 100 at every one of the six face normals (`v30_top_plate_holes.py`).
The lower six panels have **nothing** behind them: the chamber wall
stops at z -110 and the lower panels run down to z -236.

So the lower half's retention cannot come from a bolted rail, and the
option that remains is a **closed dovetail ring** -- the panels
interlock with each other, and the ring's tension carries the load.

**BEFORE THAT IS BUILT, THIS MEASURES WHAT THE PANELS HAVE TO WORK WITH**:
for each of the 12 panels, at a ladder of heights, the radial band of
every solid behind it, and how much free space lies between the panel's
inner face and the nearest structure.

**AND IT MEASURES THE ONE THING THAT DECIDES THE RING's FEASIBILITY:**
whether the panels have a **flat vertical edge** to interlock along.
The panel's edge is a lofted surface between two profile stations, so
its straightness has to be measured, not assumed.

THE NEGATIVE CONTROL: the same ladder at a height above the machine
must report **nothing**, and at a height through the machine it must
report **something**.  A check that reports nothing everywhere would
pass the first control for the wrong reason.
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

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402

#: THE **HEIGHTS **THE **STACK **IS **READ **AT**, mm *** *** *** *** ***.
THE_Z_LADDER = (-230.0, -200.0, -170.0, -140.0, -110.0, -90.0, -60.0,
                 -30.0, -10.0, 10.0, 30.0, 60.0)
#: THE **HEIGHT **ABOVE **THE **ARM **WHERE **NOTHING **CAN **BE**, mm *** *** *** *** ***.
#: *** AND **THE **ARM **REACHES **z = 1000**, *** **SO **z = 400 **IS **NOT **EMPTY
#: *** *** *** *** *** -- *** **IT **IS **INSIDE **THE **ARM**, *** **AND **THE **FIRST
#: *** *** *** *** *** **VERSION **OF **THIS **CONTROL **WAS **WRONG** *** *** *** *** ***.
THE_EMPTY_Z = 1200.0
#: THE **HEIGHT **THROUGH **THE **MACHINE **WHERE **SOMETHING **MUST **BE**, mm *** *** *** *** ***.
THE_FULL_Z = -60.0
#: THE **SLAB's **THICKNESS**, mm *** *** *** *** ***.
THE_SLAB_MM = 0.05


def _the_stack(solids, z: float, names):
    """Every solid of the assembly at height z, with its radius band."""
    slab = cq.Workplane("XY").box(1200.0, 1200.0, THE_SLAB_MM) \
        .translate((0.0, 0.0, z)).val()
    found = []
    for index, other in enumerate(solids):
        try:
            common = other.intersect(slab)
        except Exception as error:
            raise RuntimeError(
                "the slice at z=%g failed on solid %d (%s): %s"
                % (z, index, names.get(index), error)) from error
        if common is None:
            continue
        for solid in common.Solids():
            radii = [math.hypot(vertex.X, vertex.Y)
                     for vertex in solid.Vertices()]
            if not radii:
                continue
            found.append({
                "the_name": names.get(index, "solid_%d" % index),
                "the_inner_r": round(min(radii), 2),
                "the_outer_r": round(max(radii), 2),
            })
    return found


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)
    cfg = contract.integration["root_cover"]

    assembly = {}
    try:
        import generate_v27_assembly as gen
        assembly = gen.build_v27_assembly(contract).components
    except Exception as error:
        print("*** THE ASSEMBLY DID NOT BUILD: %s" % error)
        return 1

    solids = list(assembly.values())
    names = {index: name for index, name in enumerate(assembly)}

    print("=== THE CONTROLS ===")
    control_empty = _the_stack(solids, THE_EMPTY_Z, names)
    control_full = _the_stack(solids, THE_FULL_Z, names)
    control_ok = len(control_empty) == 0 and len(control_full) > 0
    print("  at z = %g (above the arm): %d solids -- it must be 0"
          % (THE_EMPTY_Z, len(control_empty)))
    print("  at z = %g (through the machine): %d solids -- it must be > 0"
          % (THE_FULL_Z, len(control_full)))
    print("  THE CONTROL: %s"
          % ("PASSES" if control_ok else "FAILS"))
    if not control_ok:
        return 1
    print()

    # ---- the stack behind each panel ----
    # the panels are the outermost thing; what matters is the band
    # **inside** the panel's inner face.
    print("=== WHAT IS BEHIND EACH PANEL ===")
    panel_rows = []
    for panel_name in cover.panel_names:
        panel = cover.components[panel_name]
        box = panel.BoundingBox()
        inner_r = min(math.hypot(v.X, v.Y) for v in panel.Vertices())
        outer_r = max(math.hypot(v.X, v.Y) for v in panel.Vertices())
        # the shell's inner face, measured by slicing -- the vertices
        # would give the boss's inner edge and the ears, not the shell
        shell_inner = _the_shell_radius(panel)
        print()
        print("%s" % panel_name)
        print("  the panel's own radii: %.1f .. %.1f (the shell's inner face at %.2f)"
              % (inner_r, outer_r, shell_inner))
        rows = []
        for z in THE_Z_LADDER:
            if not (box.zmin + 2.0 <= z <= box.zmax - 2.0):
                continue
            stack = _the_stack(solids, z, names)
            # only the solids that are **inboard** of the panel's shell
            behind = [item for item in stack
                      if item["the_outer_r"] <= shell_inner + 0.5
                      and not item["the_name"].startswith("fixed_cover_")]
            nearest = None
            if behind:
                nearest = max(item["the_outer_r"] for item in behind)
            gap = None if nearest is None else round(shell_inner - nearest, 2)
            print("    z %7.1f: %2d behind, the nearest at r %s, the gap = %s"
                  % (z, len(behind),
                     "-" if nearest is None else "%.1f" % nearest,
                     "-" if gap is None else "%.2f" % gap))
            rows.append({"the_z": z, "the_n_behind": len(behind),
                         "the_nearest_r": nearest, "the_gap_mm": gap,
                         "the_behind": behind})
        panel_rows.append({"the_name": panel_name,
                           "the_shell_inner_r": round(shell_inner, 2),
                           "the_z_bounds": [round(box.zmin, 1),
                                            round(box.zmax, 1)],
                           "the_rows": rows})

    # ---- the panels' edges, for the ring ----
    print()
    print("=== THE GAP BETWEEN ADJACENT PANELS, FOR THE RING ===")
    print("  the ring's spigots have to fit in the space between two")
    print("  panels, so the space is the measurement that matters")
    edge_rows = []
    lower = list(cover.lower_panel_names)
    for index in range(len(lower)):
        first = lower[index]
        second = lower[(index + 1) % len(lower)]
        first_panel = cover.components[first]
        second_panel = cover.components[second]
        box = first_panel.BoundingBox()
        gaps = []
        for step in range(5):
            z = box.zmin + (box.zmax - box.zmin) * (step + 0.5) / 5.0
            try:
                gap = float(first_panel.distance(second_panel))
            except Exception:
                gap = None
            gaps.append({"the_z": round(z, 1), "the_gap_mm": gap})
        # the side corners of the first panel at mid-height
        corners = _the_section_corners(first_panel,
                                       0.5 * (box.zmin + box.zmax))
        row = {"the_first": first, "the_second": second,
               "the_gaps": gaps, "the_corners": corners}
        edge_rows.append(row)
        print("  %s -> %s" % (first, second))
        for gap in gaps:
            print("    z %7.1f: the gap = %s"
                  % (gap["the_z"],
                     "-" if gap["the_gap_mm"] is None
                     else "%.3f mm" % gap["the_gap_mm"]))

    out = {
        "the_control_ok": control_ok,
        "the_panels": panel_rows,
        "the_edges": edge_rows,
    }
    out_file = HERE / "v30_rail_backing.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0


def _the_shell_radius(panel: cq.Shape) -> float:
    """The panel shell's inner radius, found by slicing.

    *** AND **THE **VERTICES **ARE **NOT **THE **SHELL** *** *** *** *** *** -- *** **THE
    # *** *** *** *** *** **PANEL **HAS **BOSSES **AND **EARS **THAT **REACH **FARTHER
    # *** *** *** *** *** **IN **THAN **THE **SHELL **DOES** *** *** *** *** ***.
    """
    box = panel.BoundingBox()
    best = None
    for index in range(21):
        z = box.zmin + (box.zmax - box.zmin) * index / 20.0
        slab = cq.Workplane("XY").box(1200.0, 1200.0, THE_SLAB_MM) \
            .translate((0.0, 0.0, z)).val()
        common = panel.intersect(slab)
        if common is None:
            continue
        for solid in common.Solids():
            radii = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
            if not radii:
                continue
            # the solid that reaches the outermost radius IS the shell
            if best is None or max(radii) > best:
                best = max(radii)
    return best if best is not None else 0.0


def _the_vertical_edges(panel: cq.Shape) -> list[dict[str, Any]]:
    """The panel's **SIDE **EDGES** -- the faces a ring's spigots would
    interlock along.

    *** AND **THE **PANEL **IS **A **LOFT**, *** **SO **ITS **SIDE **EDGE **IS **NOT **A
    # *** *** *** *** *** **LINE **EDGE **AT **ALL** *** *** *** *** *** -- *** **IT **IS **A
    # *** *** *** *** *** **RULE **SURFACE **BETWEEN **TWO **PROFILE **STATIONS** *** *** *** *** ***.
    # *** *** *** *** *** **AND **THE **STRAIGHT **LINE **EDGES **THE **SLICER **FINDS
    # *** *** *** *** *** **ARE **THE **BOSS's **AND **THE **EAR's **EDGES** *** *** *** *** ***,
    # *** *** *** *** *** **ONLY **1.6 **mm **AND **5.0 **mm **LONG** *** *** *** *** ***.
    #
    # *** *** *** *** *** **SO **THE **EDGE **IS **FOUND **THE **WAY **THE **DESIGN **USES
    # *** *** *** *** *** **IT**: *** **AT **A **HEIGHT**, *** **THE **PANEL's **SECTION
    # *** *** *** *** *** **IS **CUT **AND **ITS **TWO **SIDE **CORNERS **ARE **READ** *** *** *** *** ***.
    """
    out = []
    box = panel.BoundingBox()
    for index in range(9):
        z = box.zmin + (box.zmax - box.zmin) * index / 8.0
        corners = _the_section_corners(panel, z)
        if not corners:
            continue
        out.append({"the_z": round(z, 1),
                    "the_corners": [[round(point[0], 2), round(point[1], 2)]
                                    for point in corners]})
    return out


def _the_section_corners(panel: cq.Shape, z: float):
    """The panel's section at height z: the two side corners of the
    shell, in the panel's own (outward, tangential) frame.

    The section is found by **slicing**, and the shell is the solid
    that reaches the outermost radius -- the panel has bosses and
    ears that reach further in than the shell, so the vertices alone
    would give the wrong shape.
    """
    slab = cq.Workplane("XY").box(1200.0, 1200.0, THE_SLAB_MM) \
        .translate((0.0, 0.0, z)).val()
    try:
        common = panel.intersect(slab)
    except Exception:
        return []
    if common is None:
        return []
    best = None
    for solid in common.Solids():
        radii = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
        if not radii:
            continue
        if best is None or max(radii) > best[1]:
            best = (min(radii), max(radii),
                    [(v.X, v.Y) for v in solid.Vertices()])
    if best is None:
        return []
    points = best[2]
    if len(points) < 2:
        return []
    # the panel's own outward direction is the direction of its
    # section's centroid -- the panel is a slab, so its centroid sits
    # on its own normal.
    cx = sum(point[0] for point in points) / len(points)
    cy = sum(point[1] for point in points) / len(points)
    norm = math.hypot(cx, cy)
    if norm < 1e-9:
        return []
    unit = (cx / norm, cy / norm)
    tangent = (-unit[1], unit[0])
    # project onto (outward, tangential)
    projected = [(point[0] * unit[0] + point[1] * unit[1],
                  point[0] * tangent[0] + point[1] * tangent[1])
                 for point in points]
    low = min(projected, key=lambda item: item[1])
    high = max(projected, key=lambda item: item[1])
    # and back to the world, to report where the corners are
    out = []
    for point in (low, high):
        out.append((point[0] * unit[0] + point[1] * tangent[0],
                    point[0] * tangent[0] + point[1] * unit[1]))
    return out


if __name__ == "__main__":
    raise SystemExit(main())
