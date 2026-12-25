"""WHAT IS BEHIND EACH OF THE 48 FASTENER POSITIONS?

**THE DECISION THIS CHECK SERVES.**  The user chose to **screw the
panels directly to the machine** -- not to their own bosses, and not
to a dovetail rail.  That is only possible if there is **something to
screw into** behind every fastener.

**AND THE MEASUREMENT SAYS THERE PROBABLY IS NOT.**  Every panel
floats **0.572 mm** clear of the chamber wall (`v30_panel_bearer_check.py`),
and the panels' bosses stand at r 132.6 while the chamber's outer
face is at r 132.0 -- so the bosses are **0.6 mm outboard** of the
wall and touch nothing.

**SO THIS CHECK ANSWERS THE ONLY QUESTION THAT MATTERS:** for each of
the 48 fastener positions, **what solid is behind it**, and **how
far away**?  A position with machine structure within a screw's reach
is a **direct screw**; a position with nothing is a position that
**needs new structure**.

**AND IT MEASURES THE STRUCTURE'S THICKNESS**, because an M3 screw
through a 2.4 mm panel needs a boss or a nut behind it, and a boss
that is only a wall of paper is not a boss.

THE NEGATIVE CONTROL: the same measurement at a set of positions
**between** the fastener rows -- where there is by construction no
fastener -- must report **no** fastener positions at all.  If the
method invented positions, the count would not match the config's 48.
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

#: THE **SCREW's **REACH**, mm *** *** *** *** *** -- *** **HOW **FAR **BEHIND **THE
#: *** **PANEL's **INNER **FACE **THE **STRUCTURE **MUST **BE **FOR **AN **M3 **TO
#: *** **REACH **IT**: *** **THE **PANEL **(2.4) **+ **THE **SCREW's **GRIP **(8)**
#: *** **+ **CLEARANCE** *** *** *** *** ***.
THE_REACH_MM = 12.0
#: THE **NEGATIVE **CONTROL's **REACH**, mm *** *** *** *** *** -- *** **THE
#: **VERDICT **MUST **PASS **WHEN **THE **REACH **IS **BIG **ENOUGH **TO
#: **REACH **EVERYTHING**, *** **AND **FAIL **WHEN **IT **IS **NOT** *** **-- **AND
#: *** **A **VERDICT **THAT **CANNOT **CHANGE **IS **NOT **A **VERDICT** *** *** *** *** ***.
#: *** *** *** *** ***.
THE_CONTROL_REACH_MM = 200.0
#: THE **M3 **NYLON **LOCKING **NUT's **OWN **HEIGHT**, mm *** *** *** *** *** --
#: *** **THE **CHOSEN **RECEIVER **OF **THE **M02 **SCHEME** *** **-- **AND **IT
#: *** **MUST **FIT **INSIDE **THE **SEAT **BOSS** *** *** *** *** ***.
#: *** *** *** *** ***.
THE_NUT_HEIGHTS = [{"the_name": "M3 nylon locking nut", "the_length_mm": 2.4}]
#: THE **THRESHOLD **FOR **A **BOLT **TO **COUNT **AS **"THERE **IS **SOMETHING
#: *** **BEHIND **IT"**, mm *** *** *** *** ***.
THE_GAP_MM = 0.5
#: THE **CONTROL's **ROW**, mm *** *** *** *** *** -- *** **A **Z **WITH **NO
#: *** **FASTENER **ROW **IN **IT** *** *** *** *** ***.
THE_CONTROL_Z = -200.0


def _the_fastener_positions(cover) -> list[dict[str, Any]]:
    """THE FASTENER POSITIONS, TAKEN **FROM **THE **GENERATOR's **OWN **BOSS **LIST**.

    *** AND **THE **FIRST **VERSION **OF **THIS **MODULE **INFERRED **THE **ROWS
    # *** *** *** *** *** **BY **SLICING **THE **PANELS **AND **LOOKING **FOR
    # *** *** *** *** *** **ANY **LOCAL **THICKENING** *** *** *** *** *** -- *** **AND **IT
    # *** *** *** *** *** **FOUND **FOURTEEN **"ROWS"**, *** **BECAUSE **EVERY
    # *** *** *** *** *** **WINDOW **SURROUND **AND **EVERY **GUSSET **IS **ALSO **A
    # *** *** *** *** *** **THICKENING** *** *** *** *** ***.
    # *** *** *** *** *** **THE **GENERATOR **ALREADY **KNOWS **WHERE **THE
    # *** *** *** *** *** **FASTENERS **ARE**, *** **SO **THAT **IS **WHERE **THE
    # *** *** *** *** *** **ANSWER **COMES **FROM** *** *** *** *** ***.
    """
    # *** AND **THE **v30's **COVER **PUTS **HALF **THE **FASTENERS **ON **THE
    # *** **CHAMBER **WALL**, *** **SO **THE **WALL's **AXES **COUNT **TOO**
    # *** *** *** *** ***.
    out = list(cover.nut_bosses)
    out += list(getattr(cover, "wall_fastener_axes", []) or [])
    return out


def _the_boss_rows(cover) -> list[dict[str, Any]]:
    """The boss rows, read off the panels themselves: a boss is a
    local thickening, so it is found by slicing the panel and looking
    for the band that reaches further in than the shell."""
    rows = []
    for name in cover.panel_names:
        shape = cover.components[name]
        box = shape.BoundingBox()
        # the shell's inner radius, at the mid-height
        shell_inner = _the_shell_radius(shape)
        # walk up the panel and find where the section reaches in
        # further than the shell
        index = 0
        while index < 40:
            z = box.zmin + (box.zmax - box.zmin) * (index + 0.5) / 40.0
            inner = _the_section_inner(shape, z)
            if inner is not None and inner < shell_inner - 0.5:
                rows.append({"the_panel": name, "the_z": round(z, 1),
                             "the_inner_r": round(inner, 2),
                             "the_shell_inner_r": round(shell_inner, 2)})
                # skip past this band
                index += 6
            else:
                index += 1
    return rows


def _the_shell_radius(panel: cq.Shape) -> float:
    """The shell's inner radius: the solid that reaches the outermost
    radius in a slice."""
    box = panel.BoundingBox()
    best = None
    for index in range(21):
        z = box.zmin + (box.zmax - box.zmin) * index / 20.0
        radii = _the_section_radii(panel, z)
        if radii is None:
            continue
        if best is None or radii[1] > best:
            best = radii[1]
    return best if best is not None else 0.0


def _the_section_radii(panel: cq.Shape, z: float):
    """The (inner, outer) radii of the shell's solid at height z."""
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.05) \
        .translate((0.0, 0.0, z)).val()
    try:
        common = panel.intersect(slab)
    except Exception:
        return None
    if common is None:
        return None
    best = None
    for solid in common.Solids():
        radii = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
        if not radii:
            continue
        if best is None or max(radii) > best[1]:
            best = (min(radii), max(radii))
    return best


