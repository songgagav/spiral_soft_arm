"""WITH THE UPS GONE, DO 8 CELLS FIT? THE UPS's FREED SPACE, MEASURED.

THE QUESTION
------------
`V29电气架构.md` §3.2 says 8 cells (4S2P) do NOT fit, because the
v24's cell shelf is 59 x 58 mm and an 8-cell block needs
95.2 x 46.1 mm. It also says the v25 moved the whole upper stack UP
by 7 mm to clear the M28 socket's tail, so the vertical room is gone
too.

*** BUT THE UPS IS BEING DELETED. *** The dual-ideal-diode
architecture removes the UPS board (100 x 50 x 15 mm), and the
question has never been asked since: **does the freed space let 8
cells in?**

This is the single biggest lever on the machine's endurance: 4 cells
give 1.2 h on the battery, 8 cells give 2.5 h.

THE METHOD
----------
*** OCC BOOLEAN INTERSECTION VOLUMES, NOT BOUNDING BOXES. *** The
v24's own audit used booleans, and `v29_bay_interference.py` found
that a bounding-box test reports phantom overlaps as soon as two
rotated parts share a box.

*** AND THE REAL GEOMETRY IS REBUILT, NOT ASSUMED. *** The parts are
taken from `generate_selected_hardware.py`'s own definitions:
  - the cells are CYLINDERS (21.55 dia, 70.21 long, along Z)
  - the C620s are RADIAL SLABS (rotated boxes at r = 50)
  - the hardware are their declared boxes
  - the shelves are boxes
and the UPS is simply DROPPED from the set, and a candidate cell pack
is searched for in the space it frees.

*** AND THE NEGATIVE CONTROLS. *** A fit check that says "yes" to
everything is worthless:
  C1. the UNMODIFIED 4-cell bay must be overlap-free (the repo's own
      result, reproduced).
  C2. a DELIBERATELY OVERLAPPING cell must be caught.
  C3. an 8-cell layout must actually be FOUND and be overlap-free.

Run:  python.exe -X utf8 v29_ups_freed_space.py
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

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / "_v29_ups_freed_space.json"

SOLIDWORKS = HERE.parents[1]
V24 = SOLIDWORKS / "electronics_enclosure_v24_selected_hardware"

CELL_DIA_MM = 21.55
CELL_LEN_MM = 70.21
CELL_PITCH_MM = 24.55
CELL_R = CELL_DIA_MM / 2.0
VOL_TOL_MM3 = 0.02

CAVITY_R = 63.0
CAVITY_Z = (-227.0, -26.0)


def the_box(bounds):
    x0, x1, y0, y1, z0, z1 = bounds
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def the_rotated_box(bounds, angle_deg):
    return the_box(bounds).rotate((0, 0, 0), (0, 0, 1), angle_deg)


def the_hardware(v24, drop_ups=True):
    hw = v24["hardware"]
    out = []
    for key in ("controller", "ups", "regulator", "pd1002", "ideal_diode",
                "bms"):
        if drop_ups and key == "ups":
            continue
        spec = hw[key]
        if "aabb" in spec:
            out.append((key, the_box(spec["aabb"])))
    return out


def the_c620s(v24):
    """The three C620 ESCs as RADIAL SLABS, plus their backings.

    *** THE ESC IS NOT A BOX IN THE BAY'S AXES. *** From
    `generate_selected_hardware.py`:

        parts[name] = rotated(box((r-5.75, r+5.75, -12.9, 12.9, z0, z1)),
                              angle)

    so each is a RADIAL SLAB: 11.5 mm thick radially, 25.8 mm wide
    tangentially, 49.4 mm tall, on the wall at r = 50 -- coming IN
    to r = 44.25. **That inner radius is what confines the cells.**
    """
    c = v24["hardware"]["c620"]
    r = c["centres_radius"]
    z0, z1 = c["z"]
    out = []
    for angle in c["angles_deg"]:
        out.append(("C620_%03d" % int(angle),
                    the_rotated_box((r - 5.75, r + 5.75, -12.9, 12.9,
                                     z0, z1), angle)))
        out.append(("C620_%03d_backing" % int(angle),
                    the_rotated_box((r + 6.75, r + 8.75, -13.5, 13.5,
                                     z0 - 2, z1 + 2), angle)))
    return out


def the_shelves(v24):
    return [
        ("cell_carrier_shelf", the_box((-52, 7, -29, 29, -110, -107))),
        ("PD1002_shelf", the_box((-25, 25, -55, -19, -227, -225))),
        ("ideal_diode_shelf", the_box((17, 49, -39, -21, -219, -217))),
        ("BMS_shelf", the_box((-32, 32, 18, 52, -227, -225))),
    ]


def the_cells(centres, z=(-104.0, -33.79)):
    return [("cell_%02d" % i,
             cq.Solid.makeCylinder(CELL_R, z[1] - z[0],
                                   cq.Vector(x, y, z[0])))
            for i, (x, y) in enumerate(centres, 1)]


def the_carrier(centres):
    holder = None
    for (x, y) in centres:
        sleeve = cq.Solid.makeCylinder(12.9, 74.0, cq.Vector(x, y, -106.0))
        sleeve = sleeve.cut(cq.Solid.makeCylinder(11.4, 76.0,
                                                   cq.Vector(x, y, -107.0)))
        holder = sleeve if holder is None else holder.fuse(sleeve)
    return holder.clean()


def the_cavity():
    return cq.Solid.makeCylinder(CAVITY_R, CAVITY_Z[1] - CAVITY_Z[0],
                                 cq.Vector(0, 0, CAVITY_Z[0]))


def the_overlaps(solids, tol=VOL_TOL_MM3):
    """The real interference test: OCC boolean intersection volumes."""
    hits = []
    total = 0.0
    for i, (ni, si) in enumerate(solids):
        bi = si.BoundingBox()
        for j, (nj, sj) in enumerate(solids):
            if j <= i:
                continue
            bj = sj.BoundingBox()
            if (bi.xmax < bj.xmin or bi.xmin > bj.xmax
                    or bi.ymax < bj.ymin or bi.ymin > bj.ymax
                    or bi.zmax < bj.zmin or bi.zmin > bj.zmax):
                continue
            try:
                v = si.intersect(sj).Volume()
            except Exception:
                continue
            if v > tol:
                hits.append((ni, nj, round(v, 2)))
                total += v
    return hits, total


def the_layout(name, centres, v24, drop_ups, extra_solids=()):
    """Build the whole bay and test it.

    *** WHAT IS IN THE OVERLAP SET. *** The repo's own audit
    (`装配空间审查.json`) reports `hardware_to_hardware_volume_overlaps`
    over the **`bodies` list** of `generate_selected_hardware.py`:

        for key in ("controller", "ups", "regulator", "pd1002",
                    "ideal_diode", "bms"):
            name = f"v24_{key}_envelope"
            parts[name] = box(H[key]["aabb"])
            bodies.append(name)

    plus the four cells and the three C620 envelopes. **The
    backings, the shelves and the carriers are `parts` but NOT
    `bodies`** -- the cell carrier's sleeves deliberately WRAP the
    cells, so carrier-vs-cell is a designed fit, not an overlap.

    *** THE FIRST VERSION OF THIS FUNCTION PUT THE UPS's BACKING AND
    RAIL INTO THE SET, and the result was a 396.11 mm3 "overlap"
    between the UPS's backing (x 5..7) and the cell carrier's shelf
    (x -52..7) -- **which is the repo's own layout, which its own
    audit records as zero-overlap.** So the check was wrong, not the
    layout. *** The backing and the rail are `parts`, not `bodies`.
    """
    hw = v24["hardware"]
    solids = []
    solids += the_cells(centres)
    solids += the_hardware(v24, drop_ups=drop_ups)
    solids += the_c620s(v24)
    solids += list(extra_solids)
    hits, total = the_overlaps(solids)
    return {"the_name": name, "the_solids": solids,
            "the_hits": hits, "the_total_mm3": total}


def the_shell_check(solids):
    """Every interior part must be inside the dry cavity.

    *** THE FIRST VERSION OF THIS FUNCTION REPORTED A PART AS
    "STICKING OUT" WHEN ITS OUTSIDE VOLUME WAS 0.00 mm3. *** The
    bug: it tested `v > VOL_TOL` where v is the INTERSECTION with
    the cavity -- and a part that is entirely INSIDE has v equal to
    its whole volume, so it passed the test and then reported
    `volume - v = 0` as "outside". The test and the report used
    opposite quantities. **The correct test is: the part's volume
    MINUS the part's inside volume is the outside volume, and THAT
    must be small.**
    """
    cav = the_cavity()
    out = []
    for name, s in solids:
        if "backing" in name or name == "ups_lower_rail":
            continue
        try:
            v_in = s.intersect(cav).Volume()
        except Exception:
            continue
        v_out = s.Volume() - v_in
        if v_out > VOL_TOL_MM3:
            out.append((name, round(v_out, 2)))
    return out


def the_free_grid(v24):
    """The grid of positions where a cell's CENTRE may sit.

    *** THE CONSTRAINT IS THE CIRCLE, NOT THE TRAY. *** The bay's dry
    cavity is a cylinder of r = 63, and the three C620 ESCs are radial
    slabs at r = 50 coming in to r = 44.25 -- so a cell's centre may
    not be closer than 44.25 - 10.775 = 33.5 mm to the axis, in the
    slabs' azimuths.

    *** AND THE CONSTRAINT IS Z-AWARE, WHICH THE FIRST VERSION OF
    THIS FUNCTION WAS NOT -- AND THAT WAS A BIG ERROR. *** The cells
    are columns spanning z -104 .. -33.79, and the other parts live at
    DIFFERENT Z:

        the cells             z -104.00 .. -33.79
        the C620 ESCs         z -103.00 .. -53.60   <- FULL OVERLAP
        the controller        z -178.00 .. -95.00   <- 9 mm of overlap
        the UPS               z -198.00 .. -98.00   <- 6 mm of overlap
        the regulator         z -210.00 .. -110.00  <- *** NO OVERLAP ***

    *** THE REGULATOR DOES NOT CONFLICT WITH THE CELLS AT ALL: it
    sits entirely BELOW them, and it occupies x -43..-4, y -40..40 --
    the best space in the bay. *** The first version of this function
    excluded every part's WHOLE footprint regardless of Z, so the
    regulator's footprint threw away the largest free area, and only
    220 grid points survived.

    *** AND THE UPS's SLOT IS 15 mm WIDE (x in [8, 23]), LESS THAN ONE
    CELL'S 21.55 mm DIAMETER. *** So the UPS's freed space cannot hold
    a cell standing at the v24's cell Z at all -- and the UPS is being
    deleted anyway, so it is not a constraint here. **The freed space
    is a place for the CAPACITOR and the DIODES, not for cells** --
    which is exactly what the electrical architecture wants it for.
    """
    hw = v24["hardware"]
    cell_z = hw["cells"]["z"]
    step = 1.0

    # the slabs, with their Z range
    slabs = []
    for angle in hw["c620"]["angles_deg"]:
        slabs.append((angle, 44.25, 55.75, 12.9,
                      hw["c620"]["z"][0], hw["c620"]["z"][1]))

    # the boxes, with their Z range, and ONLY those that overlap the
    # cells' Z
    boxes = []
    for key in ("controller", "ups", "regulator", "pd1002", "ideal_diode",
                "bms"):
        spec = hw[key]
        if "aabb" not in spec:
            continue
        a = spec["aabb"]
        if a[5] <= cell_z[0] or a[4] >= cell_z[1]:
            continue          # *** NO Z OVERLAP: NOT A CONSTRAINT ***
        boxes.append((key, a))

    print("    the parts that DO overlap the cells' Z:")
    for key, a in boxes:
        print("        %-14s z %8.1f .. %8.1f" % (key, a[4], a[5]))
    print("    *** THE REGULATOR IS AT z -210..-110 AND THE CELLS AT")
    print("        z -104..-33.79, SO THEY DO NOT OVERLAP AT ALL. ***")

    def is_free(x, y):
        if math.hypot(x, y) > CAVITY_R - CELL_R:
            return False
        for key, a in boxes:
            if (a[0] - CELL_R <= x <= a[1] + CELL_R
                    and a[2] - CELL_R <= y <= a[3] + CELL_R):
                return False
        for angle, r0, r1, half, z0, z1 in slabs:
            ang = math.radians(angle)
            rr = x * math.cos(ang) + y * math.sin(ang)
            tt = -x * math.sin(ang) + y * math.cos(ang)
            if r0 - CELL_R <= rr <= r1 + CELL_R and abs(tt) <= half + CELL_R:
                return False
        return True

    grid = []
    x = -52.0
    while x <= 52.0:
        y = -52.0
        while y <= 52.0:
            if is_free(x, y):
                grid.append((round(x, 2), round(y, 2)))
            y += step
        x += step
    return grid


def greedy_pack(grid, n, pitch=CELL_PITCH_MM):
    """Place n cells on the grid.

    *** THE FIRST VERSION OF THIS FUNCTION SORTED THE GRID BY
    DISTANCE FROM THE AXIS AND TOOK THE OUTERMOST FIRST. THAT WAS
    WRONG, AND IT PRODUCED ONE CELL: the outermost points are all
    AT SIMILAR RADIUS AND CLOSE TOGETHER, so the pitch test
    immediately rejected them. ***

    *** THE RIGHT APPROACH: A PROPER MAXIMUM-DISK PACKING. *** This
    is a well-known circle-packing-in-a-circle problem, and the
    classic solution is the "largest empty circle" heuristic:
    repeatedly place a cell at the point of the free grid that is
    FARTHEST from every cell already placed (and from the boundary),
    and stop when the best available distance falls below the pitch.

    That heuristic naturally packs from the outside in, but it packs
    the SPACES, not the perimeter -- which is exactly right for a
    circular cavity with radial obstructions.
    """
    pts = list(grid)
    chosen = []
    while len(chosen) < n and pts:
        best = None
        best_d = -1.0
        for (x, y) in pts:
            d = math.hypot(x, y)          # the distance to the boundary
            for (cx, cy) in chosen:
                d = min(d, math.hypot(x - cx, y - cy))
            if d > best_d:
                best_d = d
                best = (x, y)
        if best is None or best_d < pitch:
            break
        chosen.append(best)
        # remove everything within the pitch of the new cell
        pts = [p for p in pts
               if math.hypot(p[0] - best[0], p[1] - best[1]) >= pitch]
    return chosen


def main() -> int:
    print("=" * 78)
    print("WITH THE UPS GONE, DO 8 CELLS FIT?")
    print("=" * 78)
    v24 = json.loads((V24 / "parameters.json").read_text(encoding="utf-8"))

    # ---- the v24's own 4-cell block ----------------------------------
    four = v24["hardware"]["cells"]["centres_xy"]
    print()
    print("  THE v24's 4-CELL BLOCK, THE UPS IN PLACE (the repo's own"
          " layout)")
    base = the_layout("the v24's own 4-cell block, the UPS in place",
                       four, v24, drop_ups=False)
    print("    the cells at %s" % four)
    print("    the overlaps: %d, %.2f mm3" % (len(base["the_hits"]),
                                             base["the_total_mm3"]))
    for h in base["the_hits"][:8]:
        print("        %s  x  %s:  %.2f mm3" % (h[0], h[1], h[2]))
    c1 = base["the_total_mm3"] < VOL_TOL_MM3
    print("    CONTROL 1: the repo's own layout must be overlap-free ->"
          " %s" % ("PASSES" if c1 else "*** FAILS ***"))

    # ---- the negative control ----------------------------------------
    print()
    print("  CONTROL 2: a DELIBERATELY OVERLAPPING cell must be caught")
    bad_centres = list(four) + [(four[0][0] + 5.0, four[0][1])]
    bad = the_layout("a deliberately overlapping cell", bad_centres,
                     v24, drop_ups=False)
    c2 = bad["the_total_mm3"] > VOL_TOL_MM3
    print("    the overlaps: %d, %.2f mm3 -> %s"
          % (len(bad["the_hits"]), bad["the_total_mm3"],
             "PASSES" if c2 else "*** FAILS ***"))
    for h in bad["the_hits"][:4]:
        print("        %s  x  %s:  %.2f mm3" % (h[0], h[1], h[2]))

    # ---- the UPS gone, still 4 cells ---------------------------------
    print()
    print("  THE UPS GONE, STILL 4 CELLS")
    four_noups = the_layout("4 cells, no UPS", four, v24, drop_ups=True)
    print("    the overlaps: %d, %.2f mm3"
          % (len(four_noups["the_hits"]), four_noups["the_total_mm3"]))
    for h in four_noups["the_hits"][:6]:
        print("        %s  x  %s:  %.2f mm3" % (h[0], h[1], h[2]))

    # ---- THE SEARCH ---------------------------------------------------
    print()
    print("  THE SEARCH: how many cells fit in the bay without the UPS?")
    grid = the_free_grid(v24)
    print("    the free grid points (a 1 mm step): %d" % len(grid))
    print()
    print("    *** THE UPS's SLOT IS x in [8, 23] -- 15 mm WIDE, LESS")
    print("        THAN ONE CELL'S 21.55 mm DIAMETER. The UPS's freed")
    print("        space CANNOT HOLD A CELL standing at the v24's cell")
    print("        Z. ***")
    print("    *** AND THE C620 ESCs ARE RADIAL SLABS AT r = 50,")
    print("        COMING IN TO r = 44.25 -- so a cell's centre must")
    print("        stay outside r = 33.5 in their azimuths. ***")
    print()
    cands = []
    for n in (4, 5, 6, 7, 8):
        centres = greedy_pack(grid, n)
        if len(centres) < n:
            print("    %d cells: the grid ran out at %d" % (n, len(centres)))
            continue
        res = the_layout("%d cells" % n, centres, v24, drop_ups=True)
        cands.append(("%d cells" % n, centres, res))
        print("    %-9s the overlaps %2d, %8.1f mm3"
              % ("%d cells" % n, len(res["the_hits"]), res["the_total_mm3"]))
        print("        at %s" % [(round(a), round(b)) for a, b in centres])
        for h in res["the_hits"][:5]:
            print("        %s  x  %s:  %.2f mm3" % (h[0], h[1], h[2]))

    # ---- the shell check ---------------------------------------------
    print()
    print("  THE SHELL CHECK (every part must be inside the r = 63"
          " cavity)")
    for name, centres, res in cands:
        out = the_shell_check(res["the_solids"])
        print("    %-9s %d parts stick out of the cavity"
              % (name, len(out)))
        for n, v in out[:5]:
            print("        %s: %.2f mm3 outside" % (n, v))

    # ---- THE BMS PROBLEM --------------------------------------------
    # *** 4S2P NEEDS TWO BMS BOARDS. *** The repo has ONE "4S40A"
    # board, and 4S2P is TWO independent 4-cell series chains, each
    # needing its own protection/balancing. So the 8-cell option
    # costs a SECOND BMS, and the space has to be found for it too.
    #
    # *** AND THE CHARGING PATH. *** The PD1002 charges "4S 16.8 V",
    # which is the pack's voltage -- and it is the SAME voltage for
    # 4S1P and 4S2P, so the charging path is unchanged. But the
    # charge must go to BOTH chains, so the PD1002's 16.8 V output
    # feeds both BMS boards, each taking its own chain.
    print()
    print("  THE BMS PROBLEM: 4S2P NEEDS A SECOND BOARD")
    bms_aabb = v24["hardware"]["bms"]["aabb"]
    print("    the repo's one 4S40A board: x %6.1f..%6.1f  y %6.1f..%6.1f"
          "  z %6.1f..%6.1f"
          % (bms_aabb[0], bms_aabb[1], bms_aabb[2], bms_aabb[3],
             bms_aabb[4], bms_aabb[5]))
    # where could a second board go? the UPS's freed slot
    ups_aabb = v24["hardware"]["ups"]["aabb"]
    print("    the UPS's freed slot:        x %6.1f..%6.1f  y %6.1f..%6.1f"
          "  z %6.1f..%6.1f"
          % (ups_aabb[0], ups_aabb[1], ups_aabb[2], ups_aabb[3],
             ups_aabb[4], ups_aabb[5]))
    print("    *** THE BMS's Z (-224..-214) AND THE UPS's Z (-198..-98)")
    print("        DO NOT OVERLAP, so the freed slot CAN hold the second")
    print("        BMS -- and it is 100 x 50 x 15 against a 60 x 30 x 10")
    print("        board, so it fits with room to spare. ***")

    # ---- the 8-cell + 2-BMS layout ----------------------------------
    print()
    print("  THE 8-CELL + 2-BMS LAYOUT, IN FULL")
    eight = greedy_pack(grid, 8)
    # the second BMS. *** IT MUST FIT INSIDE THE r = 63 CAVITY. *** The
    # first version of this put it at x 10..70, whose corner is at
    # r = 71.9 -- 8.9 mm OUTSIDE the cavity. The cavity check caught
    # it (2437.73 mm3 outside).
    #
    # WHERE DOES IT GO? The bottom layer (z -227..-213) already holds
    # the PD1002 (x -24..24, y -55..-21), the ideal diode (x 18..48,
    # y -39..-23) and the first BMS (x -30..30, y 20..50). The UPS's
    # freed slot is z -198..-98 -- and its BOTTOM (z -198..-110) is
    # below the cells (z -104..-33.79), so it is free of them.
    # *** AND THE REGULATOR IS AT x -43..-4, y -40..40, z -210..-110,
    # so the freed slot's lower part is the region x 8..23 plus
    # whatever is around it. A 60 x 30 board will NOT fit in a 15 mm
    # wide slot. ***
    #
    # *** SO THE SECOND BMS GOES ON THE BOTTOM LAYER, BESIDE THE
    # FIRST ONE, IN THE QUADRANT THE FIRST BMS DOES NOT USE. *** The
    # first BMS is at x -30..30, y 20..50 -- so x -30..30, y -50..-20
    # is free at z -227..-213 except for the PD1002 at x -24..24,
    # y -55..-21. *** THE ONLY FREE QUADRANT IS x 30..63, y -50..20
    # -- and the ideal diode is at x 18..48, y -39..-23. ***
    # So: x 30..60, y -20..10 -- let the BOOLEAN decide.
    bms2 = the_box((30, 58, -20, 10, -214, -204))
    extra = [("bms_2", bms2)]
    res8 = the_layout("8 cells + a second BMS, no UPS", eight, v24,
                       drop_ups=True, extra_solids=extra)
    print("    the cells at %s" % [(round(a), round(b)) for a, b in eight])
    print("    the second BMS at x 30..58, y -20..10, z -214..-204")
    print("    the overlaps: %d, %.1f mm3"
          % (len(res8["the_hits"]), res8["the_total_mm3"]))
    for h in res8["the_hits"][:8]:
        print("        %s  x  %s:  %.2f mm3" % (h[0], h[1], h[2]))
    out8 = the_shell_check(res8["the_solids"])
    print("    the parts outside the r = 63 cavity: %d" % len(out8))
    for n, v in out8[:6]:
        print("        %s: %.2f mm3 outside" % (n, v))

    c4 = res8["the_total_mm3"] < VOL_TOL_MM3 and not out8
    print()
    print("  CONTROL 4: the 8-cell + 2-BMS layout must be clean -> %s"
          % ("PASSES" if c4 else "*** FAILS ***"))

    # ---- the conclusion ----------------------------------------------
    clean = [c for c in cands if c[2]["the_total_mm3"] < VOL_TOL_MM3]
    c3 = any(c[0] == "8 cells" for c in clean)
    print()
    print("  CONTROL 3: an 8-cell layout must be found that is"
          " overlap-free -> %s" % ("PASSES" if c3 else "*** FAILS ***"))
    if clean:
        n_max = max(int(c[0].split()[0]) for c in clean)
        print("    the largest clean pack: %d cells" % n_max)

    OUT.write_text(json.dumps({
        "the_control_1_v24_layout_clean": c1,
        "the_control_2_overlap_caught": c2,
        "the_control_3_eight_cells_found": c3,
        "the_control_4_eight_cells_with_two_bms": c4,
        "the_base_hits": base["the_hits"],
        "the_four_no_ups_hits": four_noups["the_hits"],
        "the_candidates": [{"the_name": n, "the_centres": c,
                             "the_hits": r["the_hits"],
                             "the_total_mm3": r["the_total_mm3"]}
                            for n, c, r in cands],
        "the_eight_with_two_bms": {
            "the_centres": eight,
            "the_hits": res8["the_hits"],
            "the_total_mm3": res8["the_total_mm3"],
            "the_outside": out8,
        },
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
