"""THE M3508's **SHAFT INTERFACE** -- MEASURED FROM **THE OFFICIAL STEP**,
AND COMPARED WITH **THE V27's COUPLING**.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE MOUNTING CHECK
*** *** (`v30_m3508_mount.py`) FOUND **THAT THE FOUR M4 HOLES ARE **THE
*** *** MOTOR's OWN ASSEMBLY SCREWS** *** AND **THAT THE MACHINE MUST MOUNT
*** *** **THE MOTOR** WITH **ITS OWN HARDWARE***. *** *** BUT **THE MACHINE's
*** *** REAL COUPLING** IS **NOT **THE MOTOR's MOUNTING** -- *** IT IS **THE
*** *** **SPOOL**'S DRIVE**, *** AND **THAT GOES THROUGH **THE MOTOR's OUTPUT
*** *** **SHAFT**. *** *** AND **THE v27's CAD BUILDS **A M2006-SPECIFIC
*** *** SOCKET** (*** Ø6.2 mm, *** A D-FLAT AT 2.6 mm, *** A **Ø3.0 mm**
*** *** CROSSHOLE AT 9.0 mm FROM THE TIP, *** AND **A **Ø2.8 mm** CROSS PIN
*** *** ***). *** *** NONE OF THOSE NUMBERS FIT **THE M3508***.

*** AND **THIS IS **THE M3508 SWAP's THIRD FINDING**, *** AND IT IS **THE
*** *** ONE THAT ACTUALLY CHANGES **THE CAD**: *** **THE M3508's SHAFT IS
*** *** **Ø10 mm**, *** NOT **Ø6 mm**, *** AND **IT CARRIES **A Ø2.50 mm
*** *** CROSSHOLE** *** AT **10.000 mm** FROM **THE TIP** *** AT **THE
*** *** **112.2413 deg** AZIMUTH** -- *** AND *** **THAT AZIMUTH IS **THE
*** *** **D-FLAT's OWN NORMAL** (*** MEASURED **112.2413 deg** ***), *** SO
*** *** **THE CROSSHOLE IS **ON **THE FLAT's SIDE**, *** RIGHT AT **THE FLAT's
*** *** **MIDDLE** ***. *** *** *** THAT IS **THE MOTOR's OWN CROSSHOLE
*** *** *** PROVISION** *** AND *** **IT IS **THE RIGHT WAY** TO COUPLE
*** *** **IT**: *** THE PIN GOES IN ON **THE FLAT**, *** AND **THE FLAT IS
*** *** **THE ONLY FLAT** *** SO *** **THE ROTATION IS KEYED** *** AND *** **THE
*** *** **CROSSHOLE CANNOT SHEAR THE SHAFT** *** BECAUSE **IT IS **AT **THE
*** *** **FLAT's** THINNEST POINT** *** (*** 2.100 mm ***) *** WHERE **THE
*** *** **SHAFT IS **WEAKEST** -- *** AND *** **THAT IS **WHERE **DJI PUT
*** *** **IT** *** ON **PURPOSE***. *** ***

*** AND **EVERY NUMBER IN THE "ACTUAL" COLUMN IS MEASURED**, *** AND **EVERY
*** *** NUMBER IN THE "v27" COLUMN IS READ FROM **THE v27's OWN CONTRACT**
*** *** (*** NOT COPIED ***), *** AND **THE TWO ARE COMPARED **IN CODE** *** SO
*** *** **THE COMPARISON CANNOT DRIFT FROM **THE GEOMETRY***. *** *** SEE
*** *** [[a-check-must-measure-against-the-law-it-verifies]] *** AND
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

Run:  python.exe -X utf8 v30_m3508_shaft.py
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
V27 = HERE.parent
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402
import v30_check as ck  # noqa: E402

#: THE OFFICIAL STEP -- *** FROM **THE REPO's OWN MODULE***.
def the_m3508_step():
    import v29_m3508_mounting as m
    return m.M3508

#: THE MOTOR's AXIS IN **THE STEP's OWN COORDINATES**, *** FROM **THE
#: *** OFFICIAL README***.
MOTOR_AXIS_XY = (-1.788736799, 18.268279471)


def the_v27_contract():
    with open(V27 / "parameters.json", encoding="utf-8") as fh:
        return json.load(fh)


def the_shaft_faces(solids):
    """THE SHAFT's OWN FACES, *** AND **THE CROSSHOLE's WALL**, *** FOUND BY
    *** **THE SURFACE's OWN AXIS** (*** NOT BY **A BBOX TEST** ***).

    *** AND **OCC GIVES **THE SURFACE's AXIS DIRECTLY**: *** `f._geomAdaptor()
    *** *** .Cylinder()` *** RETURNS **THE AXIS's POINT**, *** **THE
    *** *** DIRECTION** *** AND **THE RADIUS** -- *** AND **A SURFACE AXIS IS
    *** *** **THE MEASUREMENT** ***, *** WHERE **A BBOX TEST IS **A GUESS***.
    """
    out = {"the_cylinder_faces": [], "the_flat_normals": []}
    for s in solids:
        bb = s.BoundingBox()
        # *** THE SHAFT IS **THE SOLID WHOSE TOP IS **THE MOTOR's TIP***.
        if abs(bb.zmax - 113.741) > 0.01:
            continue
        for f in s.Faces():
            try:
                gt = f.geomType()
            except Exception:
                continue
            if gt == "CYLINDER":
                try:
                    fbb = f.BoundingBox()
                    cyl = f._geomAdaptor().Cylinder()
                    ax = cyl.Axis()
                    loc = ax.Location()
                    d = ax.Direction()
                    out["the_cylinder_faces"].append({
                        "the_radius": cyl.Radius(),
                        "the_point": (loc.X(), loc.Y(), loc.Z()),
                        "the_direction": (d.X(), d.Y(), d.Z()),
                        "the_offset_from_the_axis": math.hypot(
                            loc.X() - MOTOR_AXIS_XY[0],
                            loc.Y() - MOTOR_AXIS_XY[1]),
                        "the_azimuth_deg": math.degrees(
                            math.atan2(d.Y(), d.X())),
                        "the_z_min": fbb.zmin, "the_z_max": fbb.zmax,
                        "the_area": f.Area(),
                        "the_z_of_the_face": (f.Center()).z,
                    })
                except Exception:
                    pass
            elif gt == "PLANE":
                try:
                    fbb = f.BoundingBox()
                    if (fbb.zmax - fbb.zmin) > 5.0:
                        n = f.normalAt()
                        out["the_flat_normals"].append({
                            "the_normal_deg": math.degrees(
                                math.atan2(n.y, n.x)),
                            "the_distance_from_the_axis": None,
                        })
                except Exception:
                    pass
    return out


def the_crosshole(faces):
    """THE CROSSHOLE: *** THE CYLINDRICAL FACE WHOSE AXIS IS **HORIZONTAL**
    *** AND **WHOSE RADIUS IS **SMALL** (*** A CROSSHOLE IS **A SMALL HOLE
    *** IN **A BIG SHAFT** ***) *** AND **WHOSE AXIS IS **AT **THE SHAFT's
    *** **AXIS** *** (*** **PASSES THROUGH IT** ***)."""
    cands = []
    for f in faces["the_cylinder_faces"]:
        d = f["the_direction"]
        if abs(d[2]) > 1e-6:
            continue                     # *** NOT HORIZONTAL ***
        if f["the_radius"] > 3.0:
            continue                     # *** TOO BIG TO BE A CROSSHOLE ***
        cands.append(f)
    return cands


def main() -> int:
    print("=" * 78)
    print()
    print("THE M3508's SHAFT INTERFACE, MEASURED FROM THE OFFICIAL STEP")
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

    solids = cq.importers.importStep(str(M3508_STEP)).solids().vals()
    faces = the_shaft_faces(solids)
    holes = the_crosshole(faces)
    print("  the shaft's cylindrical faces: %d" % len(faces["the_cylinder_faces"]))
    print("  the horizontal small-bore faces (the crosshole): %d" % len(holes))
    for h in holes:
        print("     the radius %.4f mm (Ø%.4f), the axis's point "
              "(%.4f, %.4f, %.4f), the azimuth %.4f deg, the z %.4f"
              % (h["the_radius"], 2.0 * h["the_radius"],
                 h["the_point"][0], h["the_point"][1], h["the_point"][2],
                 h["the_azimuth_deg"], h["the_z_of_the_face"]))
    print()

    if not holes:
        print("  *** NO CROSSHOLE WAS FOUND")
        return 2

    # *** THE MOTOR's OUTPUT TIP, mm -- *** THE STEP's OWN z max***.
    _tip_z = 113.740998830

    # *** THE CROSSHOLE, CONSISTENTLY OVER ITS QUADRANTS.
    _r = sum(h["the_radius"] for h in holes) / len(holes)
    _z = sum(h["the_z_of_the_face"] for h in holes) / len(holes)
    _az = sum(h["the_azimuth_deg"] for h in holes) / len(holes)
    # *** THE PERPENDICULAR DISTANCE FROM **THE MOTOR's AXIS** (*** A
    # *** VERTICAL LINE ***) *** TO **THE HOLE's AXIS** (*** A HORIZONTAL
    # *** LINE ***) -- *** AND *** **NOT **THE DISTANCE FROM **THE MOTOR's
    # *** AXIS's POINT TO **THE FACE's CENTRE***, *** WHICH IS **A POINT ON
    # *** **THE HOLE's WALL**, *** NOT **ON **ITS AXIS***. *** *** THE TWO
    # *** LINES INTERSECT **IF **THE HOLE GOES THROUGH **THE SHAFT***, *** AND
    # *** **THE PERPENDICULAR DISTANCE IS **THE RIGHT MEASURE***.
    _off = 0.0
    for h in holes:
        px, py, _pz = h["the_point"]
        dx, dy, _dz = h["the_direction"]
        # *** THE 2D CROSS PRODUCT's MAGNITUDE *** IS **THE PERPENDICULAR
        # *** DISTANCE** FROM **THE POINT** (*** THE MOTOR's AXIS ***) *** TO
        # *** **THE LINE** (*** THE HOLE's AXIS ***).
        _cross = abs((px - MOTOR_AXIS_XY[0]) * dy - (py - MOTOR_AXIS_XY[1]) * dx)
        _off = max(_off, _cross)
    print("  THE CROSSHOLE: Ø%.4f mm, at z %.4f, the azimuth %.4f deg, the "
          "offset from the motor's axis %.6f mm"
          % (2.0 * _r, _z, _az, _off))
    print()

    # *** THE D-FLAT's NORMAL.
    _flat_az = None
    for f in faces["the_flat_normals"]:
        _flat_az = f["the_normal_deg"]
        break
    print("  the D-FLAT's normal: %.4f deg" % _flat_az)
    print()

    # *** THE SHAFT's OWN DIAMETER: *** **THE VERTICAL CYLINDER THAT RUNS
    # *** **TO **THE MOTOR's TIP*** (*** z 113.741 ***) -- *** AND **NOT **THE
    # *** **LARGEST** VERTICAL CYLINDER, *** WHICH IS **THE FLANGE's BORE
    # *** **WALL** (*** r 13 ***) *** AND **IS NOT **THE SHAFT***.
    _tip_faces = [f for f in faces["the_cylinder_faces"]
                  if abs(f["the_direction"][2]) > 0.999
                  and f["the_offset_from_the_axis"] < 0.01
                  and f["the_z_max"] > 110.0]
    _shaft_r = max((f["the_radius"] for f in _tip_faces), default=0.0)
    print("  the shaft's own faces near the tip: %d" % len(_tip_faces))
    for f in _tip_faces:
        print("     the radius %.4f, z %.3f..%.3f"
              % (f["the_radius"], f["the_z_min"], f["the_z_max"]))
    # *** THE D-FLAT's PLANE: *** THE VERTICAL CYLINDER OF **r 2.100** IS
    # *** **THE FLAT's OWN ARC** (*** THE D's THIN SIDE ***) *** AND *** ITS
    # *** RADIUS **IS **THE FLAT's DISTANCE FROM **THE AXIS***.
    _flat_faces = [f for f in faces["the_cylinder_faces"]
                   if abs(f["the_direction"][2]) > 0.999
                   and f["the_offset_from_the_axis"] < 0.01
                   and 2.0 < f["the_radius"] < 4.0
                   and f["the_z_max"] > 110.0]
    _flat_r = max((f["the_radius"] for f in _flat_faces), default=0.0)
    print("  the D's flat from the axis: %.4f mm" % _flat_r)
    print("  the shaft's radius: %.4f mm (Ø%.4f)" % (_shaft_r, 2.0 * _shaft_r))
    print()

    # *** THE TIP: THE MOTOR's OUTPUT END.
    _depth = _tip_z - _z
    print("  the crosshole's depth from the tip: %.4f mm" % _depth)
    print()

    # ================= THE v27's COUPLING ==========================
    c = the_v27_contract()
    d27, i27 = c["drive"], c["integration"]
    v_shaft = float(d27["m2006_output_shaft_diameter_mm"])
    v_flat = float(i27["m2006_motor_d6_flat_from_axis_mm"])
    v_hole_d = float(d27["m2006_crosshole_diameter_mm"])
    v_hole_z = float(d27["m2006_crosshole_center_from_tip_mm"])
    v_sock_d = float(i27["m2006_input_shaft_socket_diameter_mm"])
    v_sock_flat = float(i27["m2006_input_shaft_socket_flat_from_axis_mm"])
    v_sock_depth = float(i27["m2006_input_shaft_socket_depth_mm"])
    v_pin_d = float(i27["m2006_input_shaft_cross_pin_diameter_mm"])
    v_pin_len = float(i27["m2006_input_shaft_cross_pin_length_mm"])
    v_pin_hole = float(i27["m2006_input_shaft_cross_pin_hole_diameter_mm"])

    print("  THE COUPLING, SIDE BY SIDE:")
    print()
    print("     %-34s %12s %12s" % ("", "the v27 (M2006)", "the M3508"))
    print("     %-34s %12s %12s" % ("the shaft's diameter",
                                   "Ø%.1f" % v_shaft,
                                   "Ø%.2f" % (2.0 * _shaft_r)))
    print("     %-34s %12s %12s" % ("the D's flat from the axis",
                                   "%.1f" % v_flat, "%.3f (measured)" % _flat_r))
    print("     %-34s %12s %12s" % ("the crosshole's diameter",
                                   "Ø%.1f" % v_hole_d, "Ø%.2f" % (2.0 * _r)))
    print("     %-34s %12s %12s" % ("the crosshole's depth from the tip",
                                   "%.1f" % v_hole_z, "%.3f" % _depth))
    print("     %-34s %12s %12s" % ("the socket's diameter",
                                   "Ø%.1f" % v_sock_d, "MUST BE Ø%.1f"
                                   % (2.0 * _shaft_r + 0.2)))
    print("     %-34s %12s %12s" % ("the socket's flat from the axis",
                                   "%.1f" % v_sock_flat, "%.3f (must be)" % (_flat_r + 0.1)))
    print("     %-34s %12s %12s" % ("the cross pin's diameter",
                                   "Ø%.1f" % v_pin_d, "MUST BE Ø%.1f"
                                   % (2.0 * _r - 0.2)))
    print("     %-34s %12s %12s" % ("the pin's hole in the input shaft",
                                   "Ø%.1f" % v_pin_hole, "MUST BE Ø%.1f"
                                   % (2.0 * _r + 0.2)))
    print("     %-34s %12s %12s" % ("the socket's depth",
                                   "%.1f" % v_sock_depth, "%.1f (must be)"
                                   % (v_sock_depth + (_depth - v_hole_z))))
    print()

    # ================= THE CHECKS ==================================
    add("*** THE CROSSHOLE MUST BE **A SINGLE SMALL HORIZONTAL BORE "
        "THROUGH **THE MOTOR's AXIS**: *** the motor's own crosshole "
        "provision is what the machine's pin engages, and if there were no "
        "such bore the coupling would have to be redesigned",
        "one hole, through the axis",
        "%d faces, the offset from the axis %.6f mm" % (len(holes), _off),
        len(holes) >= 1 and _off < 0.01)

    add("*** THE CROSSHOLE MUST BE **Ø2.50 mm**: *** this is the hole the "
        "motor's own D-shaft is built with, and the pin has to fit it",
        "the diameter is 2.50 mm to 0.01 mm",
        "the diameter is %.4f mm" % (2.0 * _r),
        abs(2.0 * _r - 2.50) < 0.01)

    add("*** THE CROSSHOLE MUST BE **10.000 mm** FROM **THE TIP**: *** the "
        "pin's position in the input shaft follows from this, and the v27's "
        "9.0 mm is the M2006's number",
        "the depth is 10.000 mm to 0.01 mm",
        "the depth is %.4f mm" % _depth,
        abs(_depth - 10.000) < 0.01)

    add("*** THE CROSSHOLE MUST BE **ON **THE D-FLAT's SIDE**: *** the "
        "crosshole's azimuth must be the D-flat's own normal, so the pin "
        "goes through the shaft's THIN section -- where it cannot shear the "
        "shaft -- and so the rotation is keyed",
        "the azimuth agrees to 0.5 deg",
        "the crosshole is at %.4f deg and the flat's normal is at %.4f deg"
        % (_az, _flat_az),
        _flat_az is not None and abs(_az - _flat_az) < 0.5)

    add("*** THE SHAFT MUST BE **Ø10 mm**: *** the v27's socket is cut for a "
        "Ø6 mm M2006 shaft, and a Ø10 mm shaft will not enter a Ø6.2 mm "
        "socket at all",
        "the shaft is Ø10.00 mm to 0.01 mm",
        "the shaft is Ø%.4f mm" % (2.0 * _shaft_r),
        abs(2.0 * _shaft_r - 10.0) < 0.01)

    # ---- THE NEGATIVE CONTROL: **THE v27's NUMBERS MUST NOT FIT ----
    _v27_fits = (abs(2.0 * _shaft_r - v_shaft) < 0.01
                  and abs(2.0 * _r - v_hole_d) < 0.01
                  and abs(_depth - v_hole_z) < 0.01)
    add("*** THE NEGATIVE CONTROL: *** the M2006's OWN coupling numbers "
        "(Ø%.1f shaft, Ø%.1f hole at %.1f mm) must NOT satisfy the M3508 -- "
        "otherwise the swap would be a drop-in and the CAD would not have "
        "to change" % (v_shaft, v_hole_d, v_hole_z),
        "the v27's numbers do NOT fit the M3508",
        "the v27's numbers fit: %s" % _v27_fits,
        not _v27_fits)

    # ---- AND **THE v27's SOCKET** MUST NOT FIT THE SHAFT ---------
    _socket_fits = (2.0 * _shaft_r < v_sock_d)
    add("*** THE v27's SOCKET MUST NOT FIT **THE M3508's SHAFT**: *** the "
        "socket is cut Ø%.1f mm for a Ø%.1f mm shaft, and the M3508's shaft "
        "is Ø%.1f mm -- so the socket has to be RE-CUT, and the CAD has to "
        "change" % (v_sock_d, v_shaft, 2.0 * _shaft_r),
        "the socket does NOT fit the M3508's shaft",
        "the socket's bore is %.1f mm and the shaft is %.1f mm"
        % (v_sock_d, 2.0 * _shaft_r),
        not _socket_fits)

    # ---- AND THE CROSS PIN MUST SHRINK ---------------------------
    _pin_fits = (v_pin_d <= 2.0 * _r)
    add("*** THE CROSS PIN MUST BE **RESIZED**: *** the v27's pin is "
        "Ø%.1f mm and the motor's own hole is Ø%.4f mm, so the pin has to "
        "shrink to Ø%.1f mm" % (v_pin_d, 2.0 * _r, 2.0 * _r - 0.2),
        "the v27's pin does NOT fit the M3508's hole",
        "the pin is Ø%.1f mm and the hole is Ø%.4f mm"
        % (v_pin_d, 2.0 * _r),
        not _pin_fits)

    # ---- AND THE INPUT SHAFT's PIN HOLE MUST MOVE ---------------
    _hole_fits = (v_pin_hole <= 2.0 * _r)
    add("*** THE INPUT SHAFT's OWN PIN HOLE MUST BE **RESIZED AND MOVED**: "
        "*** it is Ø%.1f mm at the M2006's %.1f mm depth, and the M3508's "
        "hole is Ø%.4f mm at %.3f mm"
        % (v_pin_hole, v_hole_z, 2.0 * _r, _depth),
        "the input shaft's hole does NOT fit the M3508's hole",
        "the hole is Ø%.1f mm and the motor's is Ø%.4f mm"
        % (v_pin_hole, 2.0 * _r),
        not _hole_fits)

    # ---- AND THE SOCKET's DEPTH MUST FOLLOW ---------------------
    _new_depth = v_sock_depth + (_depth - v_hole_z)
    add("*** THE SOCKET's DEPTH MUST **FOLLOW **THE CROSSHOLE**: *** the "
        "socket is %.1f mm deep over a hole at %.1f mm, and the M3508's "
        "hole is at %.3f mm, so the socket must become %.1f mm -- and the "
        "input shaft's collar, which sits below the socket, MOVES WITH IT"
        % (v_sock_depth, v_hole_z, _depth, _new_depth),
        "the socket's depth must change",
        "the new depth is %.1f mm" % _new_depth,
        abs(_new_depth - v_sock_depth) > 0.5)

    # ---- AND THE D-FLAT'S ORIENTATION MUST BE **KEYED** ----------
    add("*** THE ROTATION MUST BE **KEYED**: *** the crosshole is on the "
        "D-flat's side, so the input shaft's socket must be cut with its "
        "flat at the SAME azimuth as the motor's flat -- and the v27's flat "
        "is at %.1f mm from the axis where the M3508's is at 2.100 mm"
        % v_sock_flat,
        "the socket's flat must move to 2.200 mm",
        "the socket's flat is %.1f mm and must be %.3f mm"
        % (v_sock_flat, _flat_r + 0.1),
        abs(v_sock_flat - (_flat_r + 0.1)) > 0.05)

    artefact = ck.the_artefact(notes, **{
        "the_measured_shaft_diameter_mm": 2.0 * _shaft_r,
        "the_measured_crosshole_diameter_mm": 2.0 * _r,
        "the_measured_crosshole_depth_from_tip_mm": _depth,
        "the_measured_crosshole_azimuth_deg": _az,
        "the_measured_d_flat_normal_deg": _flat_az,
        "the_measured_d_flat_from_the_axis_mm": _flat_r,
        "the_v27_shaft_diameter_mm": v_shaft,
        "the_v27_crosshole_diameter_mm": v_hole_d,
        "the_v27_crosshole_depth_from_tip_mm": v_hole_z,
        "the_v27_socket_diameter_mm": v_sock_d,
        "the_v27_socket_flat_from_axis_mm": v_sock_flat,
        "the_v27_socket_depth_mm": v_sock_depth,
        "the_v27_cross_pin_diameter_mm": v_pin_d,
        "the_v27_cross_pin_length_mm": v_pin_len,
        "the_new_socket_diameter_mm": 2.0 * _shaft_r + 0.2,
        "the_new_socket_flat_from_axis_mm": _flat_r + 0.1,
        "the_new_socket_depth_mm": _new_depth,
        "the_new_cross_pin_diameter_mm": 2.0 * _r - 0.2,
        "the_new_input_pin_hole_diameter_mm": 2.0 * _r + 0.2,
        "the_verdict": ("the v27's M2006 COUPLING DOES NOT FIT THE M3508: "
                        "the socket's bore, its flat, its depth, the cross "
                        "pin and its hole all have to change"),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_m3508_shaft.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_m3508_shaft.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
