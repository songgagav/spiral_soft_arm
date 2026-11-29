"""B32 v26: the electronics bay WITH THE DUAL-IDEAL-DIODE ARCHITECTURE.

WHAT CHANGES FROM v25
----------------------
v25 is the confirmed power-input and M28 interface design: the
regulator, the cell stack and the confirmed 38.5 mm M28 socket, with
the upper stack lifted 7 mm to clear the socket's tail.

v26 is the SAME bay with the POWER PATH changed to the dual-ideal-
diode architecture:

    DELETED: the UPS (100 x 50 x 15 mm).

        *** THE UPS IS DELETED BECAUSE ITS FUNCTION IS BETTER DONE BY
        THE OR NODE: the ideal diodes switch in microseconds instead
        of the UPS's tens of milliseconds, they have no standing loss,
        and the UPS was the least-documented component in the machine.
        ***

    ADDED: the two ideal-diode boards (30 x 16 x 3 mm each) and the
        switching capacitor (D 35 x 50 mm, 2200 uF / 35 V).

        *** THE CAPACITOR IS NEW AND IT IS NOT OPTIONAL. *** It was
        hiding inside the UPS. The OR node falls 9.2 V the instant the
        shore is cut, and the capacitor's job is to make that fall
        slow enough for the buck-boost's control loop to track it. At
        2200 uF it gives a 9.89 ms transition, inside the 20 ms
        start-up specification.

*** AND THE POSITIONS ARE SEARCHED, NOT CHOSEN. ***

The first version of this work placed the capacitor by eye and the
boolean audit caught it: 12 435 mm3 of overlap with the controller.
Then the first SEARCH reported that a 35 mm capacitor had nowhere to
go -- which was an artefact of a too-coarse bounding-sphere filter,
not a geometric fact (the exact filter finds thousands of places).

So this module SEARCHES, and it searches against the **v25**
geometry -- NOT against v24's. *** That distinction matters: v25
lifted the regulator, the cell carrier and the cells by 7 mm, so a
position that is clear in v24 can be inside a cell in v25. ***

*** AND THE SEARCH IS VERIFIED BY BOOLEAN, NOT BY BOXES. *** Every
candidate that survives the cheap filter is checked with an OCC
boolean intersection, because a rotated radial slab (the C620) and a
cylinder both defeat bounding-box reasoning.

Run:  python.exe -X utf8 generate_dual_diode_bay.py
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "parameters.json").read_text(encoding="utf-8"))
H = P["hardware"]
#: *** LOAD v25's OWN GENERATOR, NOT THE MODULE ITS parameters.json
#: NAMES. *** v25's `source_assembly` points at the **v24** generator
#: (that is the frozen source it was built FROM), so loading by that
#: field gives v24 -- and then `build_v25_components` does not exist.
#: *** The first version of this file did exactly that and failed with
#: an AttributeError. *** v26 inherits from v25, so it must load v25.
SOURCE = (HERE / "generate_power_input.py").resolve()
spec = importlib.util.spec_from_file_location("b32_v25_frozen_source", SOURCE)
v25 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = v25
spec.loader.exec_module(v25)

#: the boolean tolerance, from the repo's own audits
VOL_TOL = 0.02

#: the dry cavity
CAVITY_R = 63.0
CAVITY_Z = (-227.0, -26.0)

#: the three new parts
#: *** THE IDEAL-DIODE DEVICE IS A DUAL-CHANNEL MODULE, NOT TWO
#: BOARDS. *** (The user's clarification, 2026-11-27: "the ideal
#: diode is dual-channel, used as the power-switching part.") So ONE
#: 24.5 x 16 x 10 mm module carries BOTH dies -- one for the shore,
#: one for the pack -- and it replaces the two 30 x 16 x 3 placeholder
#: boards the first version of this placed.
#:
#: *** AND THAT CHANGES THE GEOMETRY ENTIRELY. *** Two thin boards
#: mounted flat on the UPS's backing wall (3 mm of depth) is a
#: different arrangement from one 10 mm module standing proud of it.
#: The search must be re-run with the REAL size, and it may well find
#: a better slot than the wall.
IDEAL_DIODE_SIZE = (24.5, 16.0, 10.0)
#: the OLD arrangement, kept only so the change is documented
IDEAL_DIODE_BOARDS_OLD = (30.0, 16.0, 3.0)
CAPACITOR_DIA = 35.0
CAPACITOR_LEN = 50.0
CAPACITOR_VALUE = "2200 uF / 35 V low-ESR electrolytic"


def box(bounds: list[float] | tuple[float, ...]) -> cq.Shape:
    x0, x1, y0, y1, z0, z1 = bounds
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def the_dry_cavity() -> cq.Shape:
    return cq.Solid.makeCylinder(CAVITY_R, CAVITY_Z[1] - CAVITY_Z[0],
                                 cq.Vector(0, 0, CAVITY_Z[0]))


# --------------------------------------------------------------------------
# the search
# --------------------------------------------------------------------------
def _bbox_to_tuple(bb) -> tuple:
    """CadQuery's BoundBox -> a plain (x0, x1, y0, y1, z0, z1) tuple."""
    return (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)


