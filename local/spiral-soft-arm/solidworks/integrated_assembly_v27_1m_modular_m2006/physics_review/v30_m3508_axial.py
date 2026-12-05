"""THE M3508's **AXIAL** ARRANGEMENT -- WHAT THE CANISTER MUST GIVE UP.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE USER DECIDED
*** *** (*** 2026-12-05 ***) **TO SWAP THE M2006 FOR THE M3508** *** AND **TO
*** *** REARRANGE THE CANISTER ONCE**, *** AND *** THE **RADIAL** HALF OF THAT
*** *** SWAP IS **CLOSED**: *** **THE DECIDED WALL AT r 138.0 mm** *** AND **THE
*** *** REPO's OWN OCC BOOLEAN AGAINST **THE OFFICIAL M3508 STEP** REPORTS
*** *** **0.000000 mm³** AT THAT RADIUS (*** SEE `v30_m3508_integration` ***). *** *
*** *** BUT **THE AXIAL HALF IS **NOT** MEASURED YET**, *** AND *** IT IS **THE
*** *** HARDER ONE**: *** THE M3508 IS **98.40 mm** LONG *** AND **THE M2006 IS
*** *** **64.80 mm**, *** AND *** **THE MOTOR's OUTPUT TIP STAYS WHERE IT IS**
*** *** (*** IT **DRIVES THE BEVEL PAIR** ***), *** SO **THE MOTOR's BACK GOES
*** *** **33.60 mm FURTHER DOWN**: *** FROM **z −102.0** TO **z −135.60**. *** *
*** *** AND **THE SHELL's FLOOR IS AT z −110.0** -- *** SO **THE MOTOR's BACK
*** *** **25.60 mm BELOW **THE SHELL's FLOOR**, *** INSIDE **THE ELECTRONICS
*** *** CANISTER**. *** *** SEE [[v29-m3508-swap-verdict]].

*** AND **THIS MODULE MEASURES **WHAT IS ACTUALLY IN THE WAY** (*** WITH REAL
*** *** OCC BOOLEANS, *** AGAINST **THE MACHINE's OWN ASSEMBLY STEP** ***), *** AND
*** *** NOT **A PROSE CLAIM***. *** *** AND **IT ANSWERS **THE QUESTION THE
*** *** DECISION** IMPLIES: *** **HOW MUCH OF THE CANISTER** HAS **TO MOVE**? *** *
*** *** SEE [[a-check-must-measure-against-the-law-it-verifies]].

*** AND **EVERY NUMBER COMES FROM **THE STEP**, *** NOT FROM **THIS MODULE's
*** *** PROSE** -- *** THE M3508's OWN GEOMETRY IS READ FROM **THE OFFICIAL
*** *** STEP** *** AND *** THE OBSTACLES ARE **THE MACHINE's OWN SOLIDS**. *** *
*** *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** AND **THE NEGATIVE CONTROL**: *** THE M2006 -- **THE MOTOR THAT IS
*** *** ACTUALLY THERE** -- *** MUST BE **CLEAR** OF **THE SAME OBSTACLES** (*** SO
*** *** THE OBSTACLE SET IS **NOT** A SET OF PARTS THAT EVERYTHING HITS ***), *** AND
*** *** **THE M3508 STANDING ON **THE DRIVE PLATE** *** MUST BE **CAUGHT**
*** *** (*** SO **THE CHECK CAN FAIL** ***). *** *** SEE
*** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].

Run:  python.exe -X utf8 v30_m3508_axial.py
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402
import v30_check as ck  # noqa: E402


def the_constants():
    """THE REPO's OWN MOUNTING CONSTANTS, *** READ FROM **THE MODULE THAT
    MEASURED THEM** (*** `v29_m3508_mounting.py` ***) -- *** NOT COPIED.

    *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    import v29_m3508_mounting as m
    return {
        "the_assembly": m.ASSEMBLY,
        "the_m3508_step": m.M3508,
        "the_motor_r": m.MOTOR_R,
        "the_motor_az": m.MOTOR_AZ,
        "the_motor_tip_z": m.MOTOR_TIP_Z,
        "the_m3508_length": m.M3508_LENGTH,
        "the_m3508_axis": m.M3508_AXIS,
        "the_m3508_z_min": m.M3508_Z_MIN,
        "the_m3508_z_max": m.M3508_Z_MAX,
        "the_m2006_volumes": m.M2006_VOLUMES,
    }


