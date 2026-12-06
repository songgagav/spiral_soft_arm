"""THE V30's **COUPLING IN **THE BUILT GEOMETRY** -- THE CROSSHOLE, THE PIN,AND **THE D-FLAT** -- **MEASURED ON **THE CAD's OWN SOLIDS**.  *** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE ADAPTER *** (`v30_cad_adapter.py`) *** PROVES THAT **THE M3508's MEASURED NUMBERS *** *** **REACH **THE CONTRACT**, *** *** AND *** **THE CONTRACT **IS **THE *** *** **ONLY **A PROMISE** -- *** *** **THE CAD **BUILDS **A MOTOR BODY** *** *** *** **AND *** **THE COUPLING'S GEOMETRY** *** *** *** **IS **BUILT FROM **THE *** *** *** **PROXY**, *** *** **NOT FROM **THE STEP**, *** *** **AND *** **THE *** *** *** **PROXY'S **HARD-CODED DIMENSIONS** *** *** *** **WERE **THE *** *** *** **M2006's** (*** A **Ø1.55 mm** CROSSHOLE BORING **r -4 .. +4 mm** ***). *** *** *** **AND *** **THAT SILENTLY **BROKE **THE M3508**: *** *** **THE PIN HIT *** *** *** **THE SHAFT** (*** 4.02 mm³ ***), *** *** *** **AND *** **A CONTRACT *** *** *** **CHECK COULD NEVER HAVE CAUGHT IT***. *** *** SEE *** *** [[a-check-must-measure-against-the-law-it-verifies]].  *** AND **THE CHECKS ARE BOOLEANS ON **THE CAD's OWN SOLIDS**: *** *** **A *** *** **PROBE** *** *** *** **THROUGH **THE CROSSHOLE** *** *** *** **MUST MEET *** *** *** **NO MATERIAL**, *** *** *** **AND *** *** **THE SAME PROBE** *** *** *** *** **MOVED **4 mm** *** *** *** **MUST MEET **THE SHAFT** -- *** *** *** **THE *** *** *** **NEGATIVE CONTROL**, *** *** *** **WITHOUT WHICH **THE CHECK *** *** *** **COULD NOT FAIL***. *** *** SEE *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].  Run:  python.exe -X utf8 v30_coupling_build.py """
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
V27 = HERE.parent
sys.path.insert(0, str(V27))
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402
import v30_check as ck  # noqa: E402


def the_build(overlay=True):
    """THE v27's DRIVE MODULE, *** BUILT WITH **THE M3508 OVERLAY*** (*** ORWITHOUT IT ***). *** *** AND *** **IT IS **THE CAD's OWN BUILD PATH** -- *** *** **NOT **A COPY OF IT***."""
    import model_contract
    import drive_and_base as db
    from arm_module import build_arm_module
    from root_quick_change import build_root_interface

    ov = None
    if overlay:
        import v30_machine_contract as mc
        ov = mc.the_v30_machine_contract()
    contract = model_contract.load_contract(overlay=ov)
    arm = build_arm_module(contract)
    root = build_root_interface(contract, arm)
    axes = db.optimize_drive_axes(contract, root)
    drive = db.build_drive_module(contract, root, axes)
    return contract, axes, drive


def _vertical_cylinder(center, radius, z0, z1):
    """*** THE REPO's OWN VERTICAL CYLINDER**, *** **TAKEN FROM **THE CAD's OWN
    *** **MODULE** *** -- *** **AND **NOT **COPIED** (*** THE THIRD COPY OF **A
    *** **CONSTANT** *** **IS **THE SIGNAL TO MAKE IT AN IMPORT** ***). *** SEE
    *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]."""
    import drive_and_base as db
    return db._vertical_cylinder(center, radius, z0, z1)