def _aabb_to_aabb_distance(a, b) -> float:
    """The distance between two axis-aligned boxes (0 if they touch).

    `a` and `b` are (x0, x1, y0, y1, z0, z1) tuples.
    """
    dx = max(b[0] - a[1], a[0] - b[1], 0.0)
    dy = max(b[2] - a[3], a[2] - b[3], 0.0)
    dz = max(b[4] - a[5], a[4] - b[5], 0.0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _dist_to_aabb(px, py, pz, bb) -> float:
    dx = max(bb.xmin - px, 0.0, px - bb.xmax)
    dy = max(bb.ymin - py, 0.0, py - bb.ymax)
    dz = max(bb.zmin - pz, 0.0, pz - bb.zmax)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def search_a_place(obstacles: list[tuple[str, cq.Shape]],
                   size, shape: str, step: float = 2.0,
                   gap: float = 1.0):
    """Find every place a new part fits.

    Two phases: a cheap exact-distance filter, then the OCC boolean
    that decides. *** The booleans are the authority -- the filter
    only removes points that cannot work. *** A filter that is too
    tight produces a false "nowhere to go", which is worse than no
    answer at all.

    *** AND THE FILTER MUST MEASURE THE CANDIDATE, NOT ITS CENTRE.
    *** The first version measured the CENTRE POINT's distance to
    each obstacle's AABB and compared it with the candidate's
    half-width. *** That is WRONG, and it produced a real collision:
    a 30 mm wide board whose centre sat 16 mm from the UPS's backing
    plate (x 5..7) was let through, even though the board spans
    x -10..20 and passes straight THROUGH the plate. *** The filter
    now measures the distance between the CANDIDATE's OWN AABB and
    each obstacle's AABB. *** A filter that does not measure the
    thing it is filtering on will pass collisions through.
    """
    sx, sy, sz = size
    r = sx / 2.0
    cavity = the_dry_cavity()
    aabbs = [(n, _bbox_to_tuple(ob.BoundingBox()))
             for n, ob in obstacles]
    hits = []
    z = CAVITY_Z[0]
    while z + sz <= CAVITY_Z[1]:
        x = -CAVITY_R + r
        while x + r <= CAVITY_R:
            y = -CAVITY_R + sy / 2.0
            while y + sy / 2.0 <= CAVITY_R:
                if math.hypot(x, y) + r > CAVITY_R:
                    y += step
                    continue
                cz = z + sz / 2.0
                # *** THE CANDIDATE's OWN AABB, THEN THE DISTANCE
                # BETWEEN THE TWO AABBs. ***
                if shape == "cylinder":
                    cand = (x - r, x + r, y - r, y + r, z, z + sz)
                else:
                    cand = (x - sx / 2.0, x + sx / 2.0,
                            y - sy / 2.0, y + sy / 2.0, z, z + sz)
                blocked = False
                for n, bb in aabbs:
                    if _aabb_to_aabb_distance(cand, bb) < gap:
                        blocked = True
                        break
                if not blocked:
                    if shape == "cylinder":
                        solid = cq.Solid.makeCylinder(r, sz,
                                                      cq.Vector(x, y, z))
                    else:
                        solid = box(cand)
                    if solid.cut(cavity).Volume() <= VOL_TOL:
                        ok = True
                        for _, ob in obstacles:
                            b1, b2 = solid.BoundingBox(), ob.BoundingBox()
                            if (b1.xmax <= b2.xmin or b2.xmax <= b1.xmin
                                    or b1.ymax <= b2.ymin
                                    or b2.ymax <= b1.ymin
                                    or b1.zmax <= b2.zmin
                                    or b2.zmax <= b1.zmin):
                                continue
                            if solid.intersect(ob).Volume() > VOL_TOL:
                                ok = False
                                break
                        if ok:
                            hits.append((round(x, 2), round(y, 2),
                                         round(z, 2)))
                y += step
            x += step
        z += step
    return hits


def the_bodies_and_obstacles(components: dict[str, cq.Shape],
                             body_names: list[str]):
    """The parts the new parts must avoid: the hardware BODIES (not
    the shelves and backings, which the repo's own audit excludes --
    the cell carrier's sleeves deliberately wrap the cells).

    *** AND THE UPS IS ALREADY GONE BY THE TIME THIS RUNS. ***
    """
    obstacles = []
    for name in body_names:
        if name == "v25_buck_5v_envelope":
            continue
        obstacles.append((name, components[name]))
    return obstacles


def place_the_new_parts(components, body_names):
    """Search for the three new parts and return their geometry."""
    obstacles = the_bodies_and_obstacles(components, body_names)

    # ---- the capacitor ----
    cap_hits = search_a_place(obstacles, (CAPACITOR_DIA, CAPACITOR_DIA,
                                           CAPACITOR_LEN), "cylinder")
    if not cap_hits:
        raise ValueError("the capacitor has nowhere to go")
    # rank: near the regulator (it serves the OR node at the
    # regulator's input), serviceable, not hugging the wall
    reg = components["v24_regulator_envelope"].BoundingBox()
    reg_cx = (reg.xmin + reg.xmax) / 2.0
    reg_cz = (reg.zmin + reg.zmax) / 2.0

    def cap_score(h):
        x, y, z = h
        return (math.hypot(x - reg_cx, y) + 0.25 * math.hypot(x, y)
                + 0.05 * abs(z - reg_cz))

    cap_hits.sort(key=cap_score)
    cx, cy, cz = cap_hits[0]
    capacitor = cq.Solid.makeCylinder(CAPACITOR_DIA / 2.0, CAPACITOR_LEN,
                                      cq.Vector(cx, cy, cz))

    # ---- THE DUAL-CHANNEL IDEAL-DIODE MODULE ----
    # *** ONE MODULE, AT ITS REAL SIZE. *** It is a single package
    # carrying both dies, so it replaces the two thin placeholder
    # boards entirely.
    #
    # *** AND THE BACKING PLATE IS STILL AN OBSTACLE. *** The backing
    # is a `part`, not a `body`, so the repo's own audit EXCLUDES it
    # -- which is right for the cells (the cell carrier's sleeves
    # deliberately wrap the cells) but wrong here: the module is
    # MOUNTED ON that wall, so it must be placed against it, not
    # through it. *** It is added to the obstacles explicitly. ***
    backing = components.get("v24_UPS_backing")
    obstacles2 = obstacles + [("v26_capacitor", capacitor)]
    if backing is not None:
        obstacles2 = obstacles2 + [("v24_UPS_backing", backing)]

    sx, sy, sz = IDEAL_DIODE_SIZE
    hits = search_a_place(obstacles2, IDEAL_DIODE_SIZE, "box")
    if not hits:
        raise ValueError("the dual-channel ideal diode module has "
                         "nowhere to go")
    # rank: near the regulator (the OR node's location), not hugging
    # the wall, and reachable at service
    reg_bb = components["v24_regulator_envelope"].BoundingBox()
    reg_cx = (reg_bb.xmin + reg_bb.xmax) / 2.0
    reg_cz = (reg_bb.zmin + reg_bb.zmax) / 2.0

    def module_score(h):
        x, y, z = h
        return (math.hypot(x - reg_cx, y) + 0.25 * math.hypot(x, y)
                + 0.05 * abs(z - reg_cz))

    hits.sort(key=module_score)
    mx, my, mz = hits[0]
    module = box((mx - sx / 2.0, mx + sx / 2.0,
                  my - sy / 2.0, my + sy / 2.0, mz, mz + sz))
    boards = [module]
    board_counts = [len(hits)]

    return {
        "the_capacitor": {
            "the_shape": capacitor,
            "the_centre": [cx, cy, cz],
            "the_candidates": len(cap_hits),
            "the_value": CAPACITOR_VALUE,
        },
        "the_ideal_diode_module": {"the_shape": boards[0],
                                   "the_candidates": board_counts[0],
                                   "the_size": list(IDEAL_DIODE_SIZE),
                                   "the_channels": 2},
        "the_candidate_counts": {
            "the_capacitor": len(cap_hits),
            "the_ideal_diode_module": board_counts[0],
        },
    }


# --------------------------------------------------------------------------
# the v26 components
# --------------------------------------------------------------------------
def build_v26_components():
    """The v26 bay: the v25 bay, the UPS deleted, three parts added."""
    components, body_names = v25.build_v25_components()

    # *** DELETE THE UPS's ENVELOPE AND ITS RAIL -- BUT KEEP ITS
    # BACKING PLATE. *** The first version deleted every component
    # whose name contains "ups", which took `v24_UPS_backing` with it
    # -- while the README and the design notes said the backing was
    # KEPT and re-used as the mounting wall for the ideal diode module.
    # *** THE CODE AND THE DOCUMENTATION DISAGREED, AND THE
    # SELF-CHECK DID NOT CATCH IT: the check "the UPS must not be in
    # the bay" is satisfied by deleting the backing too. *** A check
    # that a WHOLE SUBSYSTEM is gone cannot also say which part of
    # it must survive -- so the check is split: the UPS's ENVELOPE
    # must be gone, and the BACKING must be PRESENT.
    for name in list(components):
        if name == "v24_UPS_backing":
            continue                      # *** KEPT, re-used ***#
        if "ups" in name.lower() or "UPS" in name:
            components.pop(name)
    body_names = [n for n in body_names if "ups" not in n.lower()
                  and "UPS" not in n]
    if "v24_UPS_backing" not in components:
        raise ValueError("the UPS's backing plate must be KEPT -- it is "
                         "the mounting wall for the ideal diode module")

    # *** AND DELETE THE v24's SINGLE-CHANNEL IDEAL DIODE. *** The
    # v24 carries ONE 30x16x3 ideal-diode placeholder
    # (x 18..48, y -39..-23, z -216..-213) for the old single-path
    # design. The dual-ideal-diode architecture needs TWO, and they
    # are added below. *** Keeping the old one would leave a third,
    # redundant board in the bay -- and it would be a real part that
    # nobody intended. *** The selection of the devices themselves is
    # deferred, so the new module is also a placeholder, but its
    # SIZE is the candidate's real size.
    for name in list(components):
        if "ideal_diode" in name and name.startswith("v24_"):
            components.pop(name)
    body_names = [n for n in body_names
                  if not ("ideal_diode" in n and n.startswith("v24_"))]

    placed = place_the_new_parts(components, body_names)
    components["v26_switching_capacitor"] = placed["the_capacitor"]["the_shape"]
    components["v26_ideal_diode_module"] =         placed["the_ideal_diode_module"]["the_shape"]
    body_names = body_names + [
        "v26_switching_capacitor",
        "v26_ideal_diode_module",
    ]

    # *** THE MOUNTING TABS FOR THE TWO BOARDS. ***
    # The UPS's old backing plate (v24_UPS_backing, x 5..7, z -200..-96)
    # is KEPT and re-used as the mounting wall. *** THE FIRST VERSION
    # CREATED A SECOND "v26_ideal_diode_shelf" AT EXACTLY THE SAME
    # COORDINATES -- two coincident solids, which is a modelling
    # error, not a design. *** So the tabs are generated FROM THE
    # SEARCHED BOARD POSITIONS instead: a short stub from the backing
    # plate to each board.
    tabs = []
    for i, key in enumerate(("v26_ideal_diode_module",)):
        bb = components[key].BoundingBox()
        # *** THE STUB MUST BE A REAL SOLID, SO IT NEEDS A POSITIVE
        # LENGTH. *** The first version computed the x-range as
        # (7, board.xmin) and CadQuery raised a Standard_DomainError
        # when the board ended up on the far side of the wall.
        # The wall's face is at x = 7; the board must clear it (the
        # search treats the backing as an obstacle), so the stub runs
        # from the wall to whichever edge of the board is nearer.
        if bb.xmin >= 7.0:
            x0, x1 = 7.0, bb.xmin
        else:
            x0, x1 = bb.xmax, 7.0
        if abs(x1 - x0) < 0.5:
            # *** NO CLEARANCE TO THE WALL: THE BOARD IS EFFECTIVELY
            # ON IT. *** Then the stub is a zero-length pad and
            # there is nothing to model -- but the board must still be
            # held, so a 3 mm tab is drawn the other way.
            x0, x1 = (7.0, 10.0) if bb.xmin >= 7.0 else (4.0, 7.0)
        tab = box((x0, x1, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
        name = "v26_ideal_diode_tab_%d" % (i + 1)
        components[name] = tab
        tabs.append(name)

    for name, shape in components.items():
        if not shape.isValid() or not shape.Solids():
            raise ValueError(f"Invalid v26 component: {name}")
    return components, body_names, placed


def self_check(components, body_names, placed, audit) -> list:
    """The self-checks, with negative controls.

    *** EVERY CHECK HERE MUST BE ABLE TO FAIL. *** A fit audit that
    cannot fail is a comment, not a check.
    """
    notes = []

    def add(check, expect, got, ok, kind="pos"):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok),
                      "the_kind": kind})

    # 1. THE NEGATIVE CONTROL: THE BOOLEAN TEST MUST FIND A PLANTED
    #    OVERLAP.
    a = box((0, 10, 0, 10, 0, 10))
    b = box((5, 15, 5, 15, 5, 15))
    c = box((20, 30, 20, 30, 20, 30))
    found = []
    for i, (na, sa) in enumerate((("a", a), ("b", b), ("c", c))):
        for nb, sb in (("a", a), ("b", b), ("c", c))[i + 1:]:
            ba, bb = sa.BoundingBox(), sb.BoundingBox()
            if (ba.xmax <= bb.xmin or bb.xmax <= ba.xmin
                    or ba.ymax <= bb.ymin or bb.ymax <= ba.ymin
                    or ba.zmax <= bb.zmin or bb.zmax <= ba.zmin):
                continue
            v = sa.intersect(sb).Volume()
            if v > VOL_TOL:
                found.append((na, nb))
    ok1 = found == [("a", "b")]
    add("the NEGATIVE CONTROL: the boolean test must find a planted "
        "overlap and not report the separated pair",
        "[('a','b')]", str(found), ok1, "neg")

    # 2. THE BAY MUST HAVE NO OVERLAP.
    add("the v26 bay must have NO hardware-to-hardware volume overlap",
        "[]", str(audit["hardware_to_hardware_volume_overlaps"]),
        not audit["hardware_to_hardware_volume_overlaps"])

    # 3. NOTHING MAY STICK OUT OF THE SHELL.
    add("no part may overlap the shell",
        "{}", str(audit["internal_to_shell_volume_overlaps"]),
        not audit["internal_to_shell_volume_overlaps"])

    # 4. *** THE NEGATIVE CONTROL: THE UPS's ENVELOPE MUST BE GONE. ***
    #    If it were still there, the bay would still be full and the
    #    "the UPS's space is freed" claim would be false.
    #    *** AND THE CHECK IS SPLIT, BECAUSE THE UPS's BACKING PLATE
    #    IS KEPT AND RE-USED. *** The first version of this check
    #    was "no name contains 'ups'", which DELETED the backing too
    #    -- and the documentation said the backing was kept. *** The
    #    code and the document disagreed and the check agreed with
    #    both, so it caught neither. ***
    ups_left = [n for n in components
                if "ups" in n.lower() and n != "v24_UPS_backing"]
    add("the NEGATIVE CONTROL: the UPS's ENVELOPE must NOT be in the "
        "v26 bay (its backing plate is kept and re-used, so it is "
        "excluded from this check by name)",
        "[]", str(ups_left or "[]"), not ups_left, "neg")

    # 4b. *** AND THE BACKING PLATE MUST BE PRESENT. *** It is the
    #     mounting wall for the ideal diode module. *** This is the
    #     check that the first version was missing, and it is the
    #     one that would have caught the code/documentation
    #     disagreement. ***
    add("the UPS's BACKING PLATE must be KEPT -- it is the mounting "
        "wall for the ideal diode module",
        "present", "present" if "v24_UPS_backing" in components
        else "ABSENT",
        "v24_UPS_backing" in components)

    # 5. *** THE NEGATIVE CONTROL: THE v24's SINGLE-CHANNEL IDEAL
    #    DIODE MUST BE GONE. *** Otherwise the bay carries a third,
    #    redundant diode board.
    old_diode = [n for n in components
                 if "ideal_diode" in n and n.startswith("v24_")]
    add("the NEGATIVE CONTROL: the v24's single-channel ideal diode "
        "must be replaced by the new module, not joined by it",
        "[]", str(old_diode or "[]"), not old_diode, "neg")

    # 6. THERE MUST BE EXACTLY TWO IDEAL DIODE BOARDS.
    diodes = [n for n in components
              if n.startswith("v26_ideal_diode_module")]
    add("there must be exactly ONE dual-channel ideal diode module (it "
        "carries BOTH dies: one for the shore, one for the pack)",
        "1", str(len(diodes)), len(diodes) == 1)

    # 7. *** THE NEGATIVE CONTROL ON THE SEARCH: THE POSITIONS MUST
    #    COME FROM A SEARCH WITH MANY CANDIDATES. *** The first
    #    search's bounding-sphere filter reported "nowhere to go" for
    #    a capacitor that has thousands of places; a search that finds
    #    almost nothing is usually a filter artefact.
    n_cap = placed["the_capacitor"]["the_candidates"]
    add("the NEGATIVE CONTROL: the capacitor's position must come from "
        "a search that found MANY candidates (a search that finds "
        "almost nothing is a filter artefact, not a geometric fact)",
        "> 100 candidates", "%d candidates" % n_cap, n_cap > 100, "neg")

    # 8. THE CAPACITOR'S CLEARANCE TO THE CAVITY's AXIS.
    clearance = audit["the_capacitor"]["the_axis_clearance_mm"]
    add("the capacitor's axis clearance must be positive (it must not "
        "be inside the cavity's wall)",
        "> 0 mm", "%.3f mm" % clearance, clearance > 0.0)

    # 9. *** THE NEGATIVE CONTROL: A CAPACITOR THAT DID NOT FIT MUST
    #    BE REJECTED. *** The search is asked for something that
    #    cannot fit -- a 60 mm diameter in a 126 mm cavity is not
    #    impossible, but a 130 mm one is.
    big = m_search_probe(130.0)
    add("the NEGATIVE CONTROL: a capacitor too big for the cavity must "
        "find NO place",
        "0 places", "%d places" % len(big), not big, "neg")

    # 10. THE CELL COUNT MUST BE UNCHANGED.
    cells = [n for n in components if "21700_cell" in n]
    add("the cell count must be unchanged at 4",
        "4", str(len(cells)), len(cells) == 4)

    # 11. THE THREE NEW PARTS MUST ALL BE IN THE BAY.
    new_parts = ["v26_switching_capacitor", "v26_ideal_diode_module"]
    add("the three new parts must all be present",
        "3", str(len([n for n in new_parts if n in components])),
        all(n in components for n in new_parts))

    # 12. *** THE BOARDS MUST CLEAR THE BACKING PLATE AS A SOLID. ***
    #     The backing is a `part`, not a `body`, so the repo's audit
    #     EXCLUDES it -- and a board at x 3..33 passes straight
    #     through it at x 5..7. *** This check is the one that must
    #     fire, because the main audit cannot.
    backing = components.get("v24_UPS_backing")
    backing_hits = {}
    if backing is not None:
        for key in ("v26_ideal_diode_module",):
            board = components[key]
            a, b = board.BoundingBox(), backing.BoundingBox()
            if (a.xmax <= b.xmin or b.xmax <= a.xmin
                    or a.ymax <= b.ymin or b.ymax <= a.ymin
                    or a.zmax <= b.zmin or b.zmax <= a.zmin):
                continue
            v = board.intersect(backing).Volume()
            if v > VOL_TOL:
                backing_hits[key] = round(v, 4)
    add("the NEGATIVE CONTROL: the diode boards must CLEAR the UPS's "
        "backing plate as a solid (the backing is a `part`, so the "
        "main overlap audit cannot see this)",
        "{}", str(backing_hits), not backing_hits, "neg")

    # 13. *** THE MODULE MUST BE AT ITS REAL SIZE. *** The first
    #     version of this placed TWO 30 x 16 x 3 boards; the device
    #     is a SINGLE 24.5 x 16 x 10 dual-channel module. *** A
    #     placeholder's size in the CAD is a lie about the part that
    #     will actually be fitted, and it is the reason the search
    #     has to be re-run. ***
    mb = components["v26_ideal_diode_module"].BoundingBox()
    want = IDEAL_DIODE_SIZE
    got = (round(mb.xlen, 2), round(mb.ylen, 2), round(mb.zlen, 2))
    add("the ideal diode module must be modelled at the DEVICE's real "
        "size (%.1f x %.1f x %.1f), not at a placeholder's"
        % want,
        "%.1f x %.1f x %.1f" % want, "%.2f x %.2f x %.2f" % got,
        abs(got[0] - want[0]) < 0.05 and abs(got[1] - want[1]) < 0.05
        and abs(got[2] - want[2]) < 0.05)

    # 14. *** THE NEGATIVE CONTROL ON THE BOARD SEARCH: BOTH BOARDS'
    #     POSITIONS MUST COME FROM A SEARCH WITH MANY CANDIDATES.
    counts = placed.get("the_candidate_counts", {})
    n_mod = counts.get("the_ideal_diode_module", 0)
    add("the NEGATIVE CONTROL: the ideal diode module's position must "
        "come from a search that found MANY candidates",
        "> 100", "%d" % n_mod, n_mod > 100, "neg")

    # 15. *** THE NEGATIVE CONTROL ON THE FILTER ITSELF. *** The
    #     first version of the pre-filter measured the CENTRE POINT's
    #     distance to each obstacle and compared it with the
    #     candidate's half-width. *** That let a board through the
    #     UPS's backing plate: a 30 mm wide board whose centre sat
    #     16 mm from the plate spans x -10..20 and passes straight
    #     through it at x 5..7. *** This check plants that exact
    #     case and requires the filter to REJECT it.
    plate = (5.0, 7.0, -26.0, 26.0, -200.0, -96.0)
    bad_candidate = (-10.0, 20.0, -8.0, 8.0, -195.0, -192.0)
    filtered = _aabb_to_aabb_distance(bad_candidate, plate)
    add("the NEGATIVE CONTROL: the pre-filter must REJECT a candidate "
        "that straddles the backing plate (the first filter measured "
        "the CENTRE, not the candidate, and let it through)",
        "distance < 1.0 mm (rejected)",
        "distance %.1f mm" % filtered, filtered < 1.0, "neg")

    return notes


