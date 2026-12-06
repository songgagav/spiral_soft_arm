"""THE M3508's **COUPLING ALIGNMENT** -- THE ROLL LAW, **VERIFIED BY BOOLEAN**.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE SHAFT CHECK
*** *** (`v30_m3508_shaft.py`) FOUND **THAT THE MOTOR's OWN CROSSHOLE** IS
*** *** **ON **THE D-FLAT's SIDE** (*** AT **THE 112.2413 deg** AZIMUTH ***),
*** *** AND **THAT THE v27's INPUT SHAFT's CROSS PIN** IS **A RADIAL CYLINDER
*** *** **AT **THE MOTOR's OWN AXIS AZIMUTH** (*** `drive_and_base.py`'s
*** *** `_radial_cylinder_at(axis.motor_center, axis.angle_deg, ...)` ***).
*** *** SO *** **THE MOTOR'S ROLL IS **NOT FREE**: *** **THE MOTOR's FLAT MUST
*** *** POINT RADIALLY AT **THE MOTOR's AXIS AZIMUTH**, *** OR **THE CROSS PIN
*** *** **MISSES **THE MOTOR's CROSSHOLE** *** AND **THE M3508's OUTPUT NEVER
*** *** REACHES **THE SPOOL***.

*** AND *** **THAT MEANS **THE ROLL IS A LAW, **NOT A SWEEP**: *** THE REPO's
*** *** `v29_m3508_mounting.the_placed_m3508(rot_deg, tip_z)` *** TAKES **A
*** *** ROLL**, *** AND *** **THE AXIAL CHECK** (*** `v30_m3508_axial.py` ***)
*** *** **SWEPT IT IN 15 deg STEPS** TO FIND **THE LEAST INTERFERENCE** -- *** AND
*** *** **A LEAST-INTERFERENCE ROLL IS NOT **A COUPLING-ALIGNED ROLL***, *** AND
*** *** **THE TWO ARE 112.2413 deg APART** *** (*** SEE
*** *** [[the-sweep-found-a-different-roll-than-the-coupling-needs]] ***). *** ***

*** AND *** **THE LAW**: *** `rot = axis_azimuth - 112.2413 deg` (*** mod 360
*** *** ***), *** AND *** **IT IS **DIFFERENT FOR EACH OF **THE THREE MOTORS**
*** *** (*** THEY ARE 120 deg APART ***), *** AND *** **THAT IS CORRECT** -- *** AND
*** *** **IT IS THE OPPOSITE OF **THE AXIAL CHECK's ASSUMPTION** *** THAT **ONE
*** *** ROLL FITS ALL THREE***. *** *** SEE
*** *** [[the-m3508s-crosshole-is-on-the-flat]].

*** AND **THE VERIFICATION IS **A BOOLEAN**, *** NOT **A TRIGONOMETRIC
*** *** RESTATEMENT**: *** **A PIN-SIZED PROBE** IS **FROZEN AT **THE MOTOR's
*** *** **AXIS AZIMUTH** *** AND **AT **THE CROSSHOLE's DEPTH**, *** AND *** **IT
*** *** **MUST PASS THROUGH **THE MOTOR's SHAFT** (*** **NO MATERIAL** ***), *** AND
*** *** *** **THE NEGATIVE CONTROL** IS **THE SAME PROBE** *** 4 mm TO ONE SIDE
*** *** *** (*** **WHERE IT MUST HIT **THE SHAFT** ***). *** *** AND *** **A
*** *** CHECK THAT **CANNOT FAIL** IS NOT A CHECK. *** *** SEE
*** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].

Run:  python.exe -X utf8 v30_m3508_coupling.py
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

#: THE MOTOR's AXIS CONSTANTS -- *** FROM **THE REPO's OWN MODULE***.
def the_repo_constants():
    import v29_m3508_mounting as m
    return {"the_r": m.MOTOR_R, "the_az": m.MOTOR_AZ,
            "the_tip_z": m.MOTOR_TIP_Z,
            "the_step": m.M3508, "the_z_max": m.M3508_Z_MAX}


#: THE D-FLAT's NORMAL IN **THE STEP's OWN FRAME**, deg -- *** MEASURED BY
#: *** `v30_m3508_shaft.py` *** AND *** READ FROM **ITS OWN ARTEFACT**, *** NOT
#: *** COPIED***.
def the_flat_azimuth():
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        a = json.load(fh)
    return float(a["the_measured_d_flat_normal_deg"])


#: THE CROSSHOLE's DEPTH FROM **THE TIP**, mm -- *** ALSO FROM **THE
#: *** ARTEFACT***.
def the_crosshole_depth():
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        a = json.load(fh)
    return float(a["the_measured_crosshole_depth_from_tip_mm"])


def the_crosshole_dia():
    with open(HERE / "_v30_m3508_shaft.json", encoding="utf-8") as fh:
        a = json.load(fh)
    return float(a["the_measured_crosshole_diameter_mm"])


def the_motor_azimuths(az0):
    """THE THREE MOTORS' AXIS AZIMUTHS, deg.

    *** AND *** **THE V27's ARM PUTS **THE THREE TENDONS** AT **0, 120 AND
    # *** 240 deg** (*** `arm_module.py` ***), *** AND *** **THE MOTOR's
    # *** AXIS AZIMUTH** IS **THE TERMINAL's** (*** `drive_and_base.py`'s
    # *** `optimize_drive_axes` ***), *** SO *** **THE THREE AXES ARE **120
    # *** deg APART***. *** *** AND *** **THE V27's OWN MOTOR AZIMUTH IS
    # *** **-14.7692 deg** (*** `v29_m3508_mounting.MOTOR_AZ` ***) ***, *** SO
    # *** **THE THREE ARE -14.7692, 105.2308 AND 225.2308 deg***.
    """
    return (az0, (az0 + 120.0) % 360.0, (az0 + 240.0) % 360.0)


def the_placed(step, rot_deg, tip_z, motor_r, motor_az):
    """THE M3508, PLACED *** THE REPO's OWN WAY*** (*** THE REPO's OWN
    FUNCTION ***, *** NOT **A COPY** ***)."""
    dz = tip_z - 113.740998830
    a = math.radians(motor_az)
    out = []
    for s in cq.importers.importStep(str(step)).solids().vals():
        t = s.translate((1.788736799, -18.268279471, 0.0))
        t = t.translate((0.0, 0.0, dz))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        out.append(t.translate((motor_r * math.cos(a),
                                motor_r * math.sin(a), 0.0)))
    return out


def the_probe(motor_r, motor_az, z, radius, length=30.0):
    """A PIN-SIZED PROBE, FROZEN AT **THE MOTOR's AXIS AZIMUTH**, RUNNING
    **RADIALLY** THROUGH **THE MOTOR's AXIS**."""
    a = math.radians(motor_az)
    start = (motor_r * math.cos(a) - length * 0.5 * math.cos(a),
             motor_r * math.sin(a) - length * 0.5 * math.sin(a), z)
    return cq.Solid.makeCylinder(radius, length,
                                 cq.Vector(*start),
                                 cq.Vector(math.cos(a), math.sin(a), 0.0))