def the_probe(center, angle_deg, z, radius, half_length):
    """A PIN-SIZED PROBE, *** RADIAL** THROUGH **THE MOTOR's AXIS**."""
    a = math.radians(angle_deg)
    radial = (math.cos(a), math.sin(a))
    start = (center[0] - half_length * radial[0],
             center[1] - half_length * radial[1], z)
    return cq.Solid.makeCylinder(
        radius, 2.0 * half_length, cq.Vector(*start),
        cq.Vector(radial[0], radial[1], 0.0))


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's COUPLING IN THE BUILT GEOMETRY")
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

    contract, axes, drive = the_build(overlay=True)

    tip = float(contract.drive.motor_output_tip_z_mm)
    depth = float(contract.drive.motor_crosshole_center_from_tip_mm)
    hole_z = tip - depth
    hole_r = float(contract.drive.motor_crosshole_diameter_mm) / 2.0
    pin_r = float(contract.integration["input_shaft_cross_pin_diameter_mm"]) / 2.0

    print("  the motor's tip z:            %.2f mm" % tip)
    print("  the crosshole's z:            %.2f mm (the tip - %.3f)"
          % (hole_z, depth))
    print("  the crosshole's diameter:     Ø%.3f mm" % (2.0 * hole_r))
    print("  the pin's diameter:           Ø%.3f mm" % (2.0 * pin_r))
    print()

    # ---- THE PIN MUST PASS THROUGH **THE CROSSHOLE** ----------------
    _hits = []
    _control = []
    for axis in axes:
        pin = drive.components[
            "removable_motor_cross_pin_%02d" % axis.axis_index]
        motor = drive.components["removable_motor_%02d" % axis.axis_index]
        _hits.append(pin.intersect(motor).Volume())

        # *** THE NEGATIVE CONTROL: *** THE SAME PROBE, *** 4 mm ABOVE***.
        _p = the_probe(axis.motor_center, axis.angle_deg, hole_z + 4.0,
                       pin_r * 0.9, 8.0)
        _v = 0.0
        for s in drive.components.values():
            try:
                _v += _p.intersect(s).Volume()
            except Exception:
                pass
        _control.append(_v)

    print("  THE BOOLEAN, ON THE CAD's OWN SOLIDS:")
    for i, (h, c) in enumerate(zip(_hits, _control), start=1):
        print("     the motor %d: the pin vs the motor's body %10.4f mm3   the control (4 mm up) %10.4f mm3" % (i, h, c))
    print()

    add("*** THE PIN MUST PASS THROUGH **THE MOTOR's CROSSHOLE**, *** MEASUREDON **THE CAD's OWN SOLIDS**: *** the contract's numbers are only a promise until the geometry honours them -- and the proxy's hard-coded Ø1.55 mm boring (the M2006's) left the M3508's Ø10 mm shaft in the way",
        "the pin meets no material in any of the three motors",
        "the hits are %s mm3" % ", ".join("%.4f" % h for h in _hits),
        all(h < 1e-6 for h in _hits))

    add("*** THE NEGATIVE CONTROL: *** the same probe, 4 mm above thecrosshole, MUST MEET THE SHAFT -- otherwise the pin passes because the probe is wrong, not because the hole is there",
        "the control meets the shaft",
        "the control meets %s mm3"
        % ", ".join("%.4f" % c for c in _control),
        all(c > 1.0 for c in _control))

    # ---- THE CROSSHOLE MUST BE **AT **THE MEASURED DEPTH** ----------
    add("*** THE CROSSHOLE MUST BE **AT **THE MEASURED DEPTH**: *** the pinis placed at `motor_tip_z - motor_crosshole_center_from_tip_mm`, and that number is the M3508's own 10.000 mm",
        "the crosshole is 10.000 mm from the tip",
        "the crosshole is %.4f mm from the tip" % depth,
        abs(depth - 10.0) < 0.01)

    # ---- AND THE CROSSHOLE MUST BE **AT **THE PIN's Z** --------------
    _pin_bb = drive.components[
        "removable_motor_cross_pin_%02d" % axes[0].axis_index].BoundingBox()
    _pin_z = (_pin_bb.zmin + _pin_bb.zmax) / 2.0
    add("*** THE CROSSHOLE MUST BE **AT **THE PIN's OWN Z**: *** the pin is aseparate solid, and it only lines up if the two were cut from the same number",
        "the pin's z is %.3f" % hole_z,
        "the pin's z is %.3f" % _pin_z,
        abs(_pin_z - hole_z) < 1e-6)

    # ---- AND THE D-FLAT MUST POINT **AT **THE CROSSHOLE** -----------
    # *** THE CROSSHOLE IS CUT **AT **THE MOTOR's AXIS AZIMUTH**, *** AND *** THE
    # *** D-FLAT IS CUT **AT **THE SAME AZIMUTH** *** (*** `_flat_cut` ***),
    # *** *** **AND *** **THE M3508's OWN CROSSHOLE IS **ON **THE D-FLAT's SIDE**
    # *** *** *** (*** AZIMUTH 112.2413 deg ***), *** *** **SO **THE MOTOR MUST BE
    # *** *** *** **ROLLED** *** *** *** **SO THAT **THE D-FLAT's NORMAL** *** *** ***
    # *** *** *** **POINTS **RADIALLY OUT** *** *** *** **AT **THE MOTOR's AXIS
    # *** *** *** **AZIMUTH** *** *** *** **-- *** *** **AND *** **THAT IS **THE ROLL
    # *** *** *** **LAW** (*** `rot = axis_azimuth - 112.2413 deg` ***). *** *** SEE
    # *** *** [[the-m3508-roll-is-a-law-not-a-sweep]].
    _found = None
    for axis in axes:
        motor = drive.components["removable_motor_%02d" % axis.axis_index]
        for f in motor.Faces():
            try:
                if f.geomType() != "PLANE":
                    continue
                fbb = f.BoundingBox()
                if (fbb.zmax - fbb.zmin) < 5.0:
                    continue
                n = f.normalAt()
                a = math.degrees(math.atan2(n.y, n.x))
                if abs((a - axis.angle_deg + 180.0) % 360.0 - 180.0) < 1.0:
                    _found = (axis.axis_index, a, fbb)
            except Exception:
                pass
        if _found:
            break
    print("  the D-flat's normal in the built motor: %s"
          % ("%.4f deg (the motor %d)" % (_found[1], _found[0])
             if _found else "NOT FOUND"))
    add("*** THE D-FLAT MUST POINT **RADIALLY AT **THE MOTOR's AXISAZIMUTH** *** IN **THE BUILT GEOMETRY**: *** the M3508's own crosshole is on the D-flat's side, so the motor must be rolled so that the flat's normal and the crosshole coincide -- and the proxy cuts both at the axis azimuth, so this must hold in the CAD",
        "the flat's normal is at the motor's axis azimuth",
        "the flat's normal is at %s"
        % ("%.4f deg" % _found[1] if _found else "NOT FOUND"),
        _found is not None)

    # ---- AND THE SHAFT MUST BE **THE M3508's** ----------------------
    _motor = drive.components["removable_motor_%02d" % axes[0].axis_index]
    # *** AND *** **THE SHAFT IS **THE CYLINDER **THAT REACHES **THE TIP**:
    # *** *** **THE MOTOR's BODY IS **A CYLINDER TOO** (*** r 21 ***), *** *** **AND
    # *** *** *** **TAKING **THE LARGEST** *** *** *** **WOULD MEASURE **THE CASING**
    # *** *** *** **INSTEAD OF **THE SHAFT***. *** *** AND *** **THE TIP** *** *** ***
    # *** *** *** **IS **THE ONLY PLACE **THE SHAFT IS**, *** *** *** **SO *** **THE
    # *** *** *** **SHAFT IS **THE COAXIAL CYLINDER **THAT **REACHES **IT***. *** *** SEE
    # *** *** [[the-last-row-is-not-the-root]].
    _shafts = []
    for f in _motor.Faces():
        try:
            if f.geomType() != "CYLINDER":
                continue
            cyl = f._geomAdaptor().Cylinder()
            ax = cyl.Axis()
            loc = ax.Location()
            d = ax.Direction()
            if abs(abs(d.Z()) - 1.0) > 1e-6:
                continue
            off = math.hypot(loc.X() - axes[0].motor_center[0],
                             loc.Y() - axes[0].motor_center[1])
            if off > 0.01:
                continue
            fbb = f.BoundingBox()
            # *** THE SHAFT's OWN FACE **REACHES **THE TIP***.
            if fbb.zmax >= tip - 1e-6:
                _shafts.append(cyl.Radius())
        except Exception:
            pass
    _shaft_r = max(_shafts) if _shafts else 0.0
    print("  the built shaft's radius: %.4f mm (Ø%.4f)"
          % (_shaft_r, 2.0 * _shaft_r))
    add("*** THE BUILT SHAFT MUST BE **THE M3508's Ø10 mm**: *** the proxy'sshaft radius comes from the contract, and the contract says 10.000 -- and the shaft is the one thing the M3508's whole coupling turns on",
        "the shaft is Ø10.000 mm",
        "the shaft is Ø%.4f mm" % (2.0 * _shaft_r),
        abs(2.0 * _shaft_r - 10.0) < 0.01)

    # ---- AND **THE v27's OWN MACHINE** MUST BE **UNAFFECTED** --------
    _c27, _a27, _d27 = the_build(overlay=False)
    _hits27 = []
    for axis in _a27:
        pin = _d27.components[
            "removable_motor_cross_pin_%02d" % axis.axis_index]
        motor = _d27.components["removable_motor_%02d" % axis.axis_index]
        _hits27.append(pin.intersect(motor).Volume())
    add("*** THE v27's OWN M2006 MUST STILL PASS ITS OWN CROSSHOLE**: *** thefix must not disturb the machine that already works -- the v27 is a different candidate with its own verification",
        "the v27's pin meets no material",
        "the v27's hits are %s mm3"
        % ", ".join("%.4f" % h for h in _hits27),
        all(h < 1e-6 for h in _hits27))

    # ---- THE MOTOR PLATE MUST **CLEAR **THE MOTOR's CAN** ------------
    # *** (2026-12-05) *** AND *** **THE PLATE MUST NOT CUT **THE MOTOR's CAN**:
    # *** *** **THE M3508's CAN (*** r 21.000 ***) *** **REACHES r 134.76 mm**, *** ***
    # *** *** **AND *** **THE v27's MOTOR PLATE IS **A HEXAGON** *** **OF CIRCUMRADIUS
    # *** *** *** **127.0 mm** *** *** *** **WITH **THE MOTOR **ON **A VERTEX** (*** THE
    # *** *** *** **AXES ARE AT 0, 120, 240 deg *** AND *** **THE VERTICES ARE AT 0,
    # *** *** *** **60, 120, ... ***), *** *** *** **SO **THE CAN OVERHANGS **THE
    # *** *** *** **PLATE's EDGE** *** *** *** *** **BY 7.76 mm** *** *** *** *** **AND
    # *** *** *** **PASSES **STRAIGHT THROUGH** *** *** *** *** (*** 4212.4 mm³ ***). *** *** ***
    # *** *** *** *** *** AND *** **THE PLATE'S SIZE AND **THE PLATE's CLEARANCE HOLES
    # *** *** *** **MUST **FOLLOW **THE MOTOR** *** *** *** *** **FOR **WHICHEVER MOTOR
    # *** *** *** **IS **FITTED***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[v30-the-cover-must-move-with-the-wall]].
    _plate_hits = []
    _plate_control = []
    _casing_r = float(contract.integration["motor_casing_diameter_mm"]) / 2.0
    _motor_back_z = float(contract.drive.motor_output_tip_z_mm) - float(
        contract.drive.motor_total_length_mm)
    _motor_face_z = float(contract.drive.motor_output_tip_z_mm) - float(
        contract.drive.motor_output_projection_mm)
    for axis in axes:
        plate = drive.components["removable_motor_plate"]
        motor = drive.components["removable_motor_%02d" % axis.axis_index]
        _plate_hits.append(plate.intersect(motor).Volume())

        # *** THE NEGATIVE CONTROL: *** *** A CAN **THREE MM FATTER**, *** IN **THE
        # *** *** *** **SAME PLACE**. *** *** *** **-- *** **AND *** **WHY NOT **A
        # *** *** *** **CAN SHIFTED **ALONG **THE AXIS**: *** *** *** *** **THE CLEARANCE
        # *** *** *** *** **HOLE SPANS z -109 .. -97** *** *** *** *** **AND *** **THE CAN
        # *** *** *** *** **SPANS z -135.60 .. -62.50**, *** *** *** *** **SO *** **A CAN
        # *** *** *** *** **SHIFTED **UP **OR **DOWN** *** *** *** *** **STILL PASSES
        # *** *** *** *** **THROUGH **THE HOLE's WHOLE z BAND** *** *** *** *** **AND *** **THE
        # *** *** *** *** **CONTROL **COULD NEVER FIRE** -- *** *** *** *** **A NEGATIVE
        # *** *** *** *** **CONTROL **THAT **CANNOT FIRE **IS NOT A CONTROL** (*** SEE
        # *** *** *** *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]]
        # *** *** *** *** **)***. *** *** *** *** **AND *** **A FATTER CAN** *** *** *** *** **IS
        # *** *** *** *** **THE **RIGHT **CONTROL** *** *** *** *** **BECAUSE **THE HOLE IS
        # *** *** *** *** **SIZED **FOR **THE MOTOR**: *** *** *** *** **IF **THE HOLE WERE
        # *** *** *** *** **TOO WIDE**, *** *** *** *** **A FATTER MOTOR **WOULD FALL
        # *** *** *** *** **STRAIGHT THROUGH **IT** *** *** *** *** **AND **THE PLATE
        # *** *** *** *** **WOULD **CARRY **NOTHING**.
        _fatter = _vertical_cylinder(
            axis.motor_center, _casing_r + 3.0, _motor_back_z, _motor_face_z)
        _plate_control.append(plate.intersect(_fatter).Volume())

    print("  THE PLATE vs THE MOTOR's CAN:")
    for i, (h, c) in enumerate(zip(_plate_hits, _plate_control), start=1):
        print("     the motor %d: %10.4f mm3   the control (a can 3 mm fatter) %10.4f mm3"
              % (i, h, c))
    print()

    add("*** THE MOTOR PLATE MUST CLEAR **THE MOTOR's CAN**: *** the M3508's can reaches r 134.76 mm and the plate's hexagon has a circumradius of 127.0 mm, so without a clearance hole the can passes straight through the plate (4212.4 mm3) -- and the plate's size and holes must follow whichever motor is fitted",
        "the plate meets no part of any motor's can",
        "the plate's hits are %s mm3"
        % ", ".join("%.4f" % h for h in _plate_hits),
        all(h < 1e-6 for h in _plate_hits))

    add("*** THE NEGATIVE CONTROL: *** a can 3 mm FATTER, in the same place, MUST MEET THE PLATE -- otherwise the clearance hole is so wide that a bigger motor would fall straight through it and the plate would carry nothing",
        "the fatter can cuts the plate",
        "the control meets %s mm3"
        % ", ".join("%.4f" % c for c in _plate_control),
        all(c > 1.0 for c in _plate_control))

    # ---- THE CRADLE MUST **GRIP **THE MOTOR's CAN** ------------------
    # *** AND *** **THE CRADLE's TABS ARE **A SADDLE**, *** SO **THEY MUST TOUCH**:
    # *** *** **A SADDLE **THAT **TOUCHES **NOTHING** *** *** **IS **NOT **A MOUNT***
    # *** *** *** **-- *** *** **AND *** **THE TAB's RADIAL BAND NOW **STRADDLES **THE
    # *** *** *** **CAN's OWN INNER SURFACE** *** *** *** *** **(*** THE BAND's CENTRE IS
    # *** *** *** **AT r (the axis - the casing's radius) ***), *** *** *** **SO **THE
    # *** *** *** **CONTACT SCALES WITH **THE MOTOR** (*** 83.7 mm³ **FOR **THE M2006** *** AND
    # *** *** *** **351.5 mm³ **FOR **THE M3508** ***), *** *** *** *** **AND *** **THAT IS
    # *** *** *** **CORRECT** *** *** *** *** **-- *** *** *** **A BIGGER CAN **CARRIES **A
    # *** *** *** **BIGGER SADDLE** *** *** *** *** **. *** *** *** *** *** SEE
    # *** *** *** *** *** [[v30-the-cover-must-move-with-the-wall]].
    _cradle_hits = []
    for axis in axes:
        cradle = drive.components[
            "removable_motor_cradle_%02d" % axis.axis_index]
        motor = drive.components["removable_motor_%02d" % axis.axis_index]
        _cradle_hits.append(cradle.intersect(motor).Volume())
    print("  THE CRADLE vs THE MOTOR's CAN:")
    for i, h in enumerate(_cradle_hits, start=1):
        print("     the motor %d: %10.4f mm3" % (i, h))
    print()
    add("*** THE CRADLE MUST **GRIP **THE MOTOR's CAN**: *** a saddle that touches nothing is not a mount, so the contact must be NON-ZERO -- and the tab's band now straddles the can's own inner surface, so the contact scales with the motor",
        "every cradle touches its motor",
        "the cradle's hits are %s mm3"
        % ", ".join("%.4f" % h for h in _cradle_hits),
        all(h > 1.0 for h in _cradle_hits))

    # ---- AND **THE v27's OWN MACHINE** MUST BE **UNAFFECTED** **BY **THE
    # ---- **PLATE's NEW SIZE AND HOLES** ----------------------------
    _plate27 = []
    _cradle27 = []
    for axis in _a27:
        _plate27.append(
            _d27.components["removable_motor_plate"].intersect(
                _d27.components["removable_motor_%02d" % axis.axis_index]).Volume())
        _cradle27.append(
            _d27.components["removable_motor_cradle_%02d" % axis.axis_index].intersect(
                _d27.components["removable_motor_%02d" % axis.axis_index]).Volume())
    add("*** THE v27's OWN M2006 MUST STILL **CLEAR **THE PLATE** *** AND **STILL BE **GRIPPED BY **THE CRADLE**: *** the plate's new clearance holes and the tab's new band are shared code, and the v27 is a different candidate with its own verification",
        "the v27's plate hits are 0 and its cradle hits are non-zero",
        "the v27's plate hits are %s mm3, its cradle hits are %s mm3"
        % (", ".join("%.4f" % h for h in _plate27),
           ", ".join("%.4f" % h for h in _cradle27)),
        all(h < 1e-6 for h in _plate27) and all(h > 1.0 for h in _cradle27))

    artefact = ck.the_artefact(notes, **{
        "the_crosshole_z_mm": hole_z,
        "the_crosshole_depth_from_tip_mm": depth,
        "the_pin_hits_mm3": _hits,
        "the_control_hits_mm3": _control,
        "the_built_shaft_diameter_mm": 2.0 * _shaft_r,
        "the_d_flat_normal_deg": _found[1] if _found else None,
        "the_plate_hits_mm3": _plate_hits,
        "the_plate_control_hits_mm3": _plate_control,
        "the_cradle_hits_mm3": _cradle_hits,
        "the_verdict": ("the contract's numbers reach the CAD, but the PROXY's hard-coded crosshole still did not honour them -- the pin hit the M3508's shaft by 4.02 mm3 until the boring's reach was made to follow the shaft's radius"),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_coupling_build.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_coupling_build.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