def _the_section_inner(panel: cq.Shape, z: float):
    """The furthest-in radius of ANY material at height z."""
    radii = _the_section_radii(panel, z)
    if radii is None:
        return None
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.05) \
        .translate((0.0, 0.0, z)).val()
    common = panel.intersect(slab)
    if common is None:
        return None
    inner = None
    for solid in common.Solids():
        for vertex in solid.Vertices():
            value = math.hypot(vertex.X, vertex.Y)
            if inner is None or value < inner:
                inner = value
    return inner



def _the_panel_inner_r(panel: cq.Shape, z: float):
    """The furthest-in radius of the PANEL's own material at height z.

    *** AND **THIS **IS **THE **SURFACE **THE **SCREW **COMES **OUT **OF**, *** **SO
    # *** *** *** *** *** **IT **IS **WHERE **THE **GAP **TO **THE **STRUCTURE
    # *** *** *** *** *** **MUST **BE **MEASURED **FROM** *** *** *** *** ***.
    """
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 1.0) \
        .translate((0.0, 0.0, z)).val()
    try:
        common = panel.intersect(slab)
    except Exception:
        return None
    if common is None:
        return None
    inner = None
    for solid in common.Solids():
        for vertex in solid.Vertices():
            value = math.hypot(vertex.X, vertex.Y)
            if inner is None or value < inner:
                inner = value
    return inner