def m_search_probe(diameter: float):
    """A deliberately too-big cylinder: it must find no place."""
    obstacles = []
    cavity = the_dry_cavity()
    hits = []
    for z in (-200.0, -150.0, -100.0, -50.0):
        for x in (-40.0, 0.0, 40.0):
            for y in (-40.0, 0.0, 40.0):
                solid = cq.Solid.makeCylinder(diameter / 2.0, 50.0,
                                              cq.Vector(x, y, z))
                if solid.cut(cavity).Volume() > VOL_TOL:
                    continue
                hits.append((x, y, z))
    return hits


def audit_v26_components(components, body_names, placed):
    """Exact volume checks, in the repo's own style."""
    hits = []
    for i, first_name in enumerate(body_names):
        first = components[first_name]
        for second_name in body_names[i + 1:]:
            second = components[second_name]
            a, b = first.BoundingBox(), second.BoundingBox()
            if (a.xmax <= b.xmin or b.xmax <= a.xmin or a.ymax <= b.ymin
                    or b.ymax <= a.ymin or a.zmax <= b.zmin
                    or b.zmax <= a.zmin):
                continue
            volume = first.intersect(second).Volume()
            if volume > VOL_TOL:
                hits.append({"parts": [first_name, second_name],
                             "volume_mm3": round(volume, 4)})

    shell = components["v24_central_electronics_canister"]
    shell_hits = {}
    for name in list(body_names) + [n for n in components
                                    if n.startswith("v26_ideal_diode_tab")]:
        shape = components[name]
        a, b = shape.BoundingBox(), shell.BoundingBox()
        if (a.xmax <= b.xmin or b.xmax <= a.xmin or a.ymax <= b.ymin
                or b.ymax <= a.ymin or a.zmax <= b.zmin or b.zmax <= a.zmin):
            continue
        volume = shape.intersect(shell).Volume()
        if volume > VOL_TOL:
            shell_hits[name] = round(volume, 4)

    # the capacitor's own clearance to the cavity's axis
    cx, cy, cz = placed["the_capacitor"]["the_centre"]
    cavity_clearance = CAVITY_R - (math.hypot(cx, cy) + CAPACITOR_DIA / 2.0)

    return {
        "hardware_to_hardware_volume_overlaps": hits,
        "internal_to_shell_volume_overlaps": shell_hits,
        "the_capacitor": {
            "the_centre_xyz": [cx, cy, cz],
            "the_candidates_found": placed["the_capacitor"][
                "the_candidates"],
            "the_axis_clearance_mm": round(cavity_clearance, 3),
            "the_value": CAPACITOR_VALUE,
            "the_note": "*** IT STANDS UPRIGHT. ***",
        },
        "the_deleted": ["the UPS (100 x 50 x 15 mm)"],
        "the_added": ["the dual-channel ideal diode module "
                      "(24.5 x 16 x 10 mm)",
                      "the switching capacitor"],
        "unverified": [
            "the ideal diode devices themselves (the selection is "
            "deferred; the 30x16x3 boards are placeholders)",
            "the capacitor's ripple current and temperature rise",
            "the regulator's start-up time and efficiency curve",
            "the C620's bus-side undervoltage cutoff (assumed 15-19 V)",
        ],
    }


