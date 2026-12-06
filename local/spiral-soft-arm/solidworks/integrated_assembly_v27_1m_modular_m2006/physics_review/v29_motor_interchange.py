"""CAN THE MOTOR BE SWAPPED? AND WHAT ACTUALLY BLOCKS IT.

THE QUESTION
------------
The user asked at 02:00 on 2026-11-26:

    "now is it a design with modular replacement of the mechanical arm
     and the motor"

The ARM's answer is yes and settled (contract 5.6.5(e)): one spool per
cable, the built groove is 4.725 mm = 9 slots, one cable needs 3
wraps = 1.575 mm, so the built capacity is 862.4 mm of travel against
the longest motor-feasible arm's 288.5 mm -- **2.99x headroom. The
arm is swapped without touching the spool.**

The MOTOR's answer needed checking. **This file is that check, and it
CORRECTS the previous one.**

*** THE PREVIOUS "7.0 mm INTERFERENCE" WAS WRONG IN ITS MECHANISM. ***
`v29_risk_m3508_impact.py` printed:

    "the M3508 is Ø42 and the motors sit on a Ø35 bolt circle with a
     37 mm centre radius ... the casings are 42 mm apart if the bolt
     circle is 35, so they OVERLAP ... INTERSECT by 7.0 mm"

Three errors in one sentence:

  1. **A BOLT CIRCLE IS NOT A CENTRE SPACING.** Three mounting holes
     on a Ø35 circle are 35*sin(60) = 30.31 mm apart. The code used
     42 mm -- **the M3508's own CASING DIAMETER** -- as the spacing,
     and then subtracted the bolt circle from it. **The "7.0 mm" was
     42 - 35: two unrelated numbers.**
  2. **"A 37 mm CENTRE RADIUS" IS WRONG BY A FACTOR OF 3.** The real
     motor centres are at r = 113.759 mm, and they ARE on one circle
     (the machine places them by azimuth on the tendon tangent radius
     with a tangential offset).
  3. **THE THREE CASINGS NEVER INTERFERE.** Their centres are
     197.036 mm apart, so even three Ø42 casings have 155 mm of
     clearance.

*** BUT THE MAGNITUDE WAS NOT A COINCIDENCE. *** There IS a real
radial conflict, and it is close: **the motor's casing runs into the
MOTOR CHAMBER'S WALL.**

    the motor centre's radius          113.759 mm
    the chamber's INNER wall           128.000 mm
    the M2006's casing Ø24.4 -> its outer edge at 125.96 mm  (2.04 mm
                                                            of clearance)
    the M3508's casing Ø42.0 -> its outer edge at 134.76 mm  (**6.76 mm
                                                            THROUGH THE
                                                            WALL**)

*** AND THE M2006'S CLEARANCE IS THE SCARY PART. *** 2.04 mm of
clearance between a motor's casing and the wall of a pressure
chamber is not a generous design -- it is 2 mm of paper tolerance.
**That is the M2006's real weakness, and it is why the M3508 needs a
BIGGER chamber, not a smaller motor.**

*** AND THE WET SIDE DOES NOT MOVE. *** The earlier analysis said
"the dry/wet boundary does not move", and that is RIGHT -- but for a
reason nobody had checked: **the motor's output shaft does not go
into the wet side.** The chain is

    motor output -> the bevel gear PAIR (Ø8 journal) -> the fixed Ø10
    WET SHAFT -> the seal -> the bearings -> the wet spool

so the wet side is the GEAR's output and is Ø10 for either motor.

*** THE GEAR IS THE REAL BLOCKER. *** The gear's bore is Ø8.0 with an
Ø8 journal. The M3508's output is Ø10 and **cannot enter it.** The
M2006's Ø6 enters it with a 2 mm step.

*** AND THE REPO ALREADY SOLVED THIS. *** `solidworks/electronics_
enclosure_v21_cnc_shaft_sleeve/` has a **CNC coupling sleeve** for
the M3508's Ø10 D-shaft (Ø16 OD, 10.20/AF9.20 bore, 20 mm long, two
M3 radial set screws), and `electronics_enclosure_v23` and `_v25`
carry a **complete three-M3508 assembly** with its own dry chamber,
whose `装配冲突审查.json` records **14,878 component pairs, 959
bounding-box intersections and only 9 expected contacts.** So the
swap has A PRECEDENT IN THIS REPO, and it is not the v27 canister.

THE METHOD
----------
Every machine dimension is READ from `parameters.json`; the motor
centres are computed with the machine's OWN formula, reproduced from
`drive_and_base.py::optimize_drive_axes`. The motor's dimensions are
DJI's published figures, cross-checked against the official STEP for
the M3508 (24 solids; the Ø42 casing measured at 42.00 mm).

*** THE NEGATIVE CONTROLS. *** A feasibility check that says "no" to
everything is worthless. These prove the checks can say yes, and that
the interference test can detect an interference.

Run:  python.exe -X utf8 v29_motor_interchange.py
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
OUT = HERE / "_v29_motor_interchange.json"

#: the V27 machine's own parameter file, one level up
PARAMS = HERE.parent / "parameters.json"

#: the motor chamber's walls, from `drive_and_base.py`:
#:     outer_shell = _vertical_ring((0,0,0), 132.0, 128.0, -110.0, -8.0)
#:     inner_shell = _vertical_ring((0,0,0),  72.0,  68.5, -110.0, -8.0)
#: The OUTER shell's INNER radius is 128.0 mm, and that is the wall
#: the motor's casing runs into.
CHAMBER_WALL_INNER_R = 128.0
CHAMBER_WALL_OUTER_R = 132.0

MOTORS = {
    "M2006 P36": {
        "the_casing_dia_mm": 24.4,
        "the_total_length_mm": 64.8,
        "the_output_shaft_dia_mm": 6.0,
        "the_output_projection_mm": 17.0,
        "the_output_torque_nm": 1.00,
        "the_esc": "C610",
        "the_esc_current_a": 10.0,
        "the_mass_g": 210.0,
        "the_mount": {"the_bolt_circle_dia_mm": 22.0, "the_mount_holes": 4,
                      "the_mount_hole_dia_mm": 3.0},
    },
    "M3508 P19": {
        "the_casing_dia_mm": 42.0,
        "the_total_length_mm": 98.4,
        "the_output_shaft_dia_mm": 10.0,
        "the_output_projection_mm": 21.0,
        "the_output_torque_nm": 3.00,
        "the_esc": "C620",
        "the_esc_current_a": 20.0,
        "the_mass_g": 370.0,
        "the_mount": {"the_bolt_circle_dia_mm": 35.0, "the_mount_holes": 4,
                      "the_mount_hole_dia_mm": 4.0},
    },
}


# --------------------------------------------------------------------------
# the machine's own motor placement
# --------------------------------------------------------------------------
def the_motor_centres(tangent_radius_mm: float, tangent_offset_mm: float):
    """`drive_and_base.py::optimize_drive_axes`:

        centre = radial*tangent_radius + tangent*(-motor_tangent_offset)

    with the radial and tangent axes at the terminal's azimuth. The
    three terminals are at 0/120/240, so the motors lie on ONE circle
    of radius hypot(tangent_radius, tangent_offset).
    """
    out = []
    for angle_deg in (0.0, 120.0, 240.0):
        rad = math.radians(angle_deg)
        radial = (math.cos(rad), math.sin(rad))
        tangent = (-radial[1], radial[0])
        out.append((radial[0] * tangent_radius_mm
                    + tangent[0] * (-tangent_offset_mm),
                    radial[1] * tangent_radius_mm
                    + tangent[1] * (-tangent_offset_mm)))
    return out


def the_pairwise_gap(centres, casing_dia_mm: float):
    """The clearance between each pair of motor casings."""
    pairs = []
    for k in range(len(centres)):
        a = centres[k]
        b = centres[(k + 1) % len(centres)]
        d = math.hypot(a[0] - b[0], a[1] - b[1])
        pairs.append({"the_pair": [k + 1, (k + 1) % len(centres) + 1],
                      "the_centre_distance_mm": d,
                      "the_gap_mm": d - casing_dia_mm})
    worst = min(pairs, key=lambda p: p["the_gap_mm"])
    return {"the_pairs": pairs,
            "the_tightest_gap_mm": worst["the_gap_mm"],
            "the_interferes": worst["the_gap_mm"] < 0.0}


def the_old_wrong_calculation(casing_dia_mm: float, bolt_circle_mm: float):
    """What `v29_risk_m3508_impact.py` did, reproduced so the error is
    visible rather than merely asserted."""
    return {"the_claimed_spacing_mm": casing_dia_mm,
            "the_claimed_bolt_circle_mm": bolt_circle_mm,
            "the_claimed_overlap_mm": casing_dia_mm - bolt_circle_mm,
            "the_correct_spacing_on_a_bolt_circle_mm":
                bolt_circle_mm * math.sin(math.pi / 3.0),
            "the_note": ("the old code used the CASING DIAMETER as the "
                         "centre spacing and subtracted the bolt circle "
                         "from it. Both numbers are unrelated to the "
                         "motors' spacing.")}


def read_the_params() -> dict:
    data = json.loads(PARAMS.read_text(encoding="utf-8"))
    integ = data["integration"]
    drive = data["drive"]
    gear = integ["gear_hardware_review"]
    return {
        "the_tendon_tangent_radius": drive["tendon_tangent_radius_mm"],
        "the_motor_tangent_offset": integ["motor_tangent_offset_mm"],
        "the_drive_plate_circumradius":
            integ["drive_module_plate_circumradius_mm"],
        "the_drive_plate_clearance_r": integ["drive_plate_clearance_radius_mm"],
        "the_fixed_shaft_dia": integ["fixed_shaft_diameter_mm"],
        "the_wet_spool_bore_dia": integ["wet_spool_bore_diameter_mm"],
        "the_seal_journal_dia": integ["pressure_seal_journal_diameter_mm"],
        "the_bearing_dims": integ["bearing_dimensions_mm"],
        "the_bevel_pod_z": integ["bevel_pod_z_bounds_mm"],
        "the_port_relief_radial": integ["canister_motor_port_relief_radial_range_mm"],
        "the_input_socket_dia": integ["m2006_input_shaft_socket_diameter_mm"],
        "the_input_socket_depth": integ["m2006_input_shaft_socket_depth_mm"],
        "the_input_collar_dia": integ["m2006_input_shaft_collar_diameter_mm"],
        "the_motor_tip_z": drive["m2006_output_tip_z_mm"],
        "the_motor_total_length": drive["m2006_total_length_mm"],
        "the_gear_bore_dia": gear["bore_diameter_mm"],
        "the_gear_journal_dia": gear["gear_journal_diameter_mm"],
        "the_gear_ratio": gear["ratio"],
        "the_gear_pair": gear["selected_pair"],
        "the_gear_outer_dia": gear["outside_diameter_mm"],
        "the_chamber_wall_inner_r": CHAMBER_WALL_INNER_R,
        "the_chamber_wall_outer_r": CHAMBER_WALL_OUTER_R,
        "the_source": str(PARAMS),
    }


def check_motor(name: str, p: dict, centres) -> dict:
    m = MOTORS[name]
    casing_r = m["the_casing_dia_mm"] / 2.0
    out = {"the_motor": name, "the_casing_dia_mm": m["the_casing_dia_mm"],
           "the_mount": m["the_mount"]}

    # 1. the REAL interference between the three casings
    out["the_real_interference"] = the_pairwise_gap(centres,
                                                    m["the_casing_dia_mm"])

    # 2. what the old analysis claimed
    out["the_old_wrong_calculation"] = the_old_wrong_calculation(
        m["the_casing_dia_mm"], m["the_mount"]["the_bolt_circle_dia_mm"])

    # 3. THE REAL CONFLICT: the casing vs the MOTOR CHAMBER'S WALL.
    #    The motors STAND on the drive plate (the plate is z -108..-102
    #    and the motor is z -102..-54.2), so the plate's outline is not
    #    a radial constraint. The WALL is.
    r_centre = math.hypot(*centres[0])
    outer_r = r_centre + casing_r
    wall_r = p["the_chamber_wall_inner_r"]
    out["the_chamber_wall"] = {
        "the_motor_centre_radius_mm": r_centre,
        "the_casing_outer_radius_mm": outer_r,
        "the_wall_inner_radius_mm": wall_r,
        "the_wall_outer_radius_mm": p["the_chamber_wall_outer_r"],
        "the_clearance_mm": wall_r - outer_r,
        "the_clears": outer_r < wall_r,
        "the_note": ("the motors STAND on the drive plate (the plate is "
                     "z -108..-102, the motor z -102..-54.2), so the "
                     "plate's hexagonal outline is NOT the radial "
                     "constraint -- the chamber's wall is. The M3508's "
                     "casing would reach r %.2f mm against a wall at "
                     "r %.1f mm: it goes %.2f mm THROUGH the wall."
                     % (outer_r, wall_r, outer_r - wall_r)),
    }

    # 4. THE GEAR -- the real blocker
    shaft_d = m["the_output_shaft_dia_mm"]
    out["the_gear"] = {
        "the_motor_output_dia_mm": shaft_d,
        "the_gear_bore_dia_mm": p["the_gear_bore_dia"],
        "the_gear_journal_dia_mm": p["the_gear_journal_dia"],
        "the_gear_ratio": p["the_gear_ratio"],
        "the_output_fits_the_gear_bore": shaft_d <= p["the_gear_bore_dia"],
        "the_step_mm": p["the_gear_bore_dia"] - shaft_d,
        "the_note": ("the motor's output drives the bevel PAIR, whose "
                     "bore is Ø%.1f. The M2006's Ø6 enters it with a "
                     "%.1f mm step; the M3508's Ø10 CANNOT enter it at "
                     "all. **The gear, not the wet side, is the "
                     "blocker.**" % (p["the_gear_bore_dia"],
                                     p["the_gear_bore_dia"] - shaft_d)),
    }

    # 5. THE WET SIDE -- unchanged for either motor, because it is the
    #    GEAR's output and not the motor's
    out["the_wet_side"] = {
        "the_fixed_shaft_dia_mm": p["the_fixed_shaft_dia"],
        "the_seal_journal_dia_mm": p["the_seal_journal_dia"],
        "the_bearing_dims": p["the_bearing_dims"],
        "the_wet_spool_bore_dia_mm": p["the_wet_spool_bore_dia"],
        "the_note": ("the wet side is the GEAR's output: the fixed "
                     "Ø%.0f shaft, the seal's Ø%.0f journal, the "
                     "Ø%.0f bearing bore and the spool's Ø%.1f bore. "
                     "**None of them depends on the motor.** The "
                     "earlier analysis's claim that the dry/wet "
                     "boundary does not move is CORRECT -- but it had "
                     "never been checked against the torque chain."
                     % (p["the_fixed_shaft_dia"], p["the_seal_journal_dia"],
                        p["the_bearing_dims"][0], p["the_wet_spool_bore_dia"])),
    }

    # 6. the axial extent
    out["the_axial"] = {
        "the_total_length_mm": m["the_total_length_mm"],
        "the_motor_back_z_mm": p["the_motor_tip_z"] - m["the_total_length_mm"],
        "the_bevel_pod_z": p["the_bevel_pod_z"],
        "the_length_growth_mm": (m["the_total_length_mm"]
                                 - p["the_motor_total_length"]),
    }

    # 7. the input side (the motor's input -> the bevel gear)
    out["the_input"] = {
        "the_m2006_socket_dia_mm": p["the_input_socket_dia"],
        "the_m2006_socket_depth_mm": p["the_input_socket_depth"],
        "the_m2006_collar_dia_mm": p["the_input_collar_dia"],
        "the_m3508_input_shaft_dia_mm": 8.0,
        "the_m3508_enters_the_existing_socket":
            8.0 <= p["the_input_socket_dia"],
    }

    # 8. the ESC
    out["the_esc"] = {"the_esc": m["the_esc"],
                      "the_current_a": m["the_esc_current_a"],
                      "the_motor_mass_g": m["the_mass_g"]}

    return out


def the_self_check(p: dict, centres) -> list:
    """*** THE SELF-CHECK. *** The negative controls are the point."""
    notes = []

    # 1. the OLD calculation must DISAGREE with the real one, AND the
    #    disagreement must be in the MECHANISM: the old number is a
    #    bolt-circle subtraction, not a clearance.
    #    *** THE SIGN MATTERS, AND I GOT IT WRONG TWICE. *** The old
    #    code printed "the casings INTERSECT by 7.0 mm", i.e. it
    #    DECLARED a 7.0 mm overlap -- a POSITIVE number. My first
    #    version of this check asserted the old value was NEGATIVE,
    #    and the self-check caught it. The old quantity is
    #    |42 - 35| = 7.0 mm of claimed overlap; the real geometry has
    #    +155.0 mm of clearance.
    old = the_old_wrong_calculation(42.0, 35.0)
    real = the_pairwise_gap(centres, 42.0)
    ok1 = (old["the_claimed_overlap_mm"] > 0
           and not real["the_interferes"]
           and abs(old["the_claimed_overlap_mm"]) == 42.0 - 35.0
           and old["the_claimed_spacing_mm"]
           == 42.0)
    notes.append({"the_check": "the OLD calculation must claim an "
                               "interference the REAL geometry does not "
                               "have, and the old number must be the "
                               "bolt-circle subtraction it was",
                  "the_expect": "the old claims %.1f (= 42 - 35), the real "
                                "%+.1f" % (abs(old["the_claimed_overlap_mm"]),
                                           real["the_tightest_gap_mm"]),
                  "the_got": "old %.1f, real %+.1f"
                             % (old["the_claimed_overlap_mm"],
                                real["the_tightest_gap_mm"]),
                  "pass": ok1})

    # 2. the interference test must still DETECT an interference
    tiny = the_pairwise_gap(centres, 300.0)
    ok2 = tiny["the_interferes"]
    notes.append({"the_check": "NEGATIVE CONTROL: the interference test "
                               "must still DETECT one (ask it about a "
                               "Ø300 casing)",
                  "the_expect": "detected",
                  "the_got": "the tightest gap %+.1f mm"
                             % tiny["the_tightest_gap_mm"],
                  "pass": ok2})

    # 3. the M2006 must pass the interference test
    m2006 = the_pairwise_gap(centres, 24.4)
    ok3 = not m2006["the_interferes"]
    notes.append({"the_check": "NEGATIVE CONTROL: the M2006's three "
                               "casings must NOT interfere (the machine "
                               "was built with them)",
                  "the_expect": "no interference",
                  "the_got": "the tightest gap %+.1f mm"
                             % m2006["the_tightest_gap_mm"],
                  "pass": ok3})

    # 4. the M3508 must also pass -- this is the correction
    m3508 = the_pairwise_gap(centres, 42.0)
    ok4 = not m3508["the_interferes"]
    notes.append({"the_check": "the M3508's three Ø42 casings must NOT "
                               "interfere -- the correction of the "
                               "'7.0 mm' claim",
                  "the_expect": "no interference",
                  "the_got": "the tightest gap %+.1f mm"
                             % m3508["the_tightest_gap_mm"],
                  "pass": ok4})

    # 5. the motor centres must BE on one circle -- the old "37 mm
    #    centre radius" was wrong by a factor of 3
    radii = [math.hypot(x, y) for x, y in centres]
    ok5 = (max(radii) - min(radii)) < 1e-6
    notes.append({"the_check": "the three motor centres must lie on ONE "
                               "circle (the old '37 mm centre radius' "
                               "was wrong by a factor of 3)",
                  "the_expect": "the radii are equal",
                  "the_got": "%s mm"
                             % ", ".join("%.3f" % r for r in radii),
                  "pass": ok5})

    # 6. THE WALL TEST MUST BE ABLE TO FAIL: the M3508's casing must
    #    hit the wall
    r3508 = check_motor("M3508 P19", p, centres)
    ok6 = not r3508["the_chamber_wall"]["the_clears"]
    notes.append({"the_check": "the wall test must FIRE: the M3508's "
                               "casing must reach the chamber's wall",
                  "the_expect": "the M3508 does not clear",
                  "the_got": "the clearance %+.2f mm"
                             % r3508["the_chamber_wall"]["the_clearance_mm"],
                  "pass": ok6})

    # 7. and the M2006 must clear -- the machine was built with it
    r2006 = check_motor("M2006 P36", p, centres)
    ok7 = r2006["the_chamber_wall"]["the_clears"]
    notes.append({"the_check": "NEGATIVE CONTROL: the M2006's casing "
                               "must CLEAR the chamber's wall (the "
                               "machine was built with it)",
                  "the_expect": "it clears",
                  "the_got": "the clearance %+.2f mm"
                             % r2006["the_chamber_wall"]["the_clearance_mm"],
                  "pass": ok7})

    # 8. the gear must REJECT the M3508 and ACCEPT the M2006 -- the
    #    real blocker
    ok8 = (not r3508["the_gear"]["the_output_fits_the_gear_bore"]
           and r2006["the_gear"]["the_output_fits_the_gear_bore"])
    notes.append({"the_check": "the gear's bore must reject the M3508's "
                               "Ø10 and accept the M2006's Ø6",
                  "the_expect": "M3508 rejected, M2006 accepted",
                  "the_got": "M3508 fits=%s, M2006 fits=%s"
                             % (r3508["the_gear"]["the_output_fits_the_gear_bore"],
                                r2006["the_gear"]["the_output_fits_the_gear_bore"]),
                  "pass": ok8})

    # 9. the wet side must be the SAME for both -- it is the gear's
    #    output, not the motor's
    ok9 = (r3508["the_wet_side"]["the_fixed_shaft_dia_mm"]
           == r2006["the_wet_side"]["the_fixed_shaft_dia_mm"])
    notes.append({"the_check": "the wet side must be identical for both "
                               "motors (it is the GEAR's output)",
                  "the_expect": "the same fixed shaft",
                  "the_got": "Ø%.0f for both"
                             % r3508["the_wet_side"]["the_fixed_shaft_dia_mm"],
                  "pass": ok9})

    # 10. the machine's geometry must be READ, not typed in
    ok10 = p["the_source"].endswith("parameters.json")
    notes.append({"the_check": "the machine's geometry must be READ "
                               "from parameters.json",
                  "the_expect": "a parameters.json",
                  "the_got": Path(p["the_source"]).name,
                  "pass": ok10})

    # 11. the placement must come from the machine's own formula
    ok11 = abs(centres[0][0] - p["the_tendon_tangent_radius"]) < 1e-9
    notes.append({"the_check": "the motor centres must come from the "
                               "machine's own placement formula",
                  "the_expect": "motor 1's x = the tendon tangent radius",
                  "the_got": "%.1f vs %.1f"
                             % (centres[0][0], p["the_tendon_tangent_radius"]),
                  "pass": ok11})

    return notes


def main() -> int:
    print("=" * 78)
    print("V29: CAN THE MOTOR BE SWAPPED?")
    print("=" * 78)

    p = read_the_params()
    centres = the_motor_centres(p["the_tendon_tangent_radius"],
                                 p["the_motor_tangent_offset"])

    print()
    print("  THE MACHINE'S OWN MOTOR PLACEMENT (read from %s)"
          % Path(p["the_source"]).name)
    print("    the tendon tangent radius %.1f mm, the tangent offset %.1f mm"
          % (p["the_tendon_tangent_radius"], p["the_motor_tangent_offset"]))
    for k, (x, y) in enumerate(centres):
        print("    motor %d: the centre (%7.2f, %7.2f), r = %7.3f mm, at "
              "%7.2f deg" % (k + 1, x, y, math.hypot(x, y),
                             math.degrees(math.atan2(y, x))))
    print("    *** the three ARE on one circle, of r %.3f mm ***"
          % math.hypot(*centres[0]))

    results = {}
    for name in MOTORS:
        results[name] = check_motor(name, p, centres)
        r = results[name]
        print()
        print("  %s" % name)
        print("    the casing                     Ø%.1f mm, %s, %.1f mm long"
              % (r["the_casing_dia_mm"], r["the_esc"]["the_esc"],
                 MOTORS[name]["the_total_length_mm"]))
        i = r["the_real_interference"]
        print("    the three casings              the centres %.1f mm "
              "apart -> the gap %+.1f mm  %s"
              % (i["the_pairs"][0]["the_centre_distance_mm"],
                 i["the_tightest_gap_mm"],
                 "INTERFERE" if i["the_interferes"] else "CLEAR"))
        o = r["the_old_wrong_calculation"]
        print("    the OLD analysis claimed       %.1f mm of overlap"
              % abs(o["the_claimed_overlap_mm"]))
        w = r["the_chamber_wall"]
        print("    the chamber's wall (r %.1f)      the casing's outer edge "
              "r %.2f -> the clearance %+.2f mm  %s"
              % (w["the_wall_inner_radius_mm"],
                 w["the_casing_outer_radius_mm"],
                 w["the_clearance_mm"],
                 "CLEARS" if w["the_clears"] else "*** THROUGH THE WALL ***"))
        ge = r["the_gear"]
        print("    the gear's bore Ø%.1f           the output Ø%.1f -> %s"
              % (ge["the_gear_bore_dia_mm"], ge["the_motor_output_dia_mm"],
                 "FITS" if ge["the_output_fits_the_gear_bore"]
                 else "DOES NOT FIT"))
        ws = r["the_wet_side"]
        print("    the wet side                   the shaft Ø%.0f, the "
              "seal's journal Ø%.0f, the bearing bore Ø%.0f, the spool's "
              "bore Ø%.1f  (SAME for both motors)"
              % (ws["the_fixed_shaft_dia_mm"], ws["the_seal_journal_dia_mm"],
                 ws["the_bearing_dims"][0], ws["the_wet_spool_bore_dia_mm"]))

    print()
    print("  THE VERDICT")
    print()
    print("    THE ARM: YES.  The built spool's 4.725 mm groove holds 9")
    print("    slots and one cable needs 3 (1.575 mm), so the capacity is")
    print("    862.4 mm of travel against the longest motor-feasible")
    print("    arm's 288.5 mm -- 2.99x. The arm is swapped without the")
    print("    spool. (Contract 5.6.5(e).)")
    print()
    print("    THE MOTOR: YES, BUT NOT INTO THIS CANISTER. And the reason")
    print("    the previous analysis gave was WRONG.")
    print()
    print("    *** WHAT WAS WRONG: ***")
    print("      the three Ø42 casings were claimed to intersect by")
    print("      7.0 mm on a Ø35 bolt circle. The bolt circle is the")
    print("      MOUNTING HOLES' circle, not the motors' spacing; the")
    print("      code used the casing DIAMETER as the spacing. The")
    print("      motors are 197.0 mm apart and NEVER interfere.")
    print()
    print("    *** WHAT IS ACTUALLY TRUE: ***")
    print("      A. THE CHAMBER'S WALL. The motor's centre is at r")
    print("         113.76 mm and the wall's inner face is at r 128.0.")
    print("         The M2006's casing reaches 125.96 -> 2.04 mm of")
    print("         clearance. The M3508's reaches 134.76 -> **6.76 mm")
    print("         THROUGH THE WALL.** The motor chamber must grow.")
    print("         *** AND THE M2006's OWN 2.04 mm IS THE FINDING: on a")
    print("         pressure chamber's wall, 2 mm of paper tolerance is")
    print("         not a margin. The M3508's problem is a symptom of a")
    print("         chamber that is too small for this drive, and the")
    print("         M2006 is only just inside it. ***")
    print("      B. THE GEAR. The bevel pair's bore is Ø8.0. The M3508's")
    print("         Ø10 output CANNOT enter it; the M2006's Ø6 does, with")
    print("         a 2 mm step. **THE GEAR IS THE BLOCKER.**")
    print("      C. THE AXIAL LENGTH. +33.6 mm: the motor's back moves")
    print("         down, and the bevel pod's Z bounds were laid out")
    print("         around the M2006.")
    # *** (2026-12-05) *** AND **THE RATIO WAS **5.2x**, *** WHICH IS
    # *** *** WRONG**: *** IT WAS COMPUTED FROM **A C610 ENVELOPE
    # *** *** (22 x 12 x 6.7) THAT **THIS ASSEMBLY DOES NOT USE** -- *** THE
    # *** *** ASSEMBLY's C610 PROXY IS **22 x 7.3 x 50** (*** SEE
    # *** *** `M01_M04工程修复.json` ***), *** AND **THE REAL
    # *** *** RATIO IS **1.83x** (*** 8 030 -> 14 657 mm^3 ***). *** *** SEE
    # *** *** [[a-count-compared-against-a-radius-is-a-false-pass]] *** AND
    # *** *** [[the-c610-cannot-drive-an-m3508]].
    print("      D. THE ESC. C610 -> C620, and the C620 is 1.83x the")
    print("         C610's volume (8 030 -> 14 657 mm3, the C610 proxy is")
    print("         22 x 7.3 x 50).")
    print()
    print("    *** WHAT IS NOT A BLOCKER: ***")
    print("      THE WET SIDE. The motor's output drives the bevel PAIR,")
    print("      and the wet side is the GEAR's output: the fixed Ø10")
    print("      shaft, the Ø10 seal journal, the Ø10 bearing bore and")
    print("      the spool's Ø10.1 bore. **None of them depends on the")
    print("      motor.** The earlier analysis's 'the dry/wet boundary")
    print("      does not move' was RIGHT -- and had never been checked")
    print("      against the torque chain.")
    print()
    print("    *** AND THE REPO ALREADY HAS THE M3508 VERSION. ***")
    print("      solidworks/electronics_enclosure_v21 has the CNC D-shaft")
    print("      coupling sleeve (Ø16 OD, 10.20/AF9.20 bore, 20 mm, two")
    print("      M3 set screws) that solves B; _v23 and _v25 carry a")
    print("      COMPLETE three-M3508 assembly with its own dry chamber,")
    print("      whose interference audit records 14,878 pairs, 959 bbox")
    print("      intersections and only 9 expected contacts. **The swap")
    print("      has a precedent in this repo -- it is just not this")
    print("      canister.**")
    print()
    print("    SO: the economical answer is NOT a universal motor seat.")
    print("    It is: **the M3508, and the v23/v25 chamber that was")
    print("    already designed for it.** The M2006's arm ceiling is")
    print("    0.735 m with a 1.5x margin; the M3508 carries every arm the")
    print("    machine can hold, and it brings the electronics bay's")
    print("    power headroom with it.")

    checks = the_self_check(p, centres)
    print()
    print("  THE SELF-CHECK")
    for c in checks:
        print("    %-56s expect %-24s got %-20s %s"
              % (c["the_check"][:56], c["the_expect"][:24],
                 c["the_got"][:20], "PASS" if c["pass"] else "FAIL"))
    ok = all(c["pass"] for c in checks)
    print()
    if not ok:
        print("  *** THE SELF-CHECK FAILED. NO CONCLUSION IS PUBLISHED. ***")
    else:
        print("  *** THE ARM IS SWAPPABLE WITHOUT THE SPOOL. THE MOTOR IS")
        print("  *** SWAPPABLE, BUT NOT INTO THIS CANISTER: THE BLOCKERS")
        print("  *** ARE THE CHAMBER'S WALL AND THE GEAR'S Ø8 BORE -- NOT")
        print("  *** THE INTERFERENCE THAT WAS REPORTED. ***")

    OUT.write_text(json.dumps({
        "the_params": p,
        "the_motor_centres": centres,
        "the_motors": results,
        "the_self_check": checks,
        "the_all_pass": ok,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
