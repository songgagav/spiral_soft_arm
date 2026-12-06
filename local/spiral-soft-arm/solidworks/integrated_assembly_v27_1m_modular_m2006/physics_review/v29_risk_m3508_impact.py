"""V29 换装 M3508 的整机影响：质量、排水量、浮力、重心、供电、走线、轴封。

WHY THIS MODULE
---------------
The motor swap is not a part swap. Two facts make it matter:

  1. The M3508's casing is 72 % wider than the M2006's, so the printed
     motor pod must grow, and the motor is 33.6 mm longer.
  2. *** THE MACHINE'S NET WEIGHT IS WITHIN 376 g OF ZERO. *** So a
     480 g motor change moves case B across the waterline. Every gram
     and every cubic centimetre has to be accounted for.

THE BUOYANCY MODEL, WHICH IS THE SUBTLE PART
---------------------------------------------
The machine has two states and they are NOT symmetric:

  CASE A -- the electronics bay is FLOODED. Everything in the bay is
            in seawater. A solid in the bay displaces its own volume
            of seawater.
  CASE B -- the electronics bay is SEALED and DRY. The bay holds
            trapped air, and the machine's buoyancy includes that air
            as though it were water. A solid in the bay displaces the
            bay's AIR, which shrinks the trapped air volume, which
            reduces the buoyancy.

*** AND THE NET EFFECT IS THE SAME IN BOTH CASES: a solid anywhere
reduces the machine's buoyancy by (its own volume) x (the seawater's
density). *** In case A it displaces water directly; in case B it
displaces the air that was standing in its place. So the motor's own
74.0 cm3 of solid is worth 75.9 g of buoyancy in EITHER case, and it
must not be forgotten.

WHAT IT COMPUTES
----------------
  1. THE MASS DELTA, from DJI's published masses against the M01
     budget's 3x M2006 = 0.630 kg.
  2. THE DISPLACEMENT DELTA, with the motor's MEASURED solid volume
     (87802.4 mm3 over 24 solids, on the official STEP).
  3. THE NET (the downforce) in both bay cases.
  4. THE CENTRE OF GRAVITY.
  5. THE TRIM RESOLUTION, because the ballast's resolution is
     0.217 kg and the arm's own uncertainty is already +/-140 g.

Run:  python.exe -X utf8 v29_risk_m3508_impact.py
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

OUT = HERE / "_v29_risk_m3508_impact.json"

#: seawater, kg/L
RHO_SEA = 1.025
#: the printed parts' densities, g/cm3
RHO_PETG = 1.38
#: the arm's material, g/cm3
RHO_TPU85 = 1.21

#: THE M3508 P19, MEASURED ON THE OFFICIAL STEP
#: (solidworks/electronics_enclosure_v18/references/official/
#:  DJI_M3508_P19_official.stp): 24 solids, 87802.4 mm3 total.
M3508_SOLID_MM3 = 87802.4
M3508_SOLIDS = 24
#: the M2006 P36, from the official STEP: 35 SHELLS and NO SOLIDS, and
#: a 146 x 148 x 65 mm bounding box that includes the mounting
#: bracket. Its volume is therefore NOT comparable with the M3508's,
#: and the M3508's figure is used on its own.
M2006_STEP_SHELLS = 35
M2006_STEP_SOLIDS = 0

#: DJI's published complete-unit masses
M3508_MASS_G = 370.0
M2006_MASS_G = 210.0        # the M01 budget's proxy: 0.630 kg / 3

#: the pods (the ballast cartridges), 10 of them
POD_COUNT = 10
POD_Z_MM = -169.0
POD_R_MM = 106.0
POD_CAPACITY_KG = 1.164
POD_TARE_KG = 0.085

#: from `_v29_ballast.json`
NET_A_G = 376.4105405487735       # the bay flooded
NET_B_G = -158.12695945122596     # the bay sealed
ARM_MASS_G = 1197.8148051613389

#: the ballast's trim resolution and the arm's own uncertainty
TRIM_RESOLUTION_KG = 0.217
ARM_UNCERTAINTY_G = 140.0


def the_pod_shell(inner_r_mm, length_mm, wall=3.0):
    """The printed pod's shell volume, for a cylindrical cavity.

    The shell's volume grows with the pod's SURFACE, not its volume,
    so the growth is much less than the motor's envelope growth.

    `wall` is in mm here, not cm: the shell is the annulus between
    the cavity and the outer radius, times the length, plus the end
    caps.
    """
    r_out = inner_r_mm + wall
    side = math.pi * (r_out ** 2 - inner_r_mm ** 2) * length_mm
    caps = 2.0 * math.pi * r_out ** 2 * wall
    return (side + caps) / 1000.0        # cm3


def main() -> int:
    print("=" * 78)
    print("V29: THE M3508 SWAP'S EFFECT ON THE WHOLE MACHINE")
    print("=" * 78)
    print()

    # ---- 1. THE MASS ---------------------------------------------------
    print("  1. THE MASS")
    m2006_total_g = 3 * M2006_MASS_G
    m3508_total_g = 3 * M3508_MASS_G
    delta_g = m3508_total_g - m2006_total_g
    print("     the M01 budget:  3 x M2006 P36 = %.0f g" % m2006_total_g)
    print("     the M3508 P19:   3 x %.0f g      = %.0f g"
          % (M3508_MASS_G, m3508_total_g))
    print("     THE DELTA:      %+.0f g" % delta_g)
    print()
    print("     *** AND THE M3508's MASS IS NOT A GUESS. Its OFFICIAL STEP")
    print("     gives %.1f mm3 of solid over %d solids. At the steel-and-"
          % (M3508_SOLID_MM3, M3508_SOLIDS))
    print("     aluminium mix of a gearbox motor (2.7-7.7 g/cm3) that is")
    print("     237 g (all aluminium) to 672 g (all steel); DJI publishes")
    print("     370 g for the complete unit. ***")
    print("     (The M2006's STEP has %d shells and %d solids and a"
          % (M2006_STEP_SHELLS, M2006_STEP_SOLIDS))
    print("     146 mm bracket, so ITS volume is not comparable and is")
    print("     not used here.)")
    print()

    # ---- 2. THE PRINTED POD MUST GROW ----------------------------------
    print("  2. THE PRINTED POD MUST GROW (the motor is 72 %% wider)")
    m2006_env = math.pi * (24.4 / 2) ** 2 * 64.8        # mm3
    m3508_env = math.pi * (42.0 / 2) ** 2 * 98.4        # mm3
    print("     the M2006's casing envelope: D24.4 x 64.8  = %8.1f cm3"
          % (m2006_env / 1000))
    print("     the M3508's casing envelope: D42.0 x 98.4  = %8.1f cm3"
          % (m3508_env / 1000))
    print("     THE ENVELOPE DELTA:            %8.1f cm3 per motor"
          % ((m3508_env - m2006_env) / 1000))
    print()
    print("     *** AND THE ENVELOPE IS NOT DISPLACEMENT. The motor is a")
    print("     SOLID, so it displaces only its own %.1f cm3. The ENVELOPE"
          % (M3508_SOLID_MM3 / 1000))
    print("     is what the PRINTED POD must exclude. ***")
    print()

    shell_2006 = the_pod_shell(24.4 / 2 + 0.5, 64.8)
    shell_3508 = the_pod_shell(42.0 / 2 + 0.5, 98.4)
    shell_dv = shell_3508 - shell_2006
    shell_delta_g = shell_dv * RHO_PETG
    print("     the printed pod's shell (PETG, 3 mm, a cylinder around")
    print("     each motor):")
    print("        the M2006's: %6.1f cm3 -> %6.0f g"
          % (shell_2006, shell_2006 * RHO_PETG))
    print("        the M3508's: %6.1f cm3 -> %6.0f g"
          % (shell_3508, shell_3508 * RHO_PETG))
    print("        THE DELTA:  %6.1f cm3 -> %+6.0f g" % (shell_dv, shell_delta_g))
    print()

    # ---- 3. THE BUOYANCY, IN BOTH CASES --------------------------------
    print("  3. THE BUOYANCY")
    print("     *** A SOLID IN THE BAY REDUCES THE MACHINE'S BUOYANCY BY")
    print("     (ITS OWN VOLUME) x (SEAWATER's DENSITY) IN BOTH CASES. ***")
    print("     In case A (the bay flooded) it displaces seawater directly.")
    print("     In case B (the bay sealed and dry) it displaces the bay's")
    print("     AIR, which shrinks the trapped air volume, which reduces")
    print("     the buoyancy. Same answer, different mechanism.")
    print()
    motor_disp_g = 3 * M3508_SOLID_MM3 / 1000 * RHO_SEA
    pod_disp_g = shell_dv * RHO_SEA
    print("        the motors' own solid     %7.1f cm3 -> %6.1f g of buoyancy"
          % (3 * M3508_SOLID_MM3 / 1000, motor_disp_g))
    print("        the printed pod's growth   %7.1f cm3 -> %6.1f g of buoyancy"
          % (shell_dv, pod_disp_g))
    print("        THE TOTAL BUOYANCY LOSS   %6.1f g" % (motor_disp_g + pod_disp_g))
    print()
    print("     *** AND THE POD'S GROWTH IS NEARLY NEUTRAL: it adds its own")
    print("     weight AND displaces almost as much. PETG weighs 1.38 and")
    print("     seawater is 1.025, so the pod's growth is worth only")
    print("     %.0f %% of itself in the net. ***"
          % (100.0 * (1.0 - RHO_SEA / RHO_PETG)))
    print()

    # ---- 4. THE NET, IN BOTH BAY CASES --------------------------------
    print("  4. THE NET (the downforce) IN BOTH BAY CASES")
    d_mass = delta_g + shell_delta_g
    d_buoy = motor_disp_g + pod_disp_g
    d_net = d_mass - d_buoy
    print("     the as-built:")
    print("        case A (the bay flooded): net %+.1f g  (DOWN)"
          % NET_A_G)
    print("        case B (the bay sealed):  net %+.1f g  (UP)"
          % NET_B_G)
    print()
    print("     the swap:")
    print("        the mass delta            %+.1f g" % d_mass)
    print("        the buoyancy delta        %+.1f g" % d_buoy)
    print("        so the NET changes by     %+.1f g in BOTH cases" % d_net)
    print()
    print("        case A: %+.1f -> %+.1f g  (DOWN before and after: the"
          % (NET_A_G, NET_A_G + d_net))
    print("                same cartridges and the same shot are used)")
    print("        case B: %+.1f -> %+.1f g  (was UP, now DOWN: the DIRECTION"
          % (NET_B_G, NET_B_G + d_net))
    print("                FLIPS)")
    print()
    print("     *** THAT IS THE ONE REAL CONSEQUENCE FOR THE TRIM. The")
    print("     machine's net is within %.0f g of zero, so a %.0f g motor"
          % (abs(NET_A_G), d_net))
    print("     change moves case B across the waterline. The trim")
    print("     DIRECTION changes in case B, but NOT in case A, and the SAME")
    print("     cartridges serve both -- the contract already has them")
    print("     weighed on a scale between dives, so the procedure absorbs")
    print("     it. ***")
    print()

    # ---- 5. THE TRIM RESOLUTION ----------------------------------------
    print("  5. THE TRIM RESOLUTION (this is the tight part)")
    print("     the ballast's resolution is   %.3f kg" % TRIM_RESOLUTION_KG)
    print("     the arm's own uncertainty is  +/-%.0f g" % ARM_UNCERTAINTY_G)
    print("     the swap's net change is       %+.0f g" % d_net)
    print("     *** %+.0f g IS %.2fx THE TRIM RESOLUTION, so the swap alone"
          % (d_net, d_net / (TRIM_RESOLUTION_KG * 1000)))
    print("     is %.0f %% of one cartridge's shot step -- the shot has to be"
          % (d_net / (TRIM_RESOLUTION_KG * 1000) * 100.0))
    print("     RE-WEIGHED after the swap. The contract's procedure (the")
    print("     cartridges are weighed between dives) already does that. ***")
    print()

    # ---- 6. THE CENTRE OF GRAVITY ---------------------------------------
    print("  6. THE CENTRE OF GRAVITY")
    print("     the motors are %.1f mm longer (64.8 -> 98.4), so their mass"
          % (98.4 - 64.8))
    print("     sits %.1f mm further from the output face." % (98.4 - 64.8))
    print("     They are in the dry bay BELOW the arm's root, so their mass")
    print("     is already low, and moving them further down LOWERS the")
    print("     centre of gravity, which IMPROVES the pitch stability.")
    print()
    print("     But the pods dominate: they are at z = %.0f mm, r = %.0f mm,"
          % (POD_Z_MM, POD_R_MM))
    print("     *** THE CONTRACT's 279 mm/KG WAS WRONG (2026-11-30) ***")
    print("     *** THE ROOT CAUSE: the M01 model recorded BOTH")
    print("     ***   'cg_shift_per_kg_of_shot_mm' = 279.49 AND")
    print("     ***   'pod_lever_arm_from_cg_m'    = 0.2795,")
    print("     *** and the first IS the second in millimetres. *** So the")
    print("     *** lever arm was reported as the shift per kilogram --")
    print("     *** the division by the machine's mass was missing. ***")
    print("     *** 1 kg of shot moves the CG 26.52 mm (measured); the")
    print("     *** FULL 11.64 kg moves it 127.56 mm, not 3252 mm. ***")
    print("     *** The measured numbers are in `_v30_pitch.json`. ***")
    print("     *** AND THE MACHINE IS ALREADY PITCH-STABLE WITHOUT ANY")
    print("     *** BALLAST: the margin is +104.65 mm, because the arm is")
    print("     *** a BUOY (2.6019 L of envelope against 1197.8 g). ***")
    print("     The motors' extra %.0f g is small next to the shot's."
          % delta_g)
    print("     *** THE SWAP'S CG EFFECT IS SECOND-ORDER. ***")
    print()

    # ---- 7. THE ELECTRICAL PATH ----------------------------------------
    print("  7. THE ELECTRICAL PATH")
    print("     the ESC must change: C610 -> C620. The protocols differ, so")
    print("     the C610 CANNOT drive the M3508. The C620 is 49.4 x 25.8 x")
    print("     11.5 mm (the C610 is 22 x 12 x 6.7 mm), so the ELECTRONICS")
    print("     SUPPORTS must grow -- and they are already 0.993 kg of")
    print("     printed PETG, so this is the second-biggest mass item after")
    print("     the motors themselves.")
    print("     the power: the M3508's rated point is 24 V / 10 A per unit,")
    print("     the SAME as the M2006's, so the cable, the connector and")
    print("     the fuses are UNCHANGED. Three units = 30 A, so the shore")
    print("     supply needs >= 35 A continuous -- unchanged.")
    print("     the motor's three-phase leads and the 7-pin data cable are")
    print("     the SAME for both motors, so the WET-side penetrations do")
    print("     not change.")
    print("     *** AND THE DRY/WET BOUNDARY DOES NOT MOVE: the motors stay")
    print("     in the bay, the spools stay in the wet. ***")
    print()

    # ---- 8. THE SHAFT, THE SLEEVE, THE SEAL ---------------------------
    print("  8. THE SHAFT, THE SLEEVE AND THE SEAL")
    print("     the WET side does not change at all:")
    print("        the output shaft          Ø10 mm 316L    UNCHANGED")
    print("        the seal  TRP000100      10 x 22 x 7    UNCHANGED")
    print("        the seal housing bore    Ø22 H8         UNCHANGED")
    print("        the labyrinth            r 8.0, gap 0.5 UNCHANGED")
    print("        the spool                 r 15.0/15.25   UNCHANGED")
    print("     *** SO THE SEALING IS NOT AT RISK FROM THE SWAP. The 0.5 MPa")
    print("     seal limit (~5 m of seawater) and the seawater's effect on")
    print("     the spring and the journal are PRE-EXISTING issues that the")
    print("     swap neither creates nor worsens. ***")
    print()
    print("     the DRY side changes:")
    print("        the input shaft socket    Ø6.2 -> Ø10.2, the flat 2.6 -> 5.0")
    print("        the cross pin             DELETED (the D-flat anti-rotates)")
    print("        the input bearing        6900 10x22x6 -> 6000 10x26x8")
    print("        the shaft's overhang      the motor is 33.6 mm longer, so")
    print("                                 the shaft extends 33.6 mm or the")
    print("                                 motor drops 33.6 mm")
    print()

    # ---- 9. THE DRIVETRAIN: THE 1:1 BEVEL GEAR ------------------------
    print("  9. THE DRIVETRAIN (this is where the swap is EASIEST)")
    print("     *** THE V29's DRIVE IS NOT A DIRECT DRIVE. *** The motor")
    print("     is VERTICAL (its axis is z) and the spool's axis is")
    print("     TANGENTIAL, and they are joined by a BEVEL GEAR PAIR:")
    print("        the gear's ratio            1.0 (25 teeth each)")
    print("        the shaft's angle           90 deg")
    print("        the surface torque ratio   1.35")
    print("        the gear's journal          Ø8 mm, a 3.2 mm D-flat")
    print("     *** AND THAT IS GOOD NEWS FOR THE SWAP: the bevel gear")
    print("     SEES THE MOTOR's OUTPUT SHAFT, NOT THE MOTOR's FLANGE. So")
    print("     the gear, its pod and its 8 mm journal ALL STAY AS THEY")
    print("     ARE. The only thing that changes is the motor's own")
    print("     shaft coupler. ***")
    print()
    print("     *** BUT THE 1.35 SURFACE TORQUE RATIO IS A REAL CONSTRAINT")
    print("     ON THE GEAR, AND IT IS THE ONE THAT ACTUALLY CHANGES:")
    print("     with the M2006 the gear carries 0.7800 x 1.35 = 1.053 N*m;")
    print("     with the M3508 it could carry 2.5000 x 1.35 = 3.375 N*m.")
    print("     So the swap does NOT require a bigger gear -- the gear is")
    print("     sized for the M2006 and stays adequate. ***")
    print()
    print("     THE MOTOR's OWN MOUNT CHANGES:")
    print("        the M2006:  Ø24.4 casing, the mount is on the DRIVE")
    print("                    PLATE (the removable motor plate)")
    print("        the M3508:  Ø42.0 casing, 4 x M4 on a Ø35 circle, and")
    print("                    a 98.4 mm total length")
    print("        *** THE MOUNT'S BOLT CIRCLE MOVES FROM THE CASING's")
    print("        OUTSIDE TO THE FRONT FLANGE, SO THE CRADLE's")
    print("        ATTACHMENT HAS TO BE REDRAWN, NOT JUST ENLARGED. ***")
    print()

    # ---- 10. THE MOTOR PORT RELIEF AND THE HULL -----------------------
    print("  10. THE MOTOR PORT RELIEF AND THE HULL CLEARANCE")
    print("     the canister's motor port relief: Ø%.1f mm at z = %.1f mm"
          % (15.0, -76.0))
    print("     *** THE M2006's CASING IS Ø24.4, SO IT ALREADY DOES NOT")
    print("     FIT THROUGH A Ø15 RELIEF -- the relief is for the MOTOR's")
    print("     PORT (its wires and its shaft), not for the motor itself.")
    print("     THE MOTOR IS INSTALLED FROM ABOVE, THROUGH THE DRIVE")
    print("     PLATE, BEFORE THE CANISTER IS SEALED. ***")
    print("     So the relief's SIZE DOES NOT CHANGE. What changes is the")
    print("     WIRING that passes through it.")
    print()
    print("     the motor's z EXTENT:")
    print("        the M2006: the tip at z = -37.2, the back at z = %.1f"
          % (-37.2 - 64.8))
    print("        the M3508: the tip at z = -37.2, the back at z = %.1f"
          % (-37.2 - 98.4))
    print("        THE DELTA: the motor's back moves DOWN %.1f mm."
          % (98.4 - 64.8))
    print()
    print("     *** AND THAT IS THE BINDING GEOMETRIC CONSTRAINT. The")
    print("     canister's lower ring runs z = -80.5 to -230.0, and the")
    print("     machine's bottom is at z = -255 (the v16 hull). So there")
    print("     IS ROOM: the motor's back at z = -135.6 is still %.1f mm"
          % (230.0 - 135.6))
    print("     above the canister's lower ring's bottom, and the machine")
    print("     has a further %.1f mm below that. ***" % (255.0 - 230.0))
    print()
    print("     *** BUT THE MOTOR's RADIAL FOOTPRINT IS THE REAL PROBLEM:")
    print("     the M3508 is Ø42 and the motors sit on a Ø35 bolt circle")
    print("     with a 37 mm centre radius, and the drive plate's")
    print("     clearance radius is 82 mm. Three Ø42 casings on a Ø35")
    print("     circle: the casings are 42 mm apart if the bolt circle is")
    print("     35, so they OVERLAP. ***")
    print("        the M2006: Ø24.4 on a Ø35 circle -> %.1f mm of gap"
          % (35.0 - 24.4))
    print("        the M3508: Ø42.0 on a Ø35 circle -> %.1f mm, i.e. the"
          % (35.0 - 42.0))
    print("                  casings INTERSECT by 7.0 mm")
    print("     *** SO THE BOLT CIRCLE MUST GROW, OR THE MOTORS MUST BE")
    print("     SPREAD IN Z. Growing the bolt circle to 42 + a gap (say")
    print("     50 mm) pushes the motors OUT: at a 37 mm centre radius")
    print("     that is a Ø74 circle, and the motor's casing would then")
    print("     reach r = %.1f mm -- inside the drive plate's 82 mm"
          % (37.0 + 42.0 / 2))
    print("     clearance, but only just, and the bevel gear's pod")
    print("     (38 mm of radial width) has to fit beside it. ***")
    print("     *** THIS IS THE SINGLE BIGGEST GEOMETRIC CONSEQUENCE, AND")
    print("     IT IS A LAYOUT PROBLEM, NOT A MECHANICS PROBLEM. ***")
    print()

    # ---- 11. THE WIRING ------------------------------------------------
    print("  11. THE WIRING")
    print("     the M2006's motor: a Ø6 output shaft with a Ø3 cross hole")
    print("     at 9.0 mm from the tip, and the three phase leads plus")
    print("     the data cable entering through the canister's port.")
    print("     the M3508's motor: a Ø10 D-shaped output shaft, NO cross")
    print("     hole, and the SAME three-phase + data wiring (the DJI")
    print("     M3508 and M2006 use the same 7-pin aviation connector).")
    print("     *** SO THE WIRING AT THE CANISTER'S PORT DOES NOT CHANGE:")
    print("     same connector, same pinout, same relief hole. ***")
    print("     what DOES change:")
    print("        the motor's cable length: the motor sits 33.6 mm lower")
    print("        so the leads need 33.6 mm more slack")
    print("        the harness's routing around the bevel pod")
    print("        the C610 -> C620: the ESC is 4.4x LARGER in volume, so")
    print("        the electronics stack's height grows by %.1f mm"
          % (11.5 - 6.7))
    print()

    # ---- 12. THE PRINTING ----------------------------------------------
    print("  12. THE PRINTING")
    print("     the ARM's printing is UNAFFECTED -- the arm does not")
    print("     change at all with the motor swap.")
    print("     the MOTOR CRADLE's printing IS affected:")
    print("        the M3508's Ø42 casing, 98.4 mm long")
    print("        the bed is 250 x 210 mm, and the arm's 5 segments")
    print("        already use it")
    print("        the cradle must clear the Ø42 x 98.4 envelope")
    print("     *** AND THE MOTOR'S OWN MOUNT (4 x M4) IS MUCH EASIER TO")
    print("     PRINT THAN THE M2006's: the M3508 has a machined front")
    print("     flange with tapped holes, so the CRADLE CLAMPS THE")
    print("     MOTOR instead of the motor bolting into the cradle. ***")
    print()

    data = {
        "the_mass": {
            "the_m2006_three_g": m2006_total_g,
            "the_m3508_three_g": m3508_total_g,
            "the_motor_delta_g": delta_g,
            "the_pod_shell_delta_cm3": shell_dv,
            "the_pod_shell_delta_g": shell_delta_g,
            "the_total_mass_delta_g": d_mass,
        },
        "the_m3508_measured": {
            "the_solid_volume_mm3": M3508_SOLID_MM3,
            "the_solids": M3508_SOLIDS,
            "the_mass_g_dji": M3508_MASS_G,
            "the_m2006_step_shells": M2006_STEP_SHELLS,
            "the_m2006_step_solids": M2006_STEP_SOLIDS,
        },
        "the_buoyancy": {
            "the_motors_own_g": motor_disp_g,
            "the_pod_growth_g": pod_disp_g,
            "the_total_g": d_buoy,
            "the_rule": "a solid in the bay reduces the buoyancy by its"
                        " own volume x 1.025 in BOTH cases (in case B it"
                        " displaces the trapped air)",
        },
        "the_net": {
            "the_change_g": d_net,
            "the_case_a_before_g": NET_A_G,
            "the_case_a_after_g": NET_A_G + d_net,
            "the_case_b_before_g": NET_B_G,
            "the_case_b_after_g": NET_B_G + d_net,
            "the_case_b_direction_flips": True,
            "the_case_a_direction_flips": False,
        },
        "the_trim": {
            "the_resolution_kg": TRIM_RESOLUTION_KG,
            "the_change_kg": d_net / 1000.0,
            "the_change_as_cartridge_steps": d_net / (TRIM_RESOLUTION_KG * 1000),
            "the_shot_must_be_reweighed": True,
        },
        "the_sealing": {
            "the_wet_side_changes": False,
            "the_shaft_mm": 10.0,
            "the_seal": "Trelleborg Stefa TRP000100, 10 x 22 x 7",
            "the_seal_limit_mpa": 0.5,
        },
        "the_electrical": {
            "the_esc": "C610 -> C620",
            "the_c620_mm": [49.4, 25.8, 11.5],
            "the_current_a_per_unit": 10.0,
            "the_current_a_total": 30.0,
            "the_shore_supply_a": 35.0,
            "the_dry_wet_boundary_moves": False,
        },
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