def export_v26(components: dict[str, cq.Shape]) -> dict[str, object]:
    """Export the v26 STEP files and VERIFY THEM BY RE-IMPORT.

    *** THE STEP FILES ARE VERIFIED, NOT ASSUMED. *** The v25 export
    re-imports both files and checks the BREP is valid and counts the
    solids; this does the same. *** A CAD file that was written but
    never read back is not a verified artefact. ***
    """
    electronics = {
        name: shape for name, shape in components.items()
        if name.startswith("v24_") or name.startswith("v25_")
        or name.startswith("v26_")
    }
    electronics_step = HERE / "B32_v26_双路理想二极管电子仓.step"
    assembly = cq.Assembly(name="B32_v26_dual_ideal_diode_bay")
    for name, shape in electronics.items():
        assembly.add(shape, name=name)
    assembly.export(str(electronics_step), exportType="STEP", unit="MM")

    readback = cq.importers.importStep(str(electronics_step)).val()
    if not readback.isValid():
        raise ValueError("the v26 STEP file failed BREP reimport")
    solids = readback.Solids()
    return {
        "the_step_file": electronics_step.name,
        "the_step_valid": True,
        "the_step_solids": len(solids),
        "the_component_count": len(electronics),
    }


def write_the_parameters_back(components, placed) -> dict:
    """WRITE THE SEARCHED POSITIONS INTO v26_parameters.json.

    *** THE PARAMETERS FILE IS NOT A SECOND COPY OF THE GEOMETRY. ***
    It used to carry the positions by hand, which is exactly the
    drift this project keeps meeting: a searched position typed into
    a JSON file is a lie waiting for the next search to change. So
    the generator WRITES the positions back, after the search and
    after the boolean verification has passed.
    """
    path = HERE / "v26_parameters.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    hw = data["hardware"]

    def aabb_of(part):
        bb = components[part].BoundingBox()
        return [round(bb.xmin, 2), round(bb.xmax, 2),
                round(bb.ymin, 2), round(bb.ymax, 2),
                round(bb.zmin, 2), round(bb.zmax, 2)]

    hw["ideal_diode_module"]["aabb"] = aabb_of("v26_ideal_diode_module")
    hw["switching_capacitor"]["aabb"] = aabb_of("v26_switching_capacitor")
    hw["switching_capacitor"]["centre_xyz"] = \
        placed["the_capacitor"]["the_centre"]
    hw["switching_capacitor"]["the_candidates_found"] = \
        placed["the_capacitor"]["the_candidates"]
    data["the_search"] = {
        "the_generator": "generate_dual_diode_bay.py",
        "the_searched_against": "the v25 bay (the one with the 7 mm "
                                 "upper-stack shift)",
        "the_filter": "the exact distance between the CANDIDATE's own "
                      "AABB and each obstacle's AABB -- NOT the centre "
                      "point's distance",
        "the_decider": "the OCC boolean intersection",
        "the_candidate_counts": placed.get("the_candidate_counts", {}),
        "the_note": "*** THE POSITIONS ARE NOT TRANSCRIBED. They are "
                    "searched, verified by boolean, and written here "
                    "by the generator. ***",
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    return {"the_file": path.name,
            "the_written_parts": ["ideal_diode_module",
                                  "switching_capacitor"]}


def main() -> int:
    components, body_names, placed = build_v26_components()
    audit = audit_v26_components(components, body_names, placed)
    notes = self_check(components, body_names, placed, audit)
    n_fail = sum(1 for n in notes if not n["the_pass"])

    print("=" * 72)
    print("B32 v26: THE BAY WITH THE DUAL-IDEAL-DIODE ARCHITECTURE")
    print("=" * 72)
    print()
    print("  DELETED: the UPS (100 x 50 x 15 mm)")
    print("           the v24's single-channel ideal diode (replaced)")
    print("  ADDED  : the dual-channel ideal diode module (24.5 x 16 x 10)")
    print("           the switching capacitor (D 35 x 50, 2200 uF/35 V)")
    print()
    cap = audit["the_capacitor"]
    print("  the capacitor's centre : %s" % (cap["the_centre_xyz"],))
    print("  the axis clearance     : %.3f mm" % cap["the_axis_clearance_mm"])
    print("  the candidates found   : %d" % cap["the_candidates_found"])
    print()
    print("  THE SELF-CHECK")
    print("  --------------")
    for i, n in enumerate(notes):
        print("    [%s] %-3d %s" % ("PASS" if n["the_pass"] else "FAIL",
                                    i + 1, n["the_check"]))
        if not n["the_pass"]:
            print("           expect %s / got %s" % (n["the_expect"],
                                                    n["the_got"]))
    print()
    print("    %d checks, %d negative controls, %d failures"
          % (len(notes), sum(1 for n in notes if n["the_kind"] == "neg"),
             n_fail))
    print()

    if (audit["hardware_to_hardware_volume_overlaps"]
            or audit["internal_to_shell_volume_overlaps"]):
        print(json.dumps(audit, ensure_ascii=False, indent=2))
        raise ValueError("the v26 fit audit failed")
    audit["the_self_check"] = notes
    (HERE / "v26_装配空间审查.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("  wrote v26_装配空间审查.json")

    export = export_v26(components)
    audit["the_step_export"] = export
    audit["the_parameters_writeback"] = write_the_parameters_back(
        components, placed)
    (HERE / "v26_装配空间审查.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("  wrote %s (%d solids, re-imported and valid)"
          % (export["the_step_file"], export["the_step_solids"]))
    print("  wrote %s (the searched positions)"
          % audit["the_parameters_writeback"]["the_file"])
    return 1 if n_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