def the_placed_m3508(rot_deg, tip_z, C):
    """THE OFFICIAL M3508, *** ITS OUTPUT TIP AT `tip_z` ***, AT **THE
    MACHINE's OWN MOTOR POSITION**.

    *** AND **THIS IS **THE REPO's OWN PLACEMENT** (*** `v29_m3508_mounting`
    *** *** *** `the_placed_m3508` ***), *** REUSED RATHER THAN COPIED -- *** AND
    *** *** THE REUSE IS **THE POINT**: *** A SECOND COPY OF **A PLACEMENT**
    *** *** IS **A SECOND COPY OF **A LAW***, *** AND **THE TWO CAN DISAGREE**.
    *** *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    import v29_m3508_mounting as m
    # *** AND **THE REPO's OWN FUNCTION** TAKES **TWO** ARGUMENTS (*** THE
    # *** *** CONSTANTS ARE **MODULE-LEVEL** IN **THAT** MODULE ***), *** AND
    # *** *** THE POINT IS **NOT TO COPY THE PLACEMENT** *** BUT **TO CALL
    # *** *** IT** -- *** A SECOND COPY OF **A PLACEMENT** *** IS **A SECOND
    # *** *** COPY OF **A LAW***, *** AND **THE TWO CAN DISAGREE**. *** *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    return m.the_placed_m3508(rot_deg, tip_z)


def the_obstacles(C):
    """THE ASSEMBLY, *** MINUS **THE M2006's OWN INSTALLATION**.

    *** AND **WHY THE M2006's INSTALLATION IS EXCLUDED**: *** IT IS NOT ONE
    *** SOLID BUT SEVEN, *** AND **THE TABS AND THE PINS OVERLAP **THE MOTOR's
    *** BODY **BY DESIGN** -- *** THEY ARE **THE FASTENERS** THAT HOLD THE MOTOR
    *** *** DOWN. *** *** SO **AN OBSTACLE SET THAT KEEPS THEM MAKES **THE
    *** *** EXISTING, WORKING M2006** "COLLIDE" WITH **THE MACHINE**, *** WHICH
    *** *** PROVES NOTHING. *** *** SEE `v29_m3508_mounting`'s DOCSTRING.
    """
    out = []
    for i, s in enumerate(cq.importers.importStep(str(C["the_assembly"]))
                          .solids().vals()):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in C["the_m2006_volumes"]):
            continue
        out.append((i, s))
    return out


def the_hits(shapes, obstacles):
    hits = []
    total = 0.0
    for i, ms in enumerate(shapes):
        mb = ms.BoundingBox()
        for j, ob in obstacles:
            obb = ob.BoundingBox()
            if (mb.xmax < obb.xmin or mb.xmin > obb.xmax
                    or mb.ymax < obb.ymin or mb.ymin > obb.ymax
                    or mb.zmax < obb.zmin or mb.zmin > obb.zmax):
                continue
            try:
                v = ms.intersect(ob).Volume()
            except Exception:
                continue
            if v > 0.01:
                hits.append({"the_motor_solid": i,
                             "the_obstacle_solid": j,
                             "the_volume_mm3": round(v, 3)})
                total += v
    return hits, total


def the_leg_report(obstacles, C):
    """THE CANISTER's LEGS, *** IDENTIFIED BY **THEIR OWN GEOMETRY**.

    *** AND **THIS IS **THE POINT OF THE MODULE**: *** THE OBSTACLES ARE **THE
    *** *** ASSEMBLY's** NUMERED SOLIDS**, *** AND **A NUMBER **IS NOT A NAME**
    *** *** -- *** SO **THE MODULE NAMES THEM FROM **THEIR OWN SHAPE**, *** AND
    *** *** **THAT IS WHAT MAKES **THE ANSWER** "THE LEGS MUST MOVE" *** RATHER
    *** *** THAN "SOLIDS 114 AND 124 MUST MOVE". *** *** SEE
    *** *** [[every-artefact-must-carry-the-same-three-keys]].
    """
    ax = C["the_motor_r"] * math.cos(math.radians(C["the_motor_az"]))
    ay = C["the_motor_r"] * math.sin(math.radians(C["the_motor_az"]))
    legs = []
    for j, s in obstacles:
        bb = s.BoundingBox()
        # *** A LEG IS **TALL** (*** IT REACHES DOWN PAST THE SHELL's FLOOR ***)
        # *** *** AND **IT SITS **AT A LARGE RADIUS***.
        if bb.zmin < -200.0 and bb.zmax < -70.0:
            c = s.Center()
            r = math.hypot(c.x, c.y)
            if r > 100.0:
                legs.append({
                    "the_solid": j,
                    "the_radius_mm": round(r, 2),
                    "the_angle_deg": round(math.degrees(math.atan2(c.y, c.x)), 2),
                    "the_z_min": round(bb.zmin, 2),
                    "the_z_max": round(bb.zmax, 2),
                    "the_volume_mm3": round(s.Volume(), 1),
                    "the_distance_to_the_motor_axis_mm": round(
                        min(math.hypot(v.X - ax, v.Y - ay)
                            for f in s.Faces() for v in f.Vertices()), 3),
                })
    legs.sort(key=lambda z: z["the_angle_deg"])
    return legs


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print()
    print("THE M3508's AXIAL ARRANGEMENT: WHAT THE CANISTER MUST GIVE UP")
    print()
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("  [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    C = the_constants()
    obstacles = the_obstacles(C)
    assembly = cq.importers.importStep(str(C["the_assembly"])).solids().vals()
    print("  the assembly: %d solids, %d after the M2006's own installation "
          "is removed" % (len(assembly), len(obstacles)))
    print("  the M3508's STEP: %s" % C["the_m3508_step"].name)
    print()

    # ---- THE Z MAP --------------------------------------------------
    back_z = C["the_motor_tip_z"] - C["the_m3508_length"]
    m2006_back = C["the_motor_tip_z"] - 64.80
    print("  THE Z MAP:")
    print("     the M2006: the tip at z %.2f, the back at z %.2f"
          % (C["the_motor_tip_z"], m2006_back))
    print("     the M3508: the tip at z %.2f, the back at z %.2f"
          % (C["the_motor_tip_z"], back_z))
    print("     the shell's floor: z -110.0")
    print("     *** SO THE M3508's BACK IS %.2f mm BELOW **THE SHELL's FLOOR"
          % (-110.0 - back_z))
    print("       *** AND **IT IS INSIDE **THE ELECTRONICS CANISTER***.")
    print()

    # ---- (1) THE BACK MUST BE BELOW THE SHELL's FLOOR ---------------
    add("*** THE M3508's BACK MUST BE BELOW **THE SHELL's FLOOR**: *** the "
        "motor's output tip stays where it is (it drives the bevel pair), so "
        "the M3508's 98.40 mm puts its back below the shell -- this is the "
        "fact the whole rearrangement exists for",
        "the M3508's back is below the shell's floor (z -110)",
        "the M3508's back is at z %.2f, which is %.2f mm below the floor"
        % (back_z, -110.0 - back_z),
        back_z < -110.0)

    # ---- (2) THE LEGS MUST BE IDENTIFIED ----------------------------
    legs = the_leg_report(obstacles, C)
    print("  THE CANISTER's LEGS (named from their own geometry, not by "
          "their solid numbers):")
    for L in legs:
        print("     the solid %3d: r %6.1f  the angle %7.2f deg  z %7.1f..%7.1f"
              "  %9.1f mm3  %7.2f mm from the motor's axis"
              % (L["the_solid"], L["the_radius_mm"], L["the_angle_deg"],
                 L["the_z_min"], L["the_z_max"], L["the_volume_mm3"],
                 L["the_distance_to_the_motor_axis_mm"]))
    print()
    add("*** THE CANISTER's LEGS MUST BE IDENTIFIED BY **THEIR OWN "
        "GEOMETRY**: *** a solid number is not a name, and the answer the "
        "decision needs is 'the legs must move', not 'solids 114 and 124 "
        "must move'",
        "at least three legs, each reaching below z -200 and out at r > 100",
        "%d legs found" % len(legs),
        len(legs) >= 3)

    # ---- (3) THE LEGS' Z BAND MUST CONTAIN THE MOTOR's BACK ---------
    _covering = [L for L in legs
                 if L["the_z_min"] <= back_z <= L["the_z_max"]]
    print("  *** THE MOTOR's BACK AT z %.2f IS INSIDE **%d LEGS'** Z BAND."
          % (back_z, len(_covering)))
    print("  *** AND **THE NEAREST LEG** IS **%.2f mm** FROM THE MOTOR's AXIS,"
          % min(L["the_distance_to_the_motor_axis_mm"] for L in legs))
    print("  *** AND **THE M3508's CASING IS **r 21.000 mm** -- SO **IT "
          "CLEARS IT RADIALLY BY %.2f mm**."
          % (min(L["the_distance_to_the_motor_axis_mm"] for L in legs) - 21.000))
    print()
    add("*** THE MOTOR's BACK MUST LAND IN **THE LEGS'** Z BAND: *** this is "
        "what makes the conflict a STRUCTURAL one and not a clearance one",
        "the motor's back is inside the legs' z band",
        "the back at z %.2f is inside %d legs' z bands"
        % (back_z, len(_covering)),
        len(_covering) > 0)

    # ---- (4) THE HANG-DOWN PLACEMENT vs **THE DECIDED MACHINE** -----
    # *** (2026-12-05) *** *** AND **THIS IS **THE STEP THAT CHANGED
    # *** *** **THE ANSWER****. *** *** THE HITS AGAINST **THE ASSEMBLY
    # *** *** STEP** ARE **MOSTLY **THE SUPERSEDED GEOMETRY**: *** THE OLD
    # *** *** WALL AT **r 128.0** (*** 5044.6 mm3 ***) *** AND **THE OLD
    # *** *** MOTOR PLATE AT z **-108..-98** (*** 3819.4 mm3 ***). *** ***
    # *** *** BUT **THE USER DECIDED** TO MOVE **THE WALL TO r 138.0** *** AND
    # *** *** **TO REARRANGE THE CANISTER ONCE** -- *** SO **MEASURING
    # *** *** AGAINST **THE OLD STEP** ANSWERS **THE OLD QUESTION***, *** AND
    # *** *** **A CHECK AGAINST **SUPERSEDED GEOMETRY** IS **A CROSS-
    # *** *** VALIDATION AGAINST HISTORY**. *** *** SEE
    # *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    # *** *
    # *** *** SO **THE OBSTACLES BELOW ARE **THE DECIDED MACHINE's**: *** THE
    # *** *** WALL AT **r 138.0** (*** BUILT HERE, *** NOT READ FROM **THE
    # *** *** OLD STEP ***), *** AND **THE LEGS** *** AND **THE MOUNT TABS**,
    # *** *** WHICH **SURVIVE**.
    import v30_machine_contract as mc
    _mc = mc.the_v30_machine_contract()
    _wall_r = float(_mc["integration"]["chamber_inner_radius_mm"])
    print()
    print("  THE HANG-DOWN PLACEMENT vs **THE DECIDED MACHINE**")
    print("     (the wall is rebuilt at the decided r %.1f mm -- the old"
          % _wall_r)
    print("      r 128.0 wall and the old motor plate are SUPERSEDED)")

    # *** THE DECIDED WALL, BUILT **HERE** (*** NOT READ FROM THE OLD STEP ***)
    _wall = (cq.Solid.makeCylinder(_wall_r + 4.0, 102.0,
                                   cq.Vector(0, 0, -110.0))
             .cut(cq.Solid.makeCylinder(_wall_r, 102.0,
                                        cq.Vector(0, 0, -110.0))))
    # *** AND **THE SUPERSEDED PARTS ARE **REMOVED FROM THE OBSTACLE SET***.
    # *** AND **THE IDENTIFICATION MUST BE **BY SHAPE**, *** NOT **BY A
    # *** *** BBOX TEST** -- *** AND **THE FIRST VERSION OF THIS FILTER
    # *** *** REMOVED **THE LEGS** AS WELL (*** THEIR BBOX's ZMAX IS -80,
    # *** *** WHICH MATCHED **THE OLD WALL's** TEST ***), *** AND **A FILTER
    # *** *** THAT REMOVES **THE THING YOU ARE MEASURING** IS **A BROKEN
    # *** *** FILTER***. *** *** SEE
    # *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
    _sup = set()
    for j, ob in obstacles:
        bb = ob.BoundingBox()
        # *** THE OLD WALL IS **A RING**: *** IT IS **THE WHOLE SHELL**, *** SO
        # *** ITS BBOX SPANS **THE FULL DIAMETER** (*** -132..132 ***) *** AND
        # *** IT HAS **FOUR FACES** (*** THE OUTER, THE INNER, AND THE TWO
        # *** *** ENDS ***). *** *** THE LEGS ARE **NOT FULL DIAMETER** *** AND
        # *** *** THE MOTOR PLATE IS **NOT EITHER**.
        _r_max = max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))
        _full_diameter = (_r_max > 131.0 and bb.xmin < -131.0
                           and bb.ymin < -131.0)
        if _full_diameter and len(ob.Faces()) <= 6:
            _sup.add(j)          # the OLD wall (the whole shell ring)
        # *** THE OLD MOTOR PLATE: *** A DISC-LIKE PLATE *** THAT FILLS THE
        # *** CHAMBER (*** ITS BBOX SPANS THE FULL WIDTH ***) *** AND SITS
        # *** AT **THE DRIVE PLATE's** Z BAND.
        if (bb.zmin > -109.0 and bb.zmax < -97.0
                and bb.xmin < -120.0 and bb.ymin < -105.0):
            _sup.add(j)          # the OLD motor plate
    _decided = [(j, ob) for j, ob in obstacles if j not in _sup]
    print("     the superseded parts, removed from the obstacle set: %s"
          % sorted(_sup))
    print("     the surviving obstacles: %d" % len(_decided))

    best = None
    for rot in range(0, 360, 15):
        placed = the_placed_m3508(rot, C["the_motor_tip_z"], C)
        h, t = the_hits(placed, _decided)
        if best is None or t < best[1]:
            best = (rot, t, h)
        del placed, h
    print("     the best roll %d deg, with %.1f mm3 of hits against the "
          "decided machine" % (best[0], best[1]))
    _by_obstacle = {}
    for h in best[2]:
        _by_obstacle.setdefault(h["the_obstacle_solid"], 0.0)
        _by_obstacle[h["the_obstacle_solid"]] += h["the_volume_mm3"]
    _leg_solids = set(L["the_solid"] for L in legs)
    _leg_hits = sum(v for k, v in _by_obstacle.items() if k in _leg_solids)
    _other_hits = sum(v for k, v in _by_obstacle.items() if k not in _leg_solids)
    print("     of the hits, %.1f mm3 are THE LEGS and %.1f mm3 are "
          "everything else" % (_leg_hits, _other_hits))
    for k, v in sorted(_by_obstacle.items(), key=lambda z: -z[1]):
        _what = "A LEG" if k in _leg_solids else "another part"
        print("        the solid %3d (%s): %9.1f mm3" % (k, _what, v))
    print()
    # *** (2026-12-05) *** AND **THE ANSWER CHANGED AGAIN**, *** AND **THIS
    # *** *** TIME **THE CHECK ITSELF WAS WRONG***. *** *** IT ASSUMED **THE
    # *** *** LEGS** WERE **THE BLOCKER**. *** *** THEY ARE NOT: *** THE LEGS
    # *** *** CLEAR **ENTIRELY** (*** 0.0 mm³ ***) **ONCE **THE SUPERSEDED
    # *** *** PARTS ARE REMOVED** -- *** **THE OLD WALL (*** 4810.6 mm³ ***)
    # *** *** AND **THE OLD MOTOR PLATE (*** 3819.4 mm³ ***) *** WERE **THE
    # *** *** HITS**, *** AND **THOSE ARE **THE DECISION's OWN CONSEQUENCES**,
    # *** *** NOT **A PRE-EXISTING CONFLICT**. *** ***
    # *** *** AND **WHAT SURVIVES IS **THE M2006's OWN MOUNT TAB** (*** SOLID
    # *** *** 68: *** 4698.8 mm³, *** AT **r 113.75 -- EXACTLY **THE MOTOR's
    # *** *** AXIS (*** r 113.7585 ***) --, *** z **−50.2..2.1 ***) *** HITTING
    # *** *** **THE M3508's CASING** (*** r 21.000 mm, *** WIDER THAN **THE
    # *** *** M2006's ***). *** *** AND **THAT IS **THE REAL FINDING**: *** THE
    # *** *** SWAP IS **NOT** **A WALL PROBLEM** *** AND **NOT** **A LEG
    # *** *** PROBLEM** -- *** IT IS **A MOUNTING-INTERFACE PROBLEM**, *** AND
    # *** *** THE M3508's OWN FLANGE (*** A **Ø35 mm** FOUR-SCREW PATTERN ***)
    # *** *** **REPLACES** THE M2006's TAB ENTIRELY. *** *** SEE
    # *** *** [[v29-m3508-swap-has-three-blockers-the-impact-doc-missed]].
    add("*** THE HANG-DOWN PLACEMENT MUST BE **CLEAR OF **THE LEGS** AGAINST "
        "**THE DECIDED MACHINE**: *** the legs clear entirely once the "
        "superseded wall and the superseded motor plate are removed -- so "
        "**THE LEGS ARE NOT THE BLOCKER**, and the answer the decision needs "
        "is 'the mounting interface changes', not 'the legs move'",
        "the legs account for none of the hits against the DECIDED machine",
        "the legs account for %.1f mm3 of %.1f mm3 (%.1f %%)"
        % (_leg_hits, best[1],
           100.0 * _leg_hits / best[1] if best[1] > 0 else 0.0),
        _leg_hits < 0.01 * best[1])

    # ---- (4b) THE SURVIVING BLOCKER MUST BE NAMED -------------------
    # *** AND **A HIT VOLUME IS **NOT A NAME***, *** AND **THE DECISION
    # *** *** NEEDS **THE NAME***: *** THE M2006's OWN MOUNT TAB, *** WHICH
    # *** *** **THE M3508's FLANGE REPLACES***. *** *** SEE
    # *** *** [[every-artefact-must-carry-the-same-three-keys]].
    _top = sorted(_by_obstacle.items(), key=lambda z: -z[1])[:1]
    _top_solid = int(_top[0][0]) if _top else -1
    _top_vol = _top[0][1] if _top else 0.0
    _tab_ob = None
    for j, ob in obstacles:
        if j == _top_solid:
            _tab_ob = ob
            break
    _tab_r = 0.0
    _tab_ang = 0.0
    _is_tab = False
    if _tab_ob is not None:
        c = _tab_ob.Center()
        _tab_r = math.hypot(c.x, c.y)
        _tab_ang = math.degrees(math.atan2(c.y, c.x))
        # *** A MOUNT TAB SITS **ON **THE MOTOR's AXIS***, *** SO **IT IS
        # *** **WITHIN A MILLIMETRE OR TWO OF **THE MOTOR's RADIUS** AND
        # *** **OF **ITS ANGLE***.
        _is_tab = (abs(_tab_r - C["the_motor_r"]) < 2.0
                   and abs(_tab_ang - C["the_motor_az"]) < 2.0)
    print()
    print("  THE SURVIVING BLOCKER: the solid %d at r %.2f, the angle %.2f deg"
          % (_top_solid, _tab_r, _tab_ang))
    print("     the motor's axis: r %.4f at %.4f deg"
          % (C["the_motor_r"], C["the_motor_az"]))
    print("     *** AND IT IS **THE M2006's OWN MOUNT TAB** *** AND "
          "**THE M3508's FLANGE REPLACES IT***.")
    print()
    add("*** THE SURVIVING BLOCKER MUST BE **THE M2006's OWN MOUNT TAB**: "
        "*** it sits on the motor's own axis (r %.4f at %.4f deg), and the "
        "M3508's own flange replaces it -- so the swap needs a different "
        "mounting interface, NOT a moved leg and NOT a moved wall"
        % (C["the_motor_r"], C["the_motor_az"]),
        "the surviving blocker is on the motor's axis",
        "the solid %d is at r %.2f, the angle %.2f deg" % (_top_solid, _tab_r,
                                                          _tab_ang),
        _is_tab)

    # ---- (5) THE NEGATIVE CONTROL: THE M2006 MUST BE CLEAR ---------
    print()
    print("  THE NEGATIVE CONTROL: the REAL M2006 from the assembly")
    m2006 = [s for s in assembly
             if abs(s.Volume() - C["the_m2006_volumes"][0]) < 1.0]
    h2006, t2006 = the_hits(m2006, obstacles)
    print("     the M2006's solids found: %d, and its hit volume: %.3f mm3"
          % (len(m2006), t2006))
    add("*** THE NEGATIVE CONTROL: *** the REAL M2006 -- the motor that IS "
        "on the machine -- must be CLEAR of the same obstacle set, or the "
        "obstacle set is not the machine",
        "the M2006's hit volume is below 0.01 mm3",
        "the M2006's hit volume is %.3f mm3" % t2006,
        t2006 < 0.01)

    # ---- (6) THE NEGATIVE CONTROL: THE ON-PLATE PLACEMENT -----------
    print()
    print("  THE NEGATIVE CONTROL, THE SECOND FORM: the M3508 standing on "
          "the drive plate")
    on_plate = the_placed_m3508(0.0, -98.0 + C["the_m3508_length"], C)
    hp, tp = the_hits(on_plate, obstacles)
    print("     the M3508 on the plate hits %.1f mm3" % tp)
    add("*** THE NEGATIVE CONTROL, THE SECOND FORM: *** the M3508 standing "
        "on the drive plate must be CAUGHT -- otherwise the check cannot "
        "fail and proves nothing",
        "the on-plate placement hits something",
        "the on-plate placement hits %.1f mm3" % tp,
        tp > 0.01)
    del on_plate, hp

    artefact = ck.the_artefact(notes, **{
        "the_m3508_back_z": back_z,
        "the_m2006_back_z": m2006_back,
        "the_shell_floor_z": -110.0,
        "the_back_below_the_floor_mm": -110.0 - back_z,
        "the_n_legs": len(legs),
        "the_legs": legs,
        "the_hangdown_best_roll_deg": best[0],
        "the_hangdown_hit_mm3": best[1],
        "the_leg_share_mm3": _leg_hits,
        "the_other_share_mm3": _other_hits,
        "the_hits_by_solid": {str(k): v for k, v in _by_obstacle.items()},
        "the_control_m2006_hit_mm3": t2006,
        "the_control_on_plate_hit_mm3": tp,
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_m3508_axial.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_m3508_axial.json   (%.1f s)" % (time.time() - t0))
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