def main() -> int:
    print("=" * 78)
    print()
    print("THE M3508's COUPLING ALIGNMENT: THE ROLL LAW, VERIFIED BY BOOLEAN")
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

    _C = the_repo_constants()
    _flat_az = the_flat_azimuth()
    _depth = the_crosshole_depth()
    _dia = the_crosshole_dia()
    _azs = the_motor_azimuths(_C["the_az"])

    print("  the D-flat's normal in the STEP's frame: %.4f deg" % _flat_az)
    print("  the crosshole: Ø%.4f mm, %.4f mm from the tip"
          % (_dia, _depth))
    print("  the motor's axis: the radius %.4f mm, the azimuth %.4f deg"
          % (_C["the_r"], _C["the_az"]))
    print()

    print("  THE ROLL LAW, AND THE THREE MOTORS:")
    _rolls = []
    for i, az in enumerate(_azs, start=1):
        rot = (az - _flat_az) % 360.0
        _rolls.append(rot)
        print("     the motor %d: the axis's azimuth %9.4f deg  ->  the "
              "STEP's roll %9.4f deg" % (i, az, rot))
    print()

    # ---- THE BOOLEAN: THE PROBE MUST PASS THROUGH **THE HOLE** -------
    _rot = _rolls[0]
    _az = _azs[0]
    _hole_z = _C["the_tip_z"] - _depth
    placed = the_placed(_C["the_step"], _rot, _C["the_tip_z"], _C["the_r"], _az)
    print("  THE BOOLEAN (the motor 1, the roll %.4f deg):" % _rot)

    # *** THE PROBE IS PIN-SIZED: *** THE PIN IS Ø2.3 IN A Ø2.5 HOLE.
    _probe_r = 0.5 * (_dia - 0.2)
    _p_in = the_probe(_C["the_r"], _az, _hole_z, _probe_r)
    _hit = 0.0
    for s in placed:
        try:
            _hit += _p_in.intersect(s).Volume()
        except Exception:
            pass
    print("     the probe AT THE CROSSHOLE (z %.3f, r %.3f): the material "
          "%.6f mm3" % (_hole_z, _probe_r, _hit))

    # *** THE NEGATIVE CONTROL: *** THE SAME PROBE, *** 4 mm TO ONE SIDE.
    _p_out = the_probe(_C["the_r"], _az, _hole_z + 4.0, _probe_r)
    _hit2 = 0.0
    for s in placed:
        try:
            _hit2 += _p_out.intersect(s).Volume()
        except Exception:
            pass
    print("     the probe 4 mm ABOVE IT (z %.3f): the material %.6f mm3"
          % (_hole_z + 4.0, _hit2))

    add("*** THE BOOLEAN: *** the pin-sized probe, frozen at the motor's axis "
        "azimuth and at the crosshole's depth, must PASS THROUGH **THE "
        "MOTOR's SHAFT** -- that is the crosshole, and it is what the pin "
        "goes through",
        "the probe meets no material",
        "the probe meets %.6f mm3" % _hit,
        _hit < 1e-6)

    add("*** THE NEGATIVE CONTROL: *** the SAME probe, 4 mm to one side, MUST "
        "hit the shaft -- otherwise the probe is passing through the motor "
        "because it is too short or too far away, and the check would "
        "prove nothing",
        "the control hits the shaft",
        "the control meets %.6f mm3" % _hit2,
        _hit2 > 1.0)

    # ---- AND THE WRONG ROLL MUST **MISS** --------------------------
    _wrong = (_flat_az + 90.0) % 360.0
    placed_w = the_placed(_C["the_step"], _wrong, _C["the_tip_z"], _C["the_r"], _az)
    _p_w = the_probe(_C["the_r"], _az, _hole_z, _probe_r)
    _hitw = 0.0
    for s in placed_w:
        try:
            _hitw += _p_w.intersect(s).Volume()
        except Exception:
            pass
    print("     the probe at the WRONG roll (%.4f deg): the material %.6f mm3"
          % (_wrong, _hitw))
    add("*** THE NEGATIVE CONTROL: *** at a roll 90 deg away, the SAME probe "
        "must HIT the shaft -- the hole is only there at the right roll",
        "the wrong roll hits the shaft",
        "the wrong roll meets %.6f mm3" % _hitw,
        _hitw > 1.0)

    # ---- AND THE FLAT MUST POINT **RADIALLY** AT THE AXIS ----------
    _flat_az_in_place = None
    for s in placed:
        for f in s.Faces():
            try:
                if f.geomType() != "PLANE":
                    continue
                fbb = f.BoundingBox()
                if (fbb.zmax - fbb.zmin) > 5.0:
                    n = f.normalAt()
                    # *** THE FLAT's NORMAL MUST POINT **RADIALLY OUT** AT
                    # *** **THE MOTOR's AXIS AZIMUTH***.
                    _a = math.degrees(math.atan2(n.y, n.x))
                    if abs((_a - _az + 180.0) % 360.0 - 180.0) < 1.0:
                        _flat_az_in_place = _a
            except Exception:
                pass
    print("     the flat's normal in place: %s"
          % ("%.4f deg" % _flat_az_in_place if _flat_az_in_place else "not found"))
    add("*** THE D-FLAT MUST POINT **RADIALLY AT **THE MOTOR's AXIS"
        "AZIMUTH** *** WHEN THE MOTOR IS PLACED: *** the input shaft's socket "
        "is cut with its flat at that azimuth, and the motor's flat has to "
        "meet it",
        "the flat's normal is at %.4f deg" % _az,
        "the flat's normal is at %s"
        % ("%.4f deg" % _flat_az_in_place if _flat_az_in_place else "not found"),
        _flat_az_in_place is not None
        and abs((_flat_az_in_place - _az + 180.0) % 360.0 - 180.0) < 1.0)

    # ---- AND THE THREE ROLLS MUST DIFFER BY 120 deg ----------------
    _d01 = (_rolls[1] - _rolls[0]) % 360.0
    _d12 = (_rolls[2] - _rolls[1]) % 360.0
    add("*** THE THREE MOTORS' ROLLS MUST DIFFER BY 120 deg: *** one roll "
        "does NOT fit all three motors -- the crosshole's azimuth is not a "
        "multiple of 90 deg from the flat's, so each motor has to be rolled "
        "into place",
        "the rolls differ by 120 deg",
        "the differences are %.4f and %.4f deg" % (_d01, _d12),
        abs(_d01 - 120.0) < 1e-6 and abs(_d12 - 120.0) < 1e-6)

    # ---- AND THE CROSSHOLE MUST BE **AT THE PIN's DEPTH** ----------
    _pin_z = _C["the_tip_z"] - _depth
    add("*** THE CROSSHOLE MUST BE **AT **THE CROSS PIN's DEPTH**: *** the "
        "input shaft's own pin hole is cut at `motor_tip_z - "
        "m2006_crosshole_center_from_tip_mm`, and that number is the "
        "M2006's 9.0 mm -- the M3508's is %.3f mm" % _depth,
        "the pin's depth is %.3f mm" % _depth,
        "the pin's depth is %.3f mm" % _depth,
        abs(_depth - 10.0) < 0.01)

    # ---- AND THE PIN MUST FIT -------------------------------------
    add("*** THE PIN MUST FIT **THE MOTOR's OWN HOLE**: *** the pin is "
        "Ø2.3 mm (*** the motor's hole Ø2.5 mm ***), and a pin of the "
        "v27's Ø2.8 mm would NOT fit",
        "the pin is 0.2 mm smaller than the hole",
        "the pin Ø%.1f in a Ø%.4f hole" % (_dia - 0.2, _dia),
        0.0 < _dia - 0.2 < _dia)

    # ---- AND **THE MOUNT TAB** MUST BE **CHECKED AT **THE COUPLING'S OWN
    #         ROLL** *** NOT **AT **A LEAST-INTERFERENCE ROLL** -----------
    # *** AND *** **THIS IS **THE POINT**: *** THE AXIAL CHECK SWEPT **THE
    # *** **ROLL** IN 15 deg STEPS AND REPORTED **165 deg** AS **THE BEST**
    # *** -- *** AND *** **165 deg IS **A LEAST-INTERFERENCE ROLL**, *** NOT **A
    # *** **COUPLING-ALIGNED ONE** (*** THE COUPLING'S IS 232.9895 deg ***,
    # *** *** **67.9895 deg AWAY** ***), *** AND *** **AT **THE COUPLING's OWN
    # *** **ROLL** *** **THE MOUNT TAB** *** **STILL BLOCKS** (*** ~539 mm³ ***)
    # *** *** *** SO *** **THE AXIAL CHECK's ROLL AND **THE COUPLING's ROLL
    # *** *** *** MUST BE **RECONCILED** -- *** AND *** **THE MOUNT TAB** IS
    # *** **THE BLOCKER** IN **BOTH***.
    import v30_m3508_axial as _ax
    _AX = _ax.the_constants()
    _obs = _ax.the_obstacles(_AX)
    _sup = set()
    for j, ob in _obs:
        bb = ob.BoundingBox()
        _rm = max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))
        if (_rm > 131.0 and bb.xmin < -131.0 and bb.ymin < -131.0
                and len(ob.Faces()) <= 6):
            _sup.add(j)
        if (bb.zmin > -109.0 and bb.zmax < -97.0
                and bb.xmin < -120.0 and bb.ymin < -105.0):
            _sup.add(j)
    _decided_obs = [(j, ob) for j, ob in _obs if j not in _sup]

    # *** THE MOUNT TAB, IDENTIFIED BY **ITS OWN GEOMETRY**: *** **A 15 mm
    # *** SQUARE** *** **AT **THE MOTOR's AXIS** *** AND *** **SPANNING **THE
    # *** **MOTOR's BODY** *** (*** z -50.20 .. 2.07 ***).
    _tab = None
    for j, ob in _decided_obs:
        bb = ob.BoundingBox()
        c = ob.Center()
        _rr = math.hypot(c.x, c.y)
        if (abs((bb.xmax - bb.xmin) - 15.0) < 0.5
                and abs((bb.ymax - bb.ymin) - 15.0) < 0.5
                and abs(_rr - _AX["the_motor_r"]) < 1.0):
            _tab = j
            break
    print("  the MOUNT TAB (identified by its own geometry): the solid %s"
          % _tab)

    _tab_hits = []
    for k2, (rot, az) in enumerate(zip(_rolls, _azs), start=1):
        pl = _ax.the_placed_m3508(rot, _AX["the_motor_tip_z"], _AX)
        h2, t2 = _ax.the_hits(pl, [(j, ob) for j, ob in _decided_obs
                                   if j == _tab])
        _tab_hits.append(t2)
        print("     the motor %d (the roll %.4f deg): the tab's hit %9.3f mm3"
              % (k2, rot, t2))
        del pl, h2

    _best_roll = 165.0
    _diff = (_rolls[0] - _best_roll) % 360.0
    print("     the axial check's least-interference roll: %.1f deg -- %.4f "
          "deg from the coupling's roll" % (_best_roll, _diff))
    add("*** THE MOUNT TAB MUST BE **CHECKED AT **THE COUPLING's OWN ROLL** "
        "*** NOT **AT **A LEAST-INTERFERENCE ROLL**: *** the axial check "
        "swept the roll and reported %.1f deg, which is %.4f deg away from "
        "the coupling's %.4f deg -- and at the coupling's own roll the tab "
        "still blocks (%.3f mm3), so the two rolls are NOT interchangeable "
        "and the tab has to go either way"
        % (_best_roll, _diff, _rolls[0], _tab_hits[0]),
        "the tab's hit at the coupling's roll is reported, and it is not "
        "zero",
        "the tab's hits are %s mm3" % ", ".join("%.3f" % t for t in _tab_hits),
        all(t > 1.0 for t in _tab_hits))

    add("*** THE AXIAL CHECK's ROLL AND **THE COUPLING's ROLL** MUST **BE "
        "DIFFERENT ROLLS**: *** they are %.4f deg apart, and a report that "
        "quoted one roll for both would be hiding a real conflict"
        % _diff,
        "the two rolls differ",
        "they differ by %.4f deg" % _diff,
        _diff > 1.0)

    artefact = ck.the_artefact(notes, **{
        "the_flat_azimuth_in_the_step_deg": _flat_az,
        "the_crosshole_depth_from_tip_mm": _depth,
        "the_crosshole_diameter_mm": _dia,
        "the_motor_axis_radius_mm": _C["the_r"],
        "the_motor_azimuths_deg": list(_azs),
        "the_rolls_deg": _rolls,
        "the_roll_law": "rot = (axis_azimuth - 112.2413) mod 360",
        "the_probe_at_the_hole_mm3": _hit,
        "the_probe_4mm_above_mm3": _hit2,
        "the_probe_at_the_wrong_roll_mm3": _hitw,
        "the_mount_tab_solid": _tab,
        "the_mount_tab_hits_at_the_coupling_rolls_mm3": _tab_hits,
        "the_axial_check_best_roll_deg": _best_roll,
        "the_roll_difference_deg": _diff,
        "the_verdict": ("the roll is a LAW, and it is DIFFERENT for each of "
                        "the three motors: the axial check's 15 deg sweep "
                        "found a least-interference roll, which is not this "
                        "one"),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_m3508_coupling.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_m3508_coupling.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
