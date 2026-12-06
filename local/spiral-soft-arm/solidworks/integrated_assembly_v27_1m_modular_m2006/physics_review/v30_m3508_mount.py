"""THE M3508's **MOUNTING INTERFACE** -- MEASURED FROM **THE OFFICIAL STEP**.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE AXIAL CHECK
*** *** (`v30_m3508_axial.py`) FOUND **THE REAL BLOCKER**: *** THE M3508's
*** *** CASING (*** r 21.000 mm ***) *** HITS **THE M2006's OWN MOUNT TAB**
*** *** (*** 538.7 mm³ ***), *** AND **THAT TAB** IS **A BESPOKE PART** (*** THE
*** *** *** V27's **REMOVABLE MOTOR CRADLE** -- *** THREE TABS BUILT IN
*** *** *** `drive_and_base.py` ***), *** NOT **A BOLT PATTERN**. *** *** SEE
*** *** *** [[v29-m3508-swap-verdict]].

*** AND **THE M3508's OWN MOUNTING** IS **A BOLT PATTERN**: *** THE OFFICIAL
*** *** README RECORDS "安装孔：4×M4×0.7" (*** FOUR M4 HOLES ***), *** AND
*** *** THE STEP's OWN GEOMETRY CONFIRMS IT. *** *** SO **THE SWAP REPLACES
*** *** **A CRADLE** WITH **A FLANGE AND FOUR SCREWS** -- *** AND **THE
*** *** MOUNTING INTERFACE** MUST BE **SPECIFIED** *** AND **MEASURED**, *** NOT
*** *** INHERITED AND NOT ASSUMED. *** ***

*** AND **EVERY NUMBER HERE IS MEASURED FROM **THE OFFICIAL STEP**, *** AND
*** *** **THE README IS CHECKED AGAINST THE MEASUREMENT** *** AS A SECOND
*** *** SOURCE. *** *** SEE [[a-check-must-measure-against-the-law-it-verifies]]
*** *** AND [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** *** AND *** **THE FINDING THAT MATTERS**: *** **THE FOUR M4 HOLES ARE **A
*** *** **Ø35.0002 mm** BOLT CIRCLE** *** WITH **THE FOUR HOLES **EXACTLY 90
*** *** deg APART** (*** **THE DEVIATION IS **0.0000 deg** ***), *** AND **THEY
*** *** ARE **CONCENTRIC WITH **THE MOTOR's AXIS** (*** **THE DEVIATION IS
*** *** **0.0000 mm** ***). *** *** AND *** **THE STEP ALSO CONTAINS **FOUR
*** *** DECOY FEATURES** ON **THE SAME CIRCLE** (*** AT **r 15.75 - 16.25 mm**
*** *** ) *** WHICH **A LOOSE FINDER** PICKS **UP INSTEAD** -- *** AND **THE
*** *** DECOYS ARE **THE NEGATIVE CONTROL** *** FOR **THE FINDER ITSELF***.

*** AND *** **THE SECOND FINDING, AND **THE ONE THAT DECIDES **THE
*** *** MACHINE's GEOMETRY**: *** **THE FOUR M4 HOLES ARE **ON **THE MOTOR's
*** *** **FLANGE** (*** THE **Ø42 FLANGE**, *** z 74.44 .. 88.44 ***), *** AND
*** *** **THE SCREWS' HEADS ARE **RECESSED 4.00 mm** IN **IT** (*** THE
*** *** COUNTERBORE's FLOOR IS AT **z 84.44** AND **THE FLANGE's TOP FACE** IS
*** *** AT **z 88.44** ***), *** AND **THE SCREWS' SHANKS REACH **DOWN TO
*** *** **z 46.64** *** INTO **THE MOTOR's OWN CAN**. *** *** SO *** **THE
*** *** *** FOUR M4 HOLES ARE **THE MOTOR's OWN ASSEMBLY SCREWS** *** AND **THE
*** *** *** FLANGE IS **NOT **A MACHINE-MOUNTING FLANGE** *** -- *** THE
*** *** *** MACHINE MUST MOUNT **THE MOTOR's **Ø42 CAN's FLANK** OR **THE
*** *** *** FLANGE's FACE** *** WITH **ITS OWN HARDWARE***. *** ***

*** AND *** **THE THIRD FINDING**: *** **THE STEP DOES NOT MODEL **THE M4
*** *** SCREW TO SCALE**: *** THE MODELLED SHANK IS **Ø3.0006 mm** (*** AND
*** *** ITS THREAD's **HELIX** IS **A 0.10 mm** STEP, *** NOT **A 0.7 mm** PITCH
*** *** ***) ***, *** SO *** **THE STEP's SCREW GEOMETRY MUST NOT BE USED AS
*** *** **THE SCREW's SIZE** -- *** THE README's "M4×0.7" IS **THE
*** *** AUTHORITY** *** AND **A REAL M4's CLEARANCE HOLE IS **Ø4.3 - 4.5 mm**.
*** *** *** SEE [[a-count-compared-against-a-radius-is-a-false-pass]].

Run:  python.exe -X utf8 v30_m3508_mount.py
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
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402
import v30_check as ck  # noqa: E402

#: THE OFFICIAL STEP -- *** READ FROM **THE REPO's OWN MODULE THAT USES IT**
#: *** (`v29_m3508_mounting.M3508`), *** NOT **A PATH BUILT HERE***: *** A
#: *** SECOND PATH IS **A SECOND COPY** *** AND *** THE THIRD COPY OF **A
#: *** FACT** IS **THE SIGNAL TO MAKE IT AN IMPORT***. *** *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
def the_m3508_step():
    import v29_m3508_mounting as m
    return m.M3508

#: THE MOTOR's AXIS IN **THE STEP's OWN COORDINATES**, *** FROM **THE
#: *** OFFICIAL README** (*** "源坐标输出轴中心约为 (-1.788736799,
#: *** 18.268279471) mm" ***).
MOTOR_AXIS_XY = (-1.788736799, 18.268279471)

#: THE M3508's CASING RADIUS, mm -- *** READ FROM **THE MODULE THAT MEASURED
#: *** IT OFF **THE STEP***.
def the_case_r():
    import v29_motor_axis_census as cen
    return cen.M3508_CASE_R

#: THE M3508's AXIAL CONSTANTS -- *** READ FROM **THE REPO's OWN MODULE**,
#: *** NOT COPIED***.
def the_axial():
    import v29_m3508_mounting as m
    return {"the_z_max": m.M3508_Z_MAX,
            "the_z_min": m.M3508_Z_MIN,
            "the_tip_z": m.MOTOR_TIP_Z}


def the_step_solids(path):
    return cq.importers.importStep(str(path)).solids().vals()


def the_m4_features(solids):
    """THE **FOUR M4 FEATURES**, FOUND BY **THEIR OWN SHAPE**.

    *** AND **THE SHAPE TEST MUST BE TIGHT**, *** BECAUSE **THE STEP ALSO
    *** CONTAINS **FOUR DECOY FEATURES** (*** THE SOLIDS 0, 1, 2 AND 3 ***)
    *** THAT **SIT ON **THE SAME CIRCLE** (*** AT **r 15.75 - 16.25 mm** ***)
    *** AND *** THAT **ARE **THE SCREW's **RELIEF** HOLES**, *** NOT **THE
    *** *** SCREWS***. *** *** AND **A LOOSE TEST PICKS **THE DECOYS** UP
    *** *** INSTEAD** (*** AND THEN THE BOLT CIRCLE COMES OUT AT Ø31.5 mm
    *** *** AND **THE ANGLES COME OUT AT **14.25 deg SPACING** *** INSTEAD OF
    *** **90 deg** ***). *** *** SEE
    *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].

    *** AND **THE FEATURE** IS **THE MODELLED SCREW**: *** IT IS **TALL**
    *** (*** > 20 mm ***), *** ON **THE 35 mm CIRCLE**, *** AND **NARROW**
    *** (*** < 8 mm ACROSS ***).
    """
    out = []
    for i, s in enumerate(solids):
        bb = s.BoundingBox()
        c = s.Center()
        r = math.hypot(c.x - MOTOR_AXIS_XY[0], c.y - MOTOR_AXIS_XY[1])
        if ((bb.zmax - bb.zmin) > 20.0 and abs(r - 17.5) < 0.05
                and (bb.xmax - bb.xmin) < 8.0 and (bb.ymax - bb.ymin) < 8.0
                and s.Volume() < 1000.0):
            out.append({"the_solid": i, "the_x": c.x, "the_y": c.y,
                        "the_r": r,
                        "the_angle_deg": math.degrees(
                            math.atan2(c.y - MOTOR_AXIS_XY[1],
                                       c.x - MOTOR_AXIS_XY[0])),
                        "the_z_min": bb.zmin, "the_z_max": bb.zmax,
                        "the_volume_mm3": s.Volume()})
    return out


def the_decoys(solids):
    """THE **FOUR DECOY FEATURES** -- *** THE RELIEF HOLES ON **THE SAME
    CIRCLE** *** THAT **A LOOSE FINDER PICKS UP***. *** *** AND *** THEY MUST
    *** **BE REJECTED**, *** OR **THE BOLT CIRCLE** IS **MEASURED WRONG***.
    """
    out = []
    for i, s in enumerate(solids):
        bb = s.BoundingBox()
        c = s.Center()
        r = math.hypot(c.x - MOTOR_AXIS_XY[0], c.y - MOTOR_AXIS_XY[1])
        if 15.0 < r < 17.0 and s.Volume() < 1000.0:
            out.append({"the_solid": i, "the_r": r,
                        "the_angle_deg": math.degrees(
                            math.atan2(c.y - MOTOR_AXIS_XY[1],
                                       c.x - MOTOR_AXIS_XY[0])),
                        "the_volume_mm3": s.Volume()})
    return out


def the_shank_dia(solid):
    """THE MODELLED SCREW's **SHANK DIAMETER** AND **ITS HEAD's DIAMETER**,
    *** FROM **THE SOLID's OWN VERTICES** ABOUT **ITS OWN AXIS***."""
    c = solid.Center()
    rs = [math.hypot(v.X - c.x, v.Y - c.y) for v in solid.Vertices()]
    rs = [r for r in rs if r > 0.05]
    if not rs:
        return None
    return {"the_shank_dia_mm": 2.0 * min(rs),
            "the_max_dia_mm": 2.0 * max(rs)}