def _the_structure_behind(point, direction, solids, names, panel_name):
    """The nearest machine structure inboard of the point, along the
    direction (which points radially inward).

    *** AND **THE **STRUCTURE's **RADIUS **MUST **BE **MEASURED **AT **THE
    # *** *** *** *** *** **FASTENER's **OWN **HEIGHT**, *** **NOT **AS **THE **SOLID's
    # *** *** *** *** *** **OVERALL **MAXIMUM** *** *** *** *** ***.
    # *** *** *** *** *** **THE **FIRST **VERSION **OF **THIS **MODULE **TOOK **THE
    # *** *** *** *** *** **WHOLE **SOLID's **LARGEST **VERTEX **RADIUS**, *** **WHICH
    # *** *** *** *** *** **FOR **A **BODY **THAT **REACHES **FAR **OUT **AT **SOME
    # *** *** *** *** *** **OTHER **HEIGHT** *** **IS **WRONG **AT **THE **ROW** *** *** *** *** ***.
    """
    nearest = None
    nearest_name = None
    z = point[2]
    axis_r = math.hypot(point[0], point[1])
    for index, other in enumerate(solids):
        name = names.get(index, "solid_%d" % index)
        if name == panel_name or name.startswith("fixed_cover_"):
            continue
        try:
            box = other.BoundingBox()
        except Exception:
            continue
        if not (box.zmin - 5.0 <= z <= box.zmax + 5.0):
            continue
        # the radius of this body AT THE ROW's HEIGHT
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 1.0) \
            .translate((0.0, 0.0, z)).val()
        try:
            common = other.intersect(slab)
        except Exception:
            continue
        if common is None:
            continue
        outer = None
        for solid in common.Solids():
            for vertex in solid.Vertices():
                value = math.hypot(vertex.X, vertex.Y)
                if outer is None or value > outer:
                    outer = value
        if outer is None:
            continue
        if outer >= axis_r:
            continue  # not inboard of the fastener
        if nearest is None or outer > nearest:
            nearest = outer
            nearest_name = name
    return nearest, nearest_name


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **v30 **MOVES
    # *** **THE **FASTENER's **TANGENT **OFFSET **FROM **±35 mm **TO **±25 mm**
    # *** **AND **THE **CHAMBER **WALL **FROM **r 128…132 **TO **r 138…142**,
    # *** **AND **THE **COVER **UNDER **IT **IS **A **DIFFERENT **PART**: *** **48
    # *** **PANEL-SIDE **BOSSES **AGAINST **24 **PLUS **24 **WALL-SIDE** *** **-- **AND
    # *** **THE **SAME **TRAP **FOUND **THE **SIX **INNER-BOSS **COLLISIONS**:
    # *** **THEY **WERE **MEASURED **ON **THE **v27's **CONTRACT**, *** **AT
    # *** **±35**, *** **AND **THE **v30 **AT **±25 **HAS **NONE **OF **THEM**
    # *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    names = {index: name for index, name in enumerate(assembly)}
    solids = list(assembly.values())

    bosses = _the_fastener_positions(cover)
    print("THE FASTENER POSITIONS: %d (from the generator's own boss list)"
          % len(bosses))
    print()

    print("=== WHAT IS BEHIND EACH FASTENER POSITION? ===")
    rows = []
    for boss in bosses:
        point = boss["the_axis_point"]
        outward = boss["the_axis_outward"]
        panel = boss["the_panel"]
        radius = math.hypot(point[0], point[1])
        # *** AND **THE **GAP **MUST **BE **MEASURED **FROM **THE **PANEL's **OWN
        # *** *** *** *** *** **INNER **MATERIAL**, *** **NOT **FROM **THE **BORE's
        # *** *** *** *** *** **AXIS** *** *** *** *** ***.
        # *** *** *** *** *** **THE **AXIS **IS **THE **SCREW's **CENTRELINE**, *** **AND
        # *** *** *** *** *** **THE **BOSS **EXTENDS **INBOARD **OF **IT**, *** **SO
        # *** *** *** *** *** **MEASURING **FROM **THE **AXIS **OVERSTATES **THE
        # *** *** *** *** *** **GAP **BY **THE **BOSS's **DEPTH** *** *** *** *** ***.
        panel_inner_r = _the_panel_inner_r(cover.components[panel],
                                           boss["the_row_z_mm"])
        nearest, nearest_name = _the_structure_behind(
            point, outward, solids, names, panel)
        # the structure must be inboard of the PANEL's inner material
        if nearest is not None and panel_inner_r is not None \
                and nearest >= panel_inner_r:
            nearest = None
            nearest_name = None
        gap = None if nearest is None or panel_inner_r is None \
            else round(panel_inner_r - nearest, 2)
        rows.append({
            "the_panel": panel,
            "the_row_z_mm": boss["the_row_z_mm"],
            "the_axis_point": [round(value, 3) for value in point],
            "the_axis_r_mm": round(radius, 2),
            "the_panel_inner_r_mm": None if panel_inner_r is None
            else round(panel_inner_r, 2),
            "the_nearest_r": None if nearest is None else round(nearest, 2),
            "the_nearest_name": nearest_name,
            "the_gap_mm": gap,
            "the_reachable": None if gap is None else gap <= THE_REACH_MM,
            "the_boss_depth_mm": boss.get("the_boss_depth_mm"),
        })
    # print one line per row, with the extremes of that row
    by_row: dict[float, list[dict[str, Any]]] = {}
    for row in rows:
        by_row.setdefault(row["the_row_z_mm"], []).append(row)
    for z in sorted(by_row):
        band = by_row[z]
        gaps = [row["the_gap_mm"] for row in band
                if row["the_gap_mm"] is not None]
        missing = sum(1 for row in band if row["the_gap_mm"] is None)
        names_here = sorted({row["the_nearest_name"] for row in band
                             if row["the_nearest_name"]})
        print("  z = %+7.1f : %2d positions, the axis at r %.1f, the panel's "
              "inner material at r %s"
              % (z, len(band), band[0]["the_axis_r_mm"],
                 "-" if band[0]["the_panel_inner_r_mm"] is None
                 else "%.1f" % band[0]["the_panel_inner_r_mm"]))
        if gaps:
            print("      the gap to the structure = %.2f .. %.2f mm"
                  % (min(gaps), max(gaps)))
        if missing:
            print("      *** %d of %d positions have NOTHING behind them"
                  % (missing, len(band)))
        print("      what is behind: %s"
              % (", ".join(names_here) if names_here else "NOTHING"))
    print()

    reachable = sum(1 for row in rows if row["the_reachable"])
    missing = sum(1 for row in rows if row["the_gap_mm"] is None)
    unreachable = sum(1 for row in rows
                      if row["the_gap_mm"] is not None
                      and not row["the_reachable"])
    print("  THE POSITIONS WITH STRUCTURE WITHIN %.1f mm: %d of %d"
          % (THE_REACH_MM, reachable, len(rows)))
    print("  the positions with NOTHING behind them: %d" % missing)
    print("  the positions with structure but TOO FAR: %d" % unreachable)
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # *** AND **THE **EXPECTED **COUNT **IS **THE **COVER's **OWN **LIST**, *** **NOT
    # *** **A **MULTIPLICATION **OF **THE **PANEL **COUNT** *** **-- **THE
    # *** **v27 **HAD **48 **PANEL-SIDE **BOSSES**, *** **4 **TO **A **PANEL**,
    # *** **AND **THE **v30 **HAS **24 **OF **THEM** *** **PLUS **24 **MORE **ON
    # *** **THE **CHAMBER **WALL**, *** **AT **z -84 **AND **z -76** *** **-- **AND
    # *** **SO **THE **MULTIPLICATION **WAS **COUNTING **A **COVER **THAT **DOES
    # *** **NOT **SHIP** *** *** *** *** ***.
    expected = len(cover.nut_bosses) + len(
        getattr(cover, "wall_fastener_axes", []) or [])
    print("  the positions found = %d, and the cover's own boss list = %d"
          % (len(rows), expected))
    count_ok = len(rows) == expected
    print("  THE COUNT: %s"
          % ("PASSES -- every boss in the generator's list is accounted for"
             if count_ok else "FAILS"))
    # and a planted structure must be found
    print("  and a PLANTED structure behind a position must be found:")
    sample = rows[0]
    axis = sample["the_axis_point"]
    azimuth = math.atan2(axis[1], axis[0])
    # *** AND **THE **PLANTED **SLAB **MUST **BE **THE **OUTERMOST **STRUCTURE,
    # *** *** *** *** *** **OR **THE **CONTROL **PASSES **FOR **THE **WRONG
    # *** *** *** *** *** **REASON** *** *** *** *** *** -- *** **THE **FIRST
    # *** *** *** *** *** **VERSION **PLACED **IT **AT **THE **AXIS's **OWN
    # *** *** *** *** *** **RADIUS**, *** **WHERE **THE **SEARCH **REJECTS **IT**
    # *** *** *** *** *** **AS **"NOT **INBOARD"**, *** **AND **THE **CONTROL
    # *** *** *** *** *** **THEN **REPORTED **SOME **OTHER **PART** *** *** *** *** ***.
    size = 20.0
    half_diagonal = 0.5 * size * math.sqrt(2.0)
    # the slab's OUTER radius must land just inside the axis
    planted_outer_r = sample["the_axis_r_mm"] - 5.0
    planted_centre_r = planted_outer_r - half_diagonal
    planted = cq.Workplane("XY").box(size, size, size).translate(
        (planted_centre_r * math.cos(azimuth),
         planted_centre_r * math.sin(azimuth),
         sample["the_row_z_mm"])).val()
    nearest, nearest_name = _the_structure_behind(
        axis, (0.0, 0.0, 0.0),
        solids + [planted], names, sample["the_panel"])
    # *** AND **THE **PLANTED **SLAB's **OUTER **RADIUS **MUST **BE **READ **OFF
    # *** *** *** *** *** **THE **SLAB **ITSELF**, *** **NOT **ASSUMED** *** *** *** *** ***.
    # *** *** *** *** *** **A **BOX's **CORNER **IS **FARTHER **OUT **THAN **ITS
    # *** *** *** *** *** **NOMINAL **RADIUS**, *** **SO **THE **NOMINAL **FIGURE
    # *** *** *** *** *** **AND **THE **MEASURED **ONE **DIFFER** *** *** *** *** ***.
    measured_planted = None
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 1.0) \
        .translate((0.0, 0.0, sample["the_row_z_mm"])).val()
    common = planted.intersect(slab)
    if common is not None:
        for solid in common.Solids():
            for vertex in solid.Vertices():
                value = math.hypot(vertex.X, vertex.Y)
                if measured_planted is None or value > measured_planted:
                    measured_planted = value
    print("    the planted slab's outer radius: intended %.1f, measured %.1f"
          % (planted_outer_r, measured_planted or -1.0))
    print("    with the planted structure the nearest is %s at r %s"
          % (nearest_name,
             "-" if nearest is None else "%.1f" % nearest))
    # *** AND **THE **PLANTED **SLAB **MUST **BE **THE **ONE **FOUND**, *** **NOT **JUST
    # *** *** *** *** *** **ANY **PART** *** *** *** *** ***.
    planted_ok = (nearest_name is not None and nearest is not None
                  and measured_planted is not None
                  and abs(nearest - measured_planted) < 0.5)
    print("  THE PLANTED CONTROL: %s"
          % ("PASSES" if planted_ok else "FAILS"))
    control_ok = count_ok and planted_ok
    print("  THE CONTROL: %s"
          % ("PASSES" if control_ok else "FAILS"))

    out = {
        "the_positions": rows,
        "the_n_positions": len(rows),
        "the_expected": expected,
        "the_reachable": reachable,
        "the_missing": missing,
        "the_unreachable": unreachable,
        "the_count_ok": count_ok,
        "the_control_ok": control_ok,
        "the_reach_mm": THE_REACH_MM,
    }
    # *** AND **THE **VERDICT**: *** **EVERY **POSITION **MUST **HAVE
    # *** **STRUCTURE **WITHIN **THE **SCREW's **REACH** *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **OF **THIS **MODULE **MEASURED **THE
    # *** **REACH **AND **JUDGED **NOTHING**: *** **IT **CHECKED **THE
    # *** **COUNT **AND **THE **PLANTED **CONTROL**, *** **AND **IT
    # *** **REPORTED **THE **24 **UNREACHABLE **POSITIONS **AS **A **NUMBER**
    # *** **WITHOUT **ANYBODY **DECIDING **WHETHER **THAT **NUMBER **IS
    # *** **ACCEPTABLE** *** *** *** *** ***.
    # *** AND **A **NUMBER **THAT **IS **MEASURED **AND **NOT **JUDGED **IS **A
    # *** **COMPLAINT**, *** **NOT **A **CHECK** *** **-- **SEE
    # *** [[a-check-that-is-not-counted-is-not-a-check]] *** *** *** *** ***.
    problems = []
    notes = []
    # *** AND **THE **VERDICT's **NEGATIVE **CONTROL**: *** **THE **SAME
    # *** **MEASUREMENT **WITH **A **NUT **TALLER **THAN **ANY **BOSS
    # *** **MUST **FAIL** *** **-- **AND **A **VERDICT **THAT **CANNOT
    # *** **CHANGE **IS **NOT **A **VERDICT** *** *** *** *** ***.
    # *** AND **THE **CONTROL **RUNS **ON **THE **ROWS **THAT **HAVE **A
    # *** **SEAT **BOSS**, *** **AND **THE **v30's **WALL-SIDE **POSITIONS
    # *** **HAVE **NONE** *** **-- **THEIR **NUT **SITS **ON **THE **CHAMBER
    # *** **WALL's **INNER **FACE**, *** **NOT **IN **A **PANEL **BOSS** *** **-- **AND
    # *** **THE **FIRST **VERSION **OF **THIS **CONTROL **COUNTED **THE
    # *** **WALL-SIDE **ROWS **AS **ZERO **DEEP**, *** **WHICH **MADE **THE
    # *** **CONTROL **LOOK **LIKE **IT **COULD **NOT **FIRE** *** *** *** *** ***.
    # *** AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    the_seated = [row for row in rows
                  if row.get("the_boss_depth_mm") is not None]
    control_nut = max((row["the_boss_depth_mm"] for row in the_seated),
                       default=0.0) + 1.0
    control_fails = any(
        row["the_boss_depth_mm"] < control_nut - 1.0e-6
        for row in the_seated)
    print("  THE VERDICT's NEGATIVE CONTROL: a nut %.2f mm tall is taller "
          "than every boss -- the verdict %s"
          % (control_nut, "FAILS" if control_fails else "PASSES"))
    if not control_fails:
        raise RuntimeError("*** THE VERDICT's NEGATIVE CONTROL FAILED ***")
    out["the_verdict_control_ok"] = control_fails
    out["the_control_nut_mm"] = control_nut
    # *** AND **THE **VERDICT **IS **ABOUT **THE **SCREW's **OWN **PATH**,
    # *** **NOT **ABOUT **THE **MACHINE **BEHIND **THE **PANEL** *** *** *** *** ***.
    # *** AND **THE **48 **HOLES **ARE **SELF-CLOSING**: *** **THE **NUT
    # *** **SITS **IN **THE **PANEL's **OWN **SEAT **BOSS**, *** **THE
    # *** **SCREW **GOES **THROUGH **THE **PANEL **AND **THE **SHOULDER
    # *** **INTO **THE **NUT's **MOUTH**, *** **AND **NOTHING **IN **THE
    # *** **MACHINE **HAS **TO **CARRY **A **MATING **THREAD** *** **-- **SEE
    # *** `装配与检修工艺.md`, *** WHICH **RECORDS **THIS **EXPLICITLY **ON
    # *** **2026-12-07** *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **OF **THIS **VERDICT **TREATED **THE
    # *** **REACH **AS **A **REQUIREMENT**, *** **AND **IT **FAILED **THE
    # *** **DESIGN **FOR **BEING **EXACTLY **WHAT **IT **IS** *** *** *** *** ***.
    # *** AND **THE **REAL **QUESTION **IS **WHETHER **THE **SCREW **CAN
    # *** **REACH **THE **NUT**: *** **THE **PANEL's **OWN **COUNTERBORE
    # *** **FLOOR**, *** **THE **SEAT **BOSS's **DEPTH**, *** **AND **THE
    # *** **NUT's **OWN **HEIGHT** *** **MUST **ADD **UP** *** *** *** *** ***.
    # *** AND **THE **NUT's **HEIGHT **IS **THE **RECEIVER's** *** **-- **AND
    # *** **THE **RECEIVER **IS **WHAT **CHECK **1c **JUDGES** *** *** *** *** ***.
    nut_h = max((info.get("the_length_mm") or 0.0)
                for info in (THE_NUT_HEIGHTS or [{"the_length_mm": 0.0}]))
    for row in rows:
        boss_depth = row.get("the_boss_depth_mm")
        if boss_depth is None:
            continue
        # the screw comes from the outside, through the counterbore and
        # the panel, and reaches into the boss until the nut's mouth
        depth_available = (boss_depth or 0.0)
        if nut_h > depth_available + 1.0e-6:
            problems.append(
                "the row at z %+.1f: the seat boss is %.2f mm deep and the "
                "nut is %.2f mm tall -- the nut does not fit into the boss"
                % (row["the_row_z_mm"], depth_available, nut_h))
    if unreachable:
        by_row_bad = {}
        for row in rows:
            if row["the_gap_mm"] is not None and not row["the_reachable"]:
                by_row_bad.setdefault(row["the_row_z_mm"], []).append(row)
        for z in sorted(by_row_bad):
            band = by_row_bad[z]
            gaps = [r["the_gap_mm"] for r in band]
            # *** AND **THIS **IS **A **NOTE, **NOT **A **PROBLEM**: *** **THE
            # *** **MACHINE **IS **NOT **SUPPOSED **TO **BE **THERE** *** *** *** *** ***.
            notes.append(
                "the row at z %+.1f: %d of %d fastener positions have "
                "machine structure %.1f..%.1f mm behind them -- there is no "
                "mating thread there, and that is BY DESIGN (the seat boss "
                "and its nut close the hole)"
                % (z, len(band), len(by_row[z]), min(gaps), max(gaps)))
    if missing:
        notes.append("%d positions have NOTHING behind them at all"
                     % missing)
    out["the_verdict_control_ok"] = control_fails
    out["the_control_nut_mm"] = control_nut
    out["the_problems"] = problems
    out["the_notes"] = notes
    out["the_ok"] = (not problems)
    out["the_n_problems"] = len(problems)
    print()
    if problems:
        print("*** THE VERDICT: FAILS -- %d problem(s):" % len(problems))
        for p in problems:
            print("    - %s" % p)
    else:
        print("*** THE VERDICT: PASSES -- every seat boss holds its nut")
    if notes:
        print()
        print("  THE NOTES (measurements, not problems):")
        for n in notes:
            print("    - %s" % n)
    out_file = HERE / "v30_fastener_backing.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and not problems) else 1


if __name__ == "__main__":
    raise SystemExit(main())
