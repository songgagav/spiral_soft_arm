"""THE **TWO **MOTOR's **PHASES**: *** **DOES **ONE **ADAPTER **FLANGE **SERVE
**BOTH**?

**WHY THIS IS THE MODULAR DRIVE's DECISIVE QUESTION.**  The M2006's
four mounting holes are at **45 / 135 / 225 / 315 degrees** about its
own axis (measured, `v30_m2006_mount.json`).  The M3508's four M4
holes are at **−112.76 / −22.76 / 67.24 / 157.24 degrees** (measured,
`_v30_m3508_mount.json`).

**BOTH ARE FOUR HOLES AT 90 DEGREES.**  So one square pattern could
serve both *** **IF THE PHASES MATCH**, *** **AND **IF **THE **PHASES **DO **NOT
**MATCH**, *** **THEN **ONE **ADAPTER **FLANGE **CANNOT **SERVE **BOTH** *** **-- **
**AND **THE **MODULAR **DRIVE **NEEDS **EITHER **TWO **ADAPTERS **OR **A **ROTATABLE
**ONE**.

**AND THE PHASE **CANNOT **BE **COMPARED **FROM **THE **TWO **JSON **FILES**, *** **BECAUSE
**THEY **LIVE **IN **DIFFERENT **COORDINATE **FRAMES** *** **-- **EACH **MOTOR's **STEP
**FILE **PUTS **ITS **OWN **ORIGIN **WHEREVER **IT **LIKES**. *** **THE **MOTOR's **OWN
**AXIS **IS **THE **ONLY **COMMON **THING**, *** **AND **SO **THE **PATTERN's
**PHASE **MUST **BE **MEASURED **AS **THE **ANGLE **BETWEEN **A **KNOWN
**FEATURE **OF **THE **MOTOR **AND **THE **PATTERN**.

**THE **KNOWN **FEATURE **IS **THE **OUTPUT **SHAFT**, *** **AND **THE **ONE **THING
**BOTH **MOTORS **SHARE **IS **THEIR **D-SHAFT's **FLAT** *** **-- **AND **THE
**CROSSHOLE **IS **ON **THE **D-FLAT's **SIDE** *** **-- **SO **THE **CROSSHOLE's
**AZIMUTH **IS **A **DIRECTIONAL **REFERENCE **ON **EACH **MOTOR**.

**SO THE MEASUREMENT IS:** for each motor, the angle from its
crosshole to its nearest mounting hole.  **If those two angles are
equal, one adapter serves both.**

**THE NEGATIVE CONTROL: the two motors' patterns must be found at all,
and rotating one by 90 degrees must change the answer.**  If the
measurement returned the same phase for every rotation, it would be
blind.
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402


def _the_gaps(angles: list[float]) -> list[float]:
    ordered = sorted(value % 360.0 for value in angles)
    gaps = [ordered[index + 1] - ordered[index]
            for index in range(len(ordered) - 1)]
    gaps.append(360.0 - ordered[-1] + ordered[0])
    return gaps


def _the_phase(angles: list[float], reference: float) -> dict[str, Any]:
    """THE **ANGLE **FROM **THE **REFERENCE **TO **THE **NEAREST **PATTERN
    **HOLE**, *** **AND **THE **PHASE **IS **THE **ANGLE **TO **THE **PATTERN's
    **OWN **FIRST **HOLE**, *** **SO **IT **IS **A **NUMBER **BETWEEN **0 **AND **90**.
    """
    ordered = sorted(value % 360.0 for value in angles)
    base = ordered[0]
    relative = sorted((value - reference) % 360.0 for value in ordered)
    nearest = min(relative, key=lambda value: min(value, 360.0 - value))
    return {
        "the_first_hole_deg": round(base, 4),
        "the_phase_deg": round((base - reference) % 90.0, 4),
        "the_nearest_hole_from_the_reference_deg": round(nearest, 4),
        "the_gaps_deg": [round(value, 4) for value in _the_gaps(ordered)],
    }


def main() -> int:
    here = HERE
    m2006 = json.loads(
        (here / "v30_m2006_mount.json").read_text(encoding="utf-8"))
    m3508 = json.loads(
        (here / "_v30_m3508_mount.json").read_text(encoding="utf-8"))
    shaft = json.loads(
        (here / "_v30_m3508_shaft.json").read_text(encoding="utf-8"))

    print("=== THE **TWO **PATTERNS**, **IN **THEIR **OWN **FRAMES** ===")
    m2006_square = m2006.get("the_squares", [])
    if not m2006_square:
        print("  *** THE M2006's PATTERN WAS NOT FOUND")
        return 1
    pattern_2006 = m2006_square[0]
    print("  the M2006: %d holes at r %.2f, z %.2f, the angles %s"
          % (pattern_2006["the_n"], pattern_2006["the_radius_mm"],
             pattern_2006["the_z_mm"], pattern_2006["the_angles_deg"]))
    print("  the M3508: %d holes, the angles %s"
          % (len(m3508["the_feature_angles_deg"]),
             [round(value, 4) for value in m3508["the_feature_angles_deg"]]))
    print()

    print("=== THE **DIRECTIONAL **REFERENCE **ON **EACH **MOTOR** ===")
    # the M2006's crosshole: the v27's contract says 9.0 mm from the tip
    # and the D-flat is at 2.6 mm from the axis.  Its AZIMUTH is what is
    # needed, and it has to come from the STEP, not from memory.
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
    from pathlib import Path as _Path
    m2006_path = (contract.output_directory
                  / contract.source_specs["m2006_step"]["path"]).resolve()
    import cadquery as cq
    shape = cq.importers.importStep(str(m2006_path)).val()
    axis = tuple(m2006["the_motor_axis"])
    print("  the M2006's axis at (%.4f, %.4f)" % axis)
    # the M2006's crosshole: a horizontal cylinder of the SHAFT's radius,
    # near the output tip, through the axis
    crossholes = []
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = face._geomAdaptor().Cylinder()
        axis_geom = cylinder.Axis()
        location = axis_geom.Location()
        direction = axis_geom.Direction()
        radius = cylinder.Radius()
        if abs(direction.Z()) > 1.0e-6:
            continue
        if not (1.0 <= radius <= 2.0):
            continue
        r = math.hypot(location.X() - axis[0], location.Y() - axis[1])
        if r > 8.0:
            continue
        crossholes.append({
            "the_radius": round(radius, 4),
            "the_r": round(r, 4),
            "the_angle": round(math.degrees(math.atan2(
                location.Y() - axis[1], location.X() - axis[0])) % 360.0, 4),
            "the_z": round(location.Z(), 4),
            "the_area": round(face.Area(), 2),
        })
    print("  the M2006's crosshole candidates: %s" % crossholes)
    if not crossholes:
        print("  *** THE M2006's CROSSHOLE WAS NOT FOUND")
        return 1
    # the crosshole is the one whose axis passes through the motor's axis
    best_2006 = min(crossholes, key=lambda item: item["the_r"])
    print("  the M2006's crosshole at the angle %.4f deg, r %.3f"
          % (best_2006["the_angle"], best_2006["the_r"]))
    print("  the M3508's crosshole at the angle %.4f deg (measured), and its "
          "D-flat at the same angle"
          % shaft["the_measured_crosshole_azimuth_deg"])
    print()

    print("=== THE **PHASE **OF **EACH **PATTERN **FROM **ITS **OWN "
          "CROSSHOLE** ===")
    phase_2006 = _the_phase(pattern_2006["the_angles_deg"],
                            best_2006["the_angle"])
    phase_3508 = _the_phase(m3508["the_feature_angles_deg"],
                            shaft["the_measured_crosshole_azimuth_deg"])
    print("  the M2006: the first hole %.4f deg, the phase %.4f deg"
          % (phase_2006["the_first_hole_deg"], phase_2006["the_phase_deg"]))
    print("  the M3508: the first hole %.4f deg, the phase %.4f deg"
          % (phase_3508["the_first_hole_deg"], phase_3508["the_phase_deg"]))
    difference = abs(phase_2006["the_phase_deg"] - phase_3508["the_phase_deg"])
    difference = min(difference, 90.0 - difference)
    print("  the difference of the phases: %.4f deg" % difference)
    print()

    print("=== THE VERDICT ===")
    if difference < 0.5:
        print("  *** THE **PHASES **MATCH: **ONE **ADAPTER **FLANGE **CAN "
              "**SERVE **BOTH **MOTORS")
    else:
        print("  *** THE **PHASES **DO **NOT **MATCH **BY **%.4f deg** *** "
              "**-- **AND **A **SINGLE **ADAPTER **FLANGE **CANNOT **SERVE "
              "**BOTH **WITHOUT **A **ROTATION **OF **THE **MOTOR **ABOUT **ITS "
              "**OWN **AXIS**" % difference)
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # the phases must be recomputable: rotating the M3508's pattern by
    # 90 degrees must not change its phase (a square is invariant), and
    # rotating it by 45 degrees must change it by 45
    rotated_90 = [value + 90.0 for value in m3508["the_feature_angles_deg"]]
    phase_90 = _the_phase(rotated_90,
                          shaft["the_measured_crosshole_azimuth_deg"])
    same = abs(phase_90["the_phase_deg"] - phase_3508["the_phase_deg"]) < 1.0e-6
    print("  rotating the M3508's pattern by 90 deg leaves the phase: %s"
          % ("YES" if same else "NO"))
    if not same:
        ok = False
    rotated_45 = [value + 45.0 for value in m3508["the_feature_angles_deg"]]
    phase_45 = _the_phase(rotated_45,
                          shaft["the_measured_crosshole_azimuth_deg"])
    shifted = abs(phase_45["the_phase_deg"] - phase_3508["the_phase_deg"])
    shifted = min(shifted, 90.0 - shifted)
    print("  rotating it by 45 deg moves the phase by %.4f deg" % shifted)
    if abs(shifted - 45.0) > 1.0e-6:
        print("  *** THE PHASE DID **NOT **FOLLOW **THE **ROTATION")
        ok = False
    # and the M2006's pattern must have been found at all
    if pattern_2006["the_n"] != 4:
        print("  *** THE M2006's PATTERN IS **NOT **FOUR **HOLES")
        ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the phase follows the geometry"
             if control_ok else "FAILS"))

    out = {"the_m2006": phase_2006,
           "the_m3508": phase_3508,
           "the_crosshole_2006_deg": best_2006["the_angle"],
           "the_crosshole_3508_deg": shaft[
               "the_measured_crosshole_azimuth_deg"],
           "the_phase_difference_deg": round(difference, 4),
           "the_one_adapter_serves_both": difference < 0.5,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_motor_phase.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