def the_flange(solids):
    """THE MOTOR's **Ø42 FLANGE**: *** THE SOLID THAT **CARRIES** THE FOUR M4
    FEATURES** AT **ITS OWN TOP END***.

    *** AND **IT IS FOUND BY **THE FEATURES**, *** NOT **BY A LITERAL INDEX**,
    *** AND *** **IT IS THE SOLID **THE FEATURE ACTUALLY TOUCHES** (*** THE
    *** *** BOOLEAN ***), *** SO **IT IS **THE REAL CARRIER** *** AND **NOT
    *** *** **A NEIGHBOUR** *** THAT **HAPPENS TO BE NEARBY***.
    """
    feat = the_m4_features(solids)
    if not feat:
        return None
    f = feat[0]
    for i, s in enumerate(solids):
        try:
            v = s.intersect(solids[f["the_solid"]]).Volume()
        except Exception:
            continue
        if v > 1e-4 and s.Volume() > 1000.0:
            bb = s.BoundingBox()
            rv = [math.hypot(vv.X - MOTOR_AXIS_XY[0], vv.Y - MOTOR_AXIS_XY[1])
                  for vv in s.Vertices()]
            return {"the_solid": i, "the_z_min": bb.zmin, "the_z_max": bb.zmax,
                    "the_outer_r": max(rv), "the_inner_r": min(rv),
                    "the_touch_mm3": v}
    return None


def main() -> int:
    print("=" * 78)
    print()
    print("THE M3508's MOUNTING INTERFACE, MEASURED FROM THE OFFICIAL STEP")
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

    M3508_STEP = the_m3508_step()
    if not M3508_STEP.exists():
        print("  *** THE OFFICIAL STEP IS MISSING: %s" % M3508_STEP)
        return 2

    solids = the_step_solids(M3508_STEP)
    ax = the_axial()
    print("  the official STEP: %s" % M3508_STEP.name)
    print("  its solids: %d" % len(solids))
    print("  the motor's axis in the STEP's own coordinates: (%.6f, %.6f)"
          % MOTOR_AXIS_XY)
    print()

    feats = the_m4_features(solids)
    decoys = the_decoys(solids)
    print("  THE FOUR M4 FEATURES (found by their own shape):")
    for h in sorted(feats, key=lambda z: z["the_angle_deg"]):
        print("     the solid %2d: the axis at (%.4f, %.4f)  the radius "
              "%8.4f mm  the angle %8.4f deg  z %6.2f..%6.2f  %6.1f mm3"
              % (h["the_solid"], h["the_x"], h["the_y"], h["the_r"],
                 h["the_angle_deg"], h["the_z_min"], h["the_z_max"],
                 h["the_volume_mm3"]))
    print()
    print("  THE DECOY FEATURES THAT **A LOOSE FINDER** WOULD PICK UP:")
    for d in sorted(decoys, key=lambda z: z["the_angle_deg"]):
        print("     the solid %2d: the radius %8.4f mm  the angle %8.4f deg"
              % (d["the_solid"], d["the_r"], d["the_angle_deg"]))
    print()

    # ---- (1) THERE MUST BE FOUR M4 FEATURES ------------------------
    add("*** THE M3508 MUST HAVE **FOUR** MOUNTING FEATURES: *** the "
        "official README records '4×M4×0.7', and the STEP's own geometry "
        "must agree -- a flange with three holes cannot be bolted to a "
        "four-screw pattern",
        "four features on the 35 mm circle",
        "%d features found" % len(feats),
        len(feats) == 4)

    # ---- (2) AND THE DECOYS MUST HAVE BEEN REJECTED -----------------
    add("*** THE DECOY FEATURES MUST BE **REJECTED**: *** four more features "
        "sit on the same circle at r 15.75 - 16.25 mm, and a finder that "
        "takes them measures a Ø31.5 mm bolt circle at 14.25 deg spacing -- "
        "a wrong pattern that still looks like a circle",
        "four decoys rejected and four features counted",
        "%d decoys rejected, %d features counted"
        % (len(decoys), len(feats)),
        len(decoys) == 4 and len(feats) == 4)

    # ---- (3) AND THE CIRCLE MUST BE **CONCENTRIC WITH THE AXIS** -----
    _rs = [h["the_r"] for h in feats]
    _r_mean = sum(_rs) / len(_rs) if _rs else 0.0
    _max_dev = max((abs(r - _r_mean) for r in _rs), default=0.0)
    _d = 2.0 * _r_mean
    print("  the bolt circle: the diameter %.4f mm, the radii %s, the max "
          "deviation %.6f mm"
          % (_d, ", ".join("%.4f" % r for r in _rs), _max_dev))
    add("*** THE BOLT CIRCLE MUST BE **CONCENTRIC WITH **THE MOTOR's AXIS**"
        ": *** a flange whose holes are off-centre from the shaft bolts at "
        "an angle",
        "the radii agree to 0.01 mm",
        "the max deviation is %.6f mm" % _max_dev,
        _max_dev < 0.01)

    # ---- (4) AND THE HOLES MUST BE **90 deg APART** ------------------
    _angs = sorted(h["the_angle_deg"] for h in feats)
    _gaps = []
    for _i in range(len(_angs)):
        _g = _angs[(_i + 1) % len(_angs)] - _angs[_i]
        if _g <= 0.0:
            _g += 360.0
        _gaps.append(_g)
    print("  the angular gaps: %s"
          % ", ".join("%.4f deg" % g for g in _gaps))
    add("*** THE FOUR HOLES MUST BE **90 deg APART**: *** a pattern that is "
        "not square cannot take the four screws the flange is made for",
        "every gap is 90 deg to 0.01 deg",
        "the gaps are %s" % ", ".join("%.4f" % g for g in _gaps),
        all(abs(g - 90.0) < 0.01 for g in _gaps))

    # ---- (5) AND THE BOLT CIRCLE MUST BE **Ø35 mm** -----------------
    add("*** THE BOLT CIRCLE MUST BE **Ø35 mm**: *** that is the pattern "
        "the M3508's own flange is made for, and the one the plate has to "
        "match",
        "the diameter is 35.00 mm to 0.05 mm",
        "the diameter is %.4f mm" % _d,
        abs(_d - 35.0) < 0.05)

    # ---- (6) AND THE MODELLED SCREW MUST NOT BE TAKEN AS THE SCREW --
    _shank = the_shank_dia(solids[feats[0]["the_solid"]])
    print("  the modelled screw: the shank %.4f mm, the max %.4f mm"
          % (_shank["the_shank_dia_mm"], _shank["the_max_dia_mm"]))
    add("*** THE STEP's MODELLED SCREW MUST NOT BE TAKEN AS **THE REAL M4**: "
        "*** the modelled shank is %.4f mm, which is NOT an M4's 4.0 mm, so "
        "the STEP's screw is a simplification -- and the clearance hole has "
        "to be cut for a REAL M4 (Ø4.3 - 4.5 mm), not for what the STEP "
        "draws" % _shank["the_shank_dia_mm"],
        "the modelled shank is NOT 4.0 mm, so the STEP is a simplification",
        "the modelled shank is %.4f mm" % _shank["the_shank_dia_mm"],
        abs(_shank["the_shank_dia_mm"] - 4.0) > 0.2)

    # ---- (7) AND THE FLANGE MUST **CARRY** THE FOUR FEATURES --------
    fl = the_flange(solids)
    print("  the carrier: the solid %s, z %.2f..%.2f, the outer r %.3f mm, "
          "the inner r %.3f mm"
          % (fl["the_solid"], fl["the_z_min"], fl["the_z_max"],
             fl["the_outer_r"], fl["the_inner_r"]))
    add("*** THE FLANGE MUST **CARRY** THE FOUR M4 FEATURES: *** the flange "
        "is the solid the screws actually touch (a real boolean), so the "
        "bolt pattern's owner is identified and not guessed",
        "a flange carries them",
        "the solid %s carries them (%.4f mm3 of contact)"
        % (fl["the_solid"], fl["the_touch_mm3"]),
        fl is not None and fl["the_touch_mm3"] > 1e-4)

    # ---- (8) AND THE FLANGE MUST BE **Ø42** -------------------------
    add("*** THE FLANGE MUST BE **Ø42 mm**: *** that is the motor's own "
        "outer diameter, and the machine's plate has to reach it",
        "the flange's outer radius is 21.000 mm",
        "the flange's outer radius is %.4f mm" % fl["the_outer_r"],
        abs(fl["the_outer_r"] - 21.000) < 0.01)

    # ---- (9) AND THE SCREWS' HEADS MUST BE **RECESSED** -------------
    _recess = fl["the_z_max"] - feats[0]["the_z_max"]
    print("  the counterbore's floor is z %.2f and the flange's top face is "
          "z %.2f -- the recess is %.2f mm"
          % (feats[0]["the_z_max"], fl["the_z_max"], _recess))
    add("*** THE SCREWS' HEADS MUST BE **RECESSED IN **THE FLANGE**: *** a "
        "head standing proud would foul the machine's plate, and the "
        "recess says the screws were driven from the top",
        "the recess is between 2 and 6 mm",
        "the recess is %.3f mm" % _recess,
        2.0 <= _recess <= 6.0)

    # ---- (10) AND THE SCREWS MUST REACH **INTO **THE MOTOR** ---------
    # *** AND **THE SIGN**: *** THE FLANGE IS **AT **THE TOP** (*** z 74.44
    # *** .. 88.44 ***) *** AND **THE SHANK's BOTTOM IS AT **z 46.64***, *** SO
    # *** **THE SHANK RUNS **DOWN** PAST **THE FLANGE's BOTTOM** *** AND **THE
    # *** **REACH IS **THE FLANGE's BOTTOM MINUS **THE SHANK's BOTTOM***.
    _reach = fl["the_z_min"] - feats[0]["the_z_min"]
    add("*** THE SCREWS MUST REACH **DOWN INTO **THE MOTOR's OWN CAN**: *** "
        "the shank runs %.2f mm below the flange's bottom face, so these "
        "are the MOTOR's OWN ASSEMBLY SCREWS -- and the machine CANNOT use "
        "them as its mounting screws" % _reach,
        "the shank runs more than 10 mm below the flange",
        "the shank runs %.2f mm below the flange" % _reach,
        _reach > 10.0)

    # ---- (11) AND THE MACHINE-COORDINATE HEIGHTS -------------------
    _dz = ax["the_tip_z"] - ax["the_z_max"]
    _flange_face = fl["the_z_max"] + _dz
    _can_bottom = ax["the_z_min"] + _dz
    _tip = ax["the_tip_z"]
    print("  IN THE MACHINE's COORDINATES (the tip at z %.2f mm):" % _tip)
    print("     the flange's top face:  z %8.2f mm" % _flange_face)
    print("     the flange's bottom:    z %8.2f mm" % (fl["the_z_min"] + _dz))
    print("     the can's bottom:       z %8.2f mm" % _can_bottom)
    print("     the output tip:         z %8.2f mm" % _tip)
    add("*** THE FLANGE's TOP FACE MUST BE **ABOVE **THE CAN's BOTTOM** "
        "*** AND **BELOW **THE OUTPUT TIP**: *** the flange is at the motor's "
        "output end, so the machine's plate sits between the tip and the "
        "can's floor",
        "the flange's face is between the tip and the can's bottom",
        "the face is z %.2f, the tip is z %.2f, the can's bottom is z %.2f"
        % (_flange_face, _tip, _can_bottom),
        _can_bottom < _flange_face < _tip)

    # ---- (12) AND THE PLATE MUST **NOT BE **AT THE TIP --------------
    add("*** THE NEGATIVE CONTROL: *** the plate's face must NOT be taken at "
        "the output tip -- the tip is the SHAFT's end, and a plate there "
        "would sit on the shaft",
        "the flange's face is at least 10 mm below the tip",
        "the flange's face is %.2f mm below the tip" % (_tip - _flange_face),
        (_tip - _flange_face) > 10.0)

    # ---- (13) THE NEGATIVE CONTROL: A LOOSE FINDER MUST FAIL -------
    _loose = []
    for i, s in enumerate(solids):
        bb = s.BoundingBox()
        c = s.Center()
        r = math.hypot(c.x - MOTOR_AXIS_XY[0], c.y - MOTOR_AXIS_XY[1])
        if 15.0 < r < 20.0 and s.Volume() < 1000.0:
            _loose.append({"the_x": c.x, "the_y": c.y, "the_r": r,
                           "the_angle_deg": math.degrees(
                               math.atan2(c.y - MOTOR_AXIS_XY[1],
                                          c.x - MOTOR_AXIS_XY[0]))})
    _la = sorted(p["the_angle_deg"] for p in _loose)
    _lg = []
    for _i in range(len(_la)):
        _g = _la[(_i + 1) % len(_la)] - _la[_i]
        if _g <= 0.0:
            _g += 360.0
        _lg.append(_g)
    _loose_ok = (len(_lg) == 4 and all(abs(g - 90.0) < 0.01 for g in _lg))
    print("  the negative control (a loose finder takes %d features): the "
          "gaps %s" % (len(_loose), ", ".join("%.3f" % g for g in _lg)))
    add("*** THE NEGATIVE CONTROL: *** a LOOSE finder must NOT produce a "
        "square pattern -- otherwise the shape test is not doing anything",
        "the loose finder does not give four 90 deg gaps",
        "the loose finder gives %d features at the gaps %s"
        % (len(_loose), ", ".join("%.3f" % g for g in _lg)),
        not _loose_ok)

    # ---- (14) AND THE README MUST AGREE WITH THE MEASUREMENT --------
    _readme = M3508_STEP.parent / "README_官方资料索引.md"
    _txt = _readme.read_text(encoding="utf-8") if _readme.exists() else ""
    _says_m4 = "M4" in _txt
    _says_42 = ("42 mm" in _txt or "电机外径：42" in _txt)
    add("*** THE OFFICIAL README MUST AGREE WITH **THE MEASUREMENT**: *** it "
        "records the motor's outer diameter as 42 mm and the holes as 4×M4, "
        "and the STEP's own geometry is the second source",
        "the README records the 42 mm casing and the 4xM4",
        "the README records the 42 mm: %s, and the 4xM4: %s"
        % (_says_42, _says_m4),
        _says_42 and _says_m4)

    # ---- (15) AND THE CASING MUST BE **r 21.000** --------------------
    _case = the_case_r()
    add("*** THE CASING MUST BE **r 21.000 mm**: *** this is the radius that "
        "pierced the old wall, and it is read from the module that measured "
        "it off the STEP",
        "the casing's radius is 21.000 mm",
        "the casing's radius is %.4f mm" % _case,
        abs(_case - 21.000) < 1e-9)

    artefact = ck.the_artefact(notes, **{
        "the_bolt_circle_diameter_mm": _d,
        "the_feature_radii_mm": _rs,
        "the_feature_angles_deg": _angs,
        "the_angular_gaps_deg": _gaps,
        "the_radius_deviation_mm": _max_dev,
        "the_modelled_shank_dia_mm": _shank["the_shank_dia_mm"],
        "the_flange_solid": fl["the_solid"],
        "the_flange_z": [fl["the_z_min"], fl["the_z_max"]],
        "the_flange_outer_r": fl["the_outer_r"],
        "the_counterbore_recess_mm": _recess,
        "the_screw_reach_below_the_flange_mm": _reach,
        "the_machine_flange_face_z_mm": _flange_face,
        "the_machine_can_bottom_z_mm": _can_bottom,
        "the_output_tip_z_mm": _tip,
        "the_decoys_rejected": decoys,
        "the_casing_radius_mm": _case,
        "the_screw": "M4 x 0.7, four, on a 90 deg square, Ø35.0002",
        "the_mounting_surface": (
            "the flange's top face at z %.2f mm in machine coordinates; the "
            "four M4 are the motor's OWN assembly screws, so the machine "
            "needs its own hardware" % _flange_face),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_m3508_mount.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_m3508_mount.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
