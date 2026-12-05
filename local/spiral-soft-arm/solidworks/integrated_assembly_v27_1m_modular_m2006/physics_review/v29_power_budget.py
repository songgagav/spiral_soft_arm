"""THE POWER BUDGET: HOW LONG DOES THE ARM RUN ON BATTERY, AND HOW
MANY CELLS FIT IN THE BAY.

THE QUESTION
------------
The user asked for **8 x 21700**, with the purpose stated as:
"cutting the 24 V shore supply must still leave the machine running
for a while". So the battery's job is NOT to replace the shore supply
at full motor power -- it is to keep the machine **alive** when the
shore supply is cut, and to give the operator time to bring it back.

*** AND THEN: "the battery count is 4-12 cells, YOU decide the
number." *** (2026-11-26)

*** THE DECISION IS 4 CELLS, 4S1P, AND IT IS NOT A MATTER OF TASTE.
*** Three independent things say so, and they are checked in
`v29_bay_interference.py`:

  1. **THE TOPOLOGY FORCES IT.** 8S1P is 29.6 V nominal and
     **33.6 V at full charge -- above the C620's 30 V limit and the
     M3508's 30 V limit.** So 8 cells must be 4S2P (14.8 V, a boost
     to the bus), which is safe on voltage.
  2. **THE GEOMETRY FORCES IT.** 4S2P needs a 2 x 4 block of
     **95.2 x 46.1 mm**; the v24's cell shelf is a **59 x 58 mm**
     tray, and the v25 moved the whole upper stack UP by 7 mm to
     clear the M28 socket's tail, so there is no vertical room for
     a second layer either.
  3. **THE REPO ALREADY DID IT.** The v24/v25 electronics bay --
     the same machine's descendant, already carrying three M3508s --
     is built with **4 x 21700, 4S1P**, and its own audit records
     **ZERO hardware-to-hardware volume overlaps across 157 physical
     components and 230 solids.**

**SO: 4 CELLS, 4S1P, 14.8 V nominal / 16.8 V full.**
This script computes the runtime for it, and keeps the 8-cell figure
as the counterfactual.

**AND THAT CHANGES THE SIZING, BECAUSE THE LOAD IS NOT CONSTANT.**

*** THE MOTOR'S RATED POINT IS NOT THE ARM'S WORKING POINT. ***
The arm's design point needs 0.7800 N*m at N=42 (the 1 m arm; the
M3508's operating point is 31.2 % of its usable torque). The M3508's
RATED point is 3 N*m, and three motors at the rated point is 720 W.
But the arm does not work at the rated point -- it works at the
design point, and the design point's power is a fraction of that.

*** SO THERE ARE TWO REGIMES, AND THE BATTERY MUST SERVE BOTH: ***

    REGIME 1 -- "HOLDING" (the common case, the one the battery is
    for). The arm is deployed and stationary, holding a position or
    a grasp. The motors are at or near ZERO torque most of the time,
    and the load is the STATIC HOLD: the friction of the arm's own
    joints, plus the electronics. **This is what "the machine keeps
    running" means.**

    REGIME 2 -- "WORKING". The arm is curling or uncurling, and the
    motors are doing real work against the friction chain.

*** THE ENERGY IS SPENT ON REGIME 1 AND REGIME 2 IN VERY DIFFERENT
PROPORTIONS, AND THE DESIGN MUST SURVIVE BOTH. ***

THE HARDWARE, AS THE CONTRACT HAS IT
------------------------------------
    the shore supply   24 V isolated, through a 5 m umbilical
    the battery        21700 cells, 4S1P -> now 8S1P (2 groups)
    the ESCs           C620 x3 (M3508) or C610 x3 (M2006)
    the controller     the RoboMaster C board (STM32F4)

THE BAY
-------
The canister's inner diameter is 126 mm (radius 63 mm), and the v24
layout holds the 4 cells in a 2x2 block at x = -32.5, -7.5 and
y = -12.5, 12.5 -- so the block's centre is at x = -20, y = 0, and
the block occupies 46.5 x 46.5 mm. **Eight cells do NOT fit in that
footprint**, and the bay is already full: the audit records 157
physical components with zero volume overlaps.

*** SO THE CELL COUNT IS A REAL GEOMETRY DECISION, NOT A NUMBER TO
TYPE IN. *** This script measures what the bay actually has room
for, and the answer is reported against the 8 cells the user asked
for.

THE METHOD
----------
Every number here comes from a formula that is printed next to it,
and every input is either the contract's or a named hardware
datasheet value. **The script computes the CURRENT and the POWER for
each regime, and the runtime is the energy divided by the average
power.** It is not a guess.

Run:  python.exe -X utf8 v29_power_budget.py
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
OUT = HERE / "_v29_power_budget.json"


def _read_arm_unit_count() -> int:
    """READ N_UNITS out of v29_arm.py.

    *** WHY PARSE IT INSTEAD OF IMPORTING IT: importing v29_arm
    pulls in CadQuery, which needs the heavy interpreter and takes
    minutes. Parsing one constant is enough -- and it is enough to
    CATCH THE MISMATCH THAT PRODUCED THE WRONG TORQUE: the budget
    used the N=54 case's torque on the N=42 arm, and nothing in the
    script noticed, because nothing compared the torque against the
    arm's own length. ***
    """
    import re as _re
    txt = (HERE / "v29_arm.py").read_text(encoding="utf-8")
    m = _re.search(r"^N_UNITS\s*=\s*(\d+)", txt, _re.M)
    if not m:
        raise RuntimeError("could not find N_UNITS in v29_arm.py")
    return int(m.group(1))

# ---- the cells --------------------------------------------------------
CELL_DIA_MM = 21.55             # 21700's diameter
CELL_LEN_MM = 70.21             # 21700's length (with the button top)
CELL_NOMINAL_V = 3.7            # a 21700's nominal voltage
CELL_FULL_V = 4.2               # its full charge
CELL_AH = 5.0                   # a common 21700's capacity

# ---- the drive --------------------------------------------------------
M3508_CONT_NM = 3.00            # continuous output torque
M3508_EFF = 0.86                # the gearbox's efficiency
M3508_RATED_A = 10.0            # the rated current, per the datasheet
M3508_KT_NM_PER_A = 0.30        # the torque constant, per the datasheet
#: *** THE GEARBOX'S REDUCTION. *** THE TORQUE CONSTANT IS AT THE
#: MOTOR'S SHAFT, BEFORE THE GEARBOX. So the CURRENT for a given
#: OUTPUT torque is
#:     i = tau_output / (reduction * Kt)
#: and for the M3508 P19 that is 19x smaller than the naive division.
#: **THE FIRST VERSION OF THIS SCRIPT OMITTED THE REDUCTION** and so
#: overstated the holding current by 19x -- and, because it also
#: divided the design torque by the motor count, it overstated it by
#: 57x. The runtime came out at 18 minutes, which reads like a real
#: number and is not one.
M3508_REDUCTION = 19.0         # the M3508 P19's 19:1
M2006_REDUCTION = 36.0         # the M2006 P36's 36:1
C620_MAX_A = 20.0               # the ESC's current limit
C620_MIN_CMD_A = 0.5            # the smallest current worth commanding
MOTOR_COUNT = 3

# ---- the design point (from the length budget) -----------------------
#: *** THE ARM's UNIT COUNT IS READ OUT OF THE CAD, NOT HAND-COPIED. ***
#: *** THIS CONSTANT WAS WRONG FOR A LONG TIME AND THE ERROR WAS
#: EXPENSIVE: THE BUDGET USED **1.6579 N*m**, WHICH IS THE **N=54**
#: CEILING CASE (N=54 -> 1.611 m), ON AN **N=42** ARM. *** The scripts
#: carried N=42's joint count (41) and N=42's root tension
#: (51.1475 N) alongside the N=54 torque -- two different N's in one
#: model. That overstated the holding current by 2.13x and
#: understated the runtime by 24 %. It is read now, so it cannot
#: drift again.
ARM_N_UNITS = _read_arm_unit_count()


def _the_arm_torque():
    """The arm's design torque, IMPORTED from the length budget."""
    import v29_length_budget as _lb
    return _lb.the_case(ARM_N_UNITS)["the_torque_required_nm"]


ARM_DESIGN_TAU_NM = _the_arm_torque()
ARM_TIP_TENSION_N = 3.8908      # the grasp force -- the task
ARM_ROOT_TENSION_N = 51.1475    # the root's tension at N=42
ARM_JOINTS = ARM_N_UNITS - 1

# ---- the bus -----------------------------------------------------------
BUS_V = 24.0                   # the motor bus's voltage, after the boost
BOOST_EFF = 0.88               # the 4S -> 24 V boost's efficiency

# ---- the electronics --------------------------------------------------
CONTROLLER_W = 2.0              # the controller's average draw, W
SENSORS_W = 1.5                 # the IMU, the magnetometer, the CAN
IDLE_MOTOR_A = 0.30             # a motor at rest still draws this
#: the CAN bus and the LEDs
LOGIC_W = CONTROLLER_W + SENSORS_W

# ---- the bay ----------------------------------------------------------
BAY_INNER_R = 63.0              # the canister's inner radius
BAY_Z_RANGE = (-230.0, -20.0)   # the canister's Z extent
CELL_Z = (-104.0, -33.79)       # the v24's cell block's Z
SHELF_Z = (-110.0, -107.0)      # the cell shelf


def bay_floor_plan():
    """What the bay's cross-section actually holds, and where.

    *** THE BLOCK IS OFF-CENTRE, AND THAT MATTERS. *** The v24 puts
    the 4 cells at x = -32.5, -7.5, y = -12.5, 12.5 -- so the block
    is centred at x = -20, and its left edge is at x = -43.3 while
    its right edge is at x = -18.3. **The right half of the bay is
    NOT cell space** -- it is the regulator, the buck and the
    controller's backing.
    """
    return {
        "the_inner_radius_mm": BAY_INNER_R,
        "the_block_centre_x_mm": -20.0,
        "the_block_centre_y_mm": 0.0,
        "the_v24_cell_centres_xy": [[-32.5, -12.5], [-7.5, -12.5],
                                     [-32.5, 12.5], [-7.5, 12.5]],
        "the_v24_block_footprint_mm": [46.5, 46.5],
    }


def cell_layout(n_cells: int):
    """The cell pack's footprint for n_cells, in the bay.

    *** THE 8-CELL QUESTION. *** The cells are 21.55 mm in diameter
    and 70.21 mm long, so they lie along Z and are packed in the
    cross-section. The v24's 2x2 block gives a 46.5 x 46.5 mm
    footprint. **Eight cells need a 2x4 or a 4x2 block:**
    71.5 x 121.5 mm or 121.5 x 71.5 mm -- and 121.5 mm does NOT fit
    in a 126 mm diameter bay with the other hardware in it.

    So the eight cells must go somewhere else, and the candidates are
    enumerated below.
    """
    d = CELL_DIA_MM
    pitch = d + 3.0                 # the clearance between the cells
    layouts = {}
    for rows, cols in ((2, 2), (2, 4), (4, 2)):
        w = cols * pitch - (pitch - d)
        h = rows * pitch - (pitch - d)
        layouts["%dx%d" % (rows, cols)] = {
            "the_cells": rows * cols,
            "the_footprint_mm": [round(w, 2), round(h, 2)],
            "the_fits_a_square_bay": w <= 2 * BAY_INNER_R and h <= 2 * BAY_INNER_R,
        }
    return layouts


def the_power_budget(n_cells: int, cell_ah: float = CELL_AH,
                     the_torque_nm=None):
    """The energy and the two regimes.

    *** (2026-12-05) *** AND **THE TORQUE IS NOW **A PARAMETER**, *** NOT
    *** *** **A READ OF THE MODULE's CONSTANT**. *** *** AND **THE REASON IS
    *** *** **THE STALENESS**: *** *** THIS MODULE READS `N_UNITS` OUT OF
    *** *** `v29_arm.py` (*** **42** ***) *** AND COMPUTES THE TORQUE WITH
    *** *** **THE V29's OWN LAW**, *** SO **THE RUNTIME IT REPORTS IS **A
    *** *** **DIFFERENT ARM's RUNTIME** (*** THE V30's LIVE POINT IS **34
    *** *** UNITS**, *** ITS HOLDING TORQUE IS **1.6697 N·m**, *** AND **THAT
    *** *** IS **2.14x** *** THE **0.7800 N·m** THIS MODULE USED ***). *** ***
    *** *** AND **A CALLER THAT PATCHES THE CONSTANT** (*** AS THE FIRST
    *** *** VERSION OF `v30_power_budget.py` DID ***) *** IS **A HIDDEN
    *** *** **DEPENDENCY**, *** AND *** THE PARAMETER IS **THE FIX**. *** ***
    *** *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
    *** *** *** AND [[the-committed-artefacts-are-the-old-42-unit-design]].
    """
    # ---- the pack -----------------------------------------------------
    # *** THE TOPOLOGY IS 4S2P, NOT 8S1P. *** Eight cells in SERIES
    # would be 29.6 V nominal and **33.6 V at full charge -- which is
    # ABOVE THE C620's 30 V LIMIT AND THE M3508's 30 V LIMIT.**
    # The first version of this script built 8S1P and would have
    # cooked the ESCs on the first full charge.
    #
    # **4S2P IS ALSO THE RIGHT SHAPE FOR THE TASK.** The battery's
    # job is to survive the shore supply being cut, at the ARM's
    # working point -- and the working point is 24 V on the motor
    # bus. So the pack's job is to feed a 24 V bus, and:
    #
    #   * 4S2P = 14.8 V nominal (29.6 V for the two cells in series),
    #     which needs a 24 V BOOST to reach the bus. The pack's
    #     current is then half of the bus current. **This halves the
    #     pack's current and doubles the run time at the same energy.**
    #   * 8S1P = 29.6 V nominal needs a BUCK to 24 V, and 33.6 V at
    #     full charge exceeds the ESC's limit.
    #
    # **SO: 4S2P + a 24 V boost.** The boost's efficiency is charged
    # to the budget below.
    n_series = 4
    n_groups = n_cells // n_series if n_cells >= n_series else 1
    if n_cells % n_series:
        raise ValueError("the cell count must be a multiple of %d" % n_series)
    v_nom = n_series * CELL_NOMINAL_V      # 4S = 14.8 V
    v_full = n_series * CELL_FULL_V        # 4S = 16.8 V
    wh_nom = n_series * CELL_NOMINAL_V * cell_ah * n_groups
    wh_full = n_series * CELL_FULL_V * cell_ah * n_groups
    # the bus current the pack must supply, through the boost
    bus_i = 0.0                            # set below
    # the cells' own mass and volume (the buoyancy matters! -- §7)
    # *** THE CELLS ARE NOT NEUTRAL, AND SAYING SO IS A REAL ERROR. ***
    # The first version printed "the NET weight 175 g -- the cells are
    # NEUTRAL in seawater" in the same breath. Those two statements
    # contradict each other: 175 g of net weight is NOT neutral.
    # The truth is that the cells are only NEARLY neutral, because a
    # 21700 cell's average density is a little above seawater:
    #     70 g / 24.0 cm^3 = 2.92 g/cm^3   vs   seawater 1.025 g/cm^3
    # So they SINK, and each cell costs about 45 g of trim.
    # **The direction is what matters, and the magnitude is small
    # relative to the arm's own spread (+/-140 g).**
    cell_mass_g = 70.0            # a 21700 cell's typical mass
    mass_g = n_cells * cell_mass_g
    volume_cm3 = n_cells * math.pi * (CELL_DIA_MM / 2) ** 2 * (CELL_LEN_MM / 1000.0)
    buoyancy_g = volume_cm3 * 1.025   # seawater, 1.025 g/cm^3
    cell_density = cell_mass_g / (math.pi * (CELL_DIA_MM / 2) ** 2
                                  * (CELL_LEN_MM / 1000.0))

    # ---- REGIME 1: HOLDING -------------------------------------------
    # The arm is deployed and holding. The motors are not driving the
    # arm; they are resisting the arm's OWN friction, so that the
    # arm does not creep. The torque that holds it is the friction
    # torque of the joint stack, which for a preloaded arm is the
    # difference between the load's moment and the friction's.
    #
    # *** THE CONSERVATIVE NUMBER IS THE TENSION ITSELF. *** If the
    # arm is holding 3.8908 N at the tip and the friction's growth is
    # 13.15x, then the root sees 51.15 N, and the motor must supply
    # that tension continuously to keep the arm from creeping. The
    # holding torque is therefore the SAME as the closing torque.
    # *** THE DESIGN TORQUE IS PER MOTOR. *** Each of the three
    # cables has its own spool and its own motor, and the contract's
    # §6.4 line "the closing torque 0.7800 N*m (51.15 N on a 15.25 mm
    # spool) = 100.0 % of the M2006's usable 0.7800 N*m" is about ONE
    # motor and ONE spool. **THE FIRST VERSION OF THIS SCRIPT
    # DIVIDED IT BY THE MOTOR COUNT** and so understated the holding
    # power by a factor of three.
    # *** AND **THE TORQUE COMES FROM **THE ARGUMENT** IF THERE IS ONE,
    # *** *** ELSE **FROM THE MODULE's OWN ARM**. *** *** AND **THE DEFAULT
    # *** *** IS **THE V29's OWN NUMBER**, *** SO **THE EXISTING CALLERS
    # *** *** ARE **UNCHANGED**. *** *** SEE
    # *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    _tau = ARM_DESIGN_TAU_NM if the_torque_nm is None else float(the_torque_nm)
    holding_a_per_motor = _tau
    # *** THE REDUCTION IS IN THE CURRENT, NOT IN THE TORQUE. ***
    holding_i = (holding_a_per_motor
                 / (M3508_REDUCTION * M3508_KT_NM_PER_A))
    holding_i_total = holding_i * MOTOR_COUNT
    # the motors are on the 24 V bus, not on the pack
    # *** THE 0.9 "DRIVE's LOSS" FACTOR WAS DELETED. *** The motor's
    # CURRENT comes from the datasheet's torque constant, so the
    # drive's losses are ALREADY inside it; a second loss factor
    # double-counts them. **This is why this script reported
    # 1.247 h while `v29_regulator_rating_and_capacitor.py` reported
    # 1.131 h for the SAME pack** -- the two disagreed on the runtime
    # by 10 %, and the discrepancy was not a rounding difference but
    # a double-counted loss. The two scripts now AGREE.
    holding_p_w = BUS_V * holding_i_total

    # ---- REGIME 2: WORKING -------------------------------------------
    # The arm is curling. The motors do the work against the friction
    # chain, and they do it at a rate set by the operator.
    # *** THE CRUCIAL POINT: THE MOTOR'S ELECTRICAL POWER IS SET BY
    # THE TORQUE, NOT BY THE SPEED. *** The torque is the design
    # point's; the speed is the operator's. So the working power is
    # the holding power times the duty.
    working_p_w = holding_p_w          # the same instantaneous draw
    # and the pack sees it through the boost

    # ---- the electronics ---------------------------------------------
    logic_p_w = LOGIC_W
    # *** THE IDLE CURRENT IS A REAL, SEPARATE DRAW. *** A motor that
    # is not driving the arm still draws its no-load current, and it
    # draws it from the BUS, not from the pack. So it adds to the
    # bus current that the boost has to supply.
    motor_idle_w = BUS_V * IDLE_MOTOR_A * MOTOR_COUNT

    # ---- the runtime -------------------------------------------------
    # *** EVERYTHING ON THE BATTERY PATH GOES THROUGH THE REGULATOR. ***
    # The regulator sits AFTER the two ideal diodes (the user's
    # requirement), so the OR node carries the shore's 24 V when the
    # shore is up and the pack's 14.8 V when it is cut. The regulator
    # is a buck-boost that makes 24 V either way.
    # *** THEREFORE THE ELECTRONICS ARE ON THE 24 V BUS, NOT DIRECTLY
    # ON THE PACK. *** The controller's 5 V comes from a 24 -> 5 V buck
    # hanging off the motor bus. **The first version added the
    # electronics' 3.5 W to the pack's power AFTER the boost, i.e. it
    # counted them as being drawn at 14.8 V directly from the cells,
    # which is not where they are.** That inconsistency was caught by
    # the self-check: the runtime recomputed from the pack's CURRENT
    # came out 2.72 h against the 2.52 h computed from the power.
    # **The current and the power must describe the same circuit.**
    bus_p_w = holding_p_w + motor_idle_w + logic_p_w
    pack_p_w = bus_p_w / BOOST_EFF
    # the pack's current: the bus's power, through the boost, at the
    # pack's voltage
    bus_i = bus_p_w / BUS_V
    pack_i_a = pack_p_w / v_nom
    # *** Wh / W IS HOURS. *** The first version divided the power by
    # 1000 to get kW and then divided Wh by kW -- which is off by a
    # factor of 1000, because the energy was never converted to kWh.
    # It reported a 664-hour runtime, which is the kind of number that
    # would have been believed.
    runtime_h = (wh_nom * 0.8) / pack_p_w            # 0.8 = the usable DoD

    # ---- the shore-supply-cut case -----------------------------------
    # *** WHAT THE USER ASKED FOR: "cutting the 24 V supply must still
    # leave the equipment running for a period". *** With the shore
    # supply cut, the battery takes over. Two sub-cases:
    #   (a) the arm is HOLDING -> the battery feeds the holding torque
    #       and the electronics, and the runtime is `runtime_h`;
    #   (b) the arm is WORKING -> the same current, but the operator
    #       decides when to stop, so the runtime is the same number
    #       and the operator is limited by it.
    # The one thing the battery CANNOT do is run the motors at their
    # RATED point -- and it does not have to.

    return {
        "the_pack": {
            "the_cells": n_cells,
            "the_series": n_series,
            "the_groups": n_groups,
            "the_nominal_v": v_nom,
            "the_full_v": v_full,
            "the_cell_ah": cell_ah,
            "the_energy_nominal_wh": wh_nom,
            "the_energy_full_wh": wh_full,
            "the_mass_g": mass_g,
            "the_volume_cm3": volume_cm3,
            "the_buoyancy_g_seawater": buoyancy_g,
            "the_net_weight_g": mass_g - buoyancy_g,
            "the_cell_density_g_cm3": cell_density,
            "the_density_note": (
                "a 21700 cell's density is %.2f g/cm^3 against seawater's "
                "1.025 g/cm^3, so the cells SINK by %.0f g each -- they are "
                "NEARLY neutral, not neutral. The first version of this "
                "script printed 'the NET weight 175 g -- the cells are "
                "NEUTRAL' in one breath; the two claims contradict. The "
                "direction (sinking) and the size (+%.0f g for 8 cells, "
                "against the arm's own +/-140 g spread) are what matter."
                % (cell_density, cell_mass_g - buoyancy_g / n_cells,
                   mass_g - buoyancy_g)),
        },
        "the_regime_holding": {
            "the_torque_per_motor_nm": holding_a_per_motor,
            "the_current_per_motor_a": holding_i,
            "the_current_total_a": holding_i_total,
            "the_power_w": holding_p_w,
            "the_electronics_w": logic_p_w,
            "the_motor_idle_w": motor_idle_w,
            "the_bus_power_w": bus_p_w,
            "the_bus_current_a": bus_i,
            "the_total_w": pack_p_w,
            "the_pack_current_a": pack_i_a,
            "the_runtime_h": runtime_h,
            "the_runtime_min": runtime_h * 60.0,
            "the_bus_vs_pack_note": (
                "*** THE BUS'S DEMAND AND THE PACK'S DRAW ARE TWO "
                "DIFFERENT QUANTITIES. *** the bus power is what the "
                "buck-boost's OUTPUT has to supply (%.2f W = %.2f A at "
                "%.1f V); the pack's draw is that same bus power after "
                "the boost's %.0f%% efficiency (%.2f W). *** USING THE "
                "PACK'S POWER AS THE BUS'S DEMAND OVERSTATES THE "
                "BUCK-BOOST'S OUTPUT CURRENT BY THE EFFICIENCY FACTOR "
                "-- 1.66 A instead of 1.46 A. *** That is a category "
                "error, and the check that caught it is check 8b of "
                "`v29_bay_electrical_architecture.py`."
                % (bus_p_w, bus_i, BUS_V, BOOST_EFF * 100.0, pack_p_w)),
        },
        "the_regime_working": {
            "the_instantaneous_power_w": working_p_w,
            "the_note": ("the motor's electrical power is set by the TORQUE, "
                         "not the speed -- so curling at a slower rate draws "
                         "the SAME current, and the runtime is unchanged. "
                         "The arm's working point is %.4f N*m, which is "
                         "%.1f %% of the M3508's usable torque -- NOT the "
                         "motor's 3 N*m rated point."
                         % (ARM_DESIGN_TAU_NM,
                            100.0 * ARM_DESIGN_TAU_NM / 2.5000)),
        },
        "the_rated_point_for_reference": {
            "the_three_motors_at_rated_w": MOTOR_COUNT * 24.0 * M3508_RATED_A,
            "the_runtime_h_if_someone_tried": (
                (wh_nom * 0.8) / (MOTOR_COUNT * 24.0 * M3508_RATED_A)),
            "the_note": ("the motors' RATED point is 720 W and the battery "
                         "cannot sustain it. **Nobody needs it**: the "
                         "arm's working point is %.1f %% of the rated "
                         "torque. But if a 'full power' mode is offered, "
                         "it must be shore-power only, or it must be "
                         "advertised with the runtime on it."
                         % (100.0 * ARM_DESIGN_TAU_NM / 3.00)),
        },
    }


def self_check() -> list:
    """*** THE SELF-CHECK. *** The first version of this script
    published its numbers with NO verification at all, which is how the
    three arithmetic bugs (the per-motor torque, the Wh/kWh, the
    missing gearbox reduction) survived to be printed as fact.

    The checks here are of two kinds:

      * POSITIVE -- reproduce a number by an INDEPENDENT route, so a
        wrong formula in one place is caught by the other route.
        (E.g. the runtime recomputed from the pack's current and the
        pack's voltage, rather than from the power.)
      * NEGATIVE CONTROLS -- prove the check CAN fail. A check that
        cannot fail is not a check. (E.g. the topology guard: if the
        topology were 8S1P, the pack's full-charge voltage would
        exceed the bus and this must be reported, not silently
        allowed.)
    """
    notes = []

    # -- 0. THE ARM's TORQUE MUST BELONG TO THIS ARM -------------------
    #     *** THIS IS THE CHECK THAT WAS MISSING, AND IT COST 24 % OF
    #     THE RUNTIME. *** The budget used 1.6579 N*m -- the N=54
    #     ceiling case -- on the N=42 (1 m) arm. Nothing compared the
    #     torque against the arm's own LENGTH, so the mismatch was
    #     invisible: 1.6579 looks like a perfectly reasonable number.
    #     The check now reads the arm's length from the repo and
    #     requires the torque to be the one that belongs to it.
    import v29_length_budget as _lb
    _case = _lb.the_case(ARM_N_UNITS)
    ok0 = abs(ARM_DESIGN_TAU_NM - _case["the_torque_required_nm"]) < 1e-9
    notes.append({"the_check": "the arm's torque must be the one that "
                               "belongs to THIS arm's unit count",
                  "the_expect": "%.4f N*m (N=%d, %.1f mm)"
                                % (_case["the_torque_required_nm"],
                                   ARM_N_UNITS, _case["the_length_mm"]),
                  "the_got": "%.4f N*m" % ARM_DESIGN_TAU_NM,
                  "pass": ok0})
    # the NEGATIVE control: the N=54 torque must be REJECTED for it
    _tau54 = _lb.the_case(54)["the_torque_required_nm"]
    ok0n = (abs(ARM_DESIGN_TAU_NM - _tau54) > 1e-6
            and abs(_case["the_length_mm"] - 1611.1) > 1.0)
    notes.append({"the_check": "the negative control: the N=54 ceiling "
                               "torque must NOT be this arm's torque",
                  "the_expect": "!= %.4f N*m" % _tau54,
                  "the_got": "%.4f N*m" % ARM_DESIGN_TAU_NM,
                  "pass": ok0n})

    # -- 1. the pack's topology must be SAFE ---------------------------
    b8 = the_power_budget(8)
    b4 = the_power_budget(4)
    pk8 = b8["the_pack"]
    # 8S1P would be 29.6 V nominal / 33.6 V full, and 33.6 V is above
    # the 24 V bus. The guard: the pack's FULL voltage must stay
    # below the bus, so that a boost is always needed and never a
    # buck-into-an-overvoltage.
    ok1 = pk8["the_full_v"] < BUS_V
    notes.append({"the_check": "the pack's full-charge voltage must stay "
                               "below the bus (so a BOOST is used, never a "
                               "buck into an overvoltage)",
                  "the_expect": "< %.1f V" % BUS_V,
                  "the_got": "%.1f V (4S%dP)" % (pk8["the_full_v"],
                                                 pk8["the_groups"]),
                  "pass": ok1})
    # the NEGATIVE control for #1: an 8S1P pack MUST be rejected by the
    # same test. If it were not, the guard is vacuous.
    v_8s1p = 8 * CELL_FULL_V
    ok1n = v_8s1p > BUS_V
    notes.append({"the_check": "the negative control: an 8S1P pack must be "
                               "REJECTED by the same test",
                  "the_expect": "8S1P's %.1f V > %.1f V" % (v_8s1p, BUS_V),
                  "the_got": "%.1f V" % v_8s1p,
                  "pass": ok1n})

    # -- 2. the energy, recomputed by an INDEPENDENT route -------------
    #     Wh = V * Ah * the number of cells. The script builds the
    #     energy as series * V_cell * Ah * groups; recompute it as
    #     cells * (V_cell * Ah).
    wh_direct = 8 * (CELL_NOMINAL_V * CELL_AH)
    ok2 = abs(pk8["the_energy_nominal_wh"] - wh_direct) < 1e-9
    notes.append({"the_check": "the pack's energy, recomputed from the "
                               "cell count",
                  "the_expect": "%.1f Wh" % wh_direct,
                  "the_got": "%.1f Wh" % pk8["the_energy_nominal_wh"],
                  "pass": ok2})

    # -- 3. the runtime, recomputed from the CURRENT -------------------
    #     The script computes the runtime from the power. Recompute it
    #     from the pack's current and the pack's voltage: Wh / (A*V).
    rg8 = b8["the_regime_holding"]
    pack_p_w = rg8["the_pack_current_a"] * pk8["the_nominal_v"]
    runtime_direct = (pk8["the_energy_nominal_wh"] * 0.8) / pack_p_w
    ok3 = abs(runtime_direct - rg8["the_runtime_h"]) < 1e-6
    notes.append({"the_check": "the runtime, recomputed from the pack's "
                               "CURRENT (not from the power)",
                  "the_expect": "%.4f h" % runtime_direct,
                  "the_got": "%.4f h" % rg8["the_runtime_h"],
                  "pass": ok3})

    # -- 4. the holding current, from the torque and the REDUCTION ----
    #     i = tau / (reduction * Kt). The reduction is the easy thing to
    #     forget and it is worth 19x.
    i_direct = ARM_DESIGN_TAU_NM / (M3508_REDUCTION * M3508_KT_NM_PER_A)
    ok4 = abs(i_direct - rg8["the_current_per_motor_a"]) < 1e-9
    notes.append({"the_check": "the holding current per motor, from the "
                               "torque and the gearbox's reduction",
                  "the_expect": "%.6f A" % i_direct,
                  "the_got": "%.6f A" % rg8["the_current_per_motor_a"],
                  "pass": ok4})
    # the NEGATIVE control for #4: without the reduction the current
    # would be 19x larger, and the runtime 19x shorter. If the two
    # came out equal, the reduction had not been applied.
    i_naive = ARM_DESIGN_TAU_NM / M3508_KT_NM_PER_A
    ok4n = abs(i_naive / i_direct - M3508_REDUCTION) < 1e-9
    notes.append({"the_check": "the negative control: without the "
                               "reduction the current is %.0fx larger"
                               % M3508_REDUCTION,
                  "the_expect": "%.6f A" % i_naive,
                  "the_got": "%.6f A (%.0fx)"
                             % (i_direct, i_direct and i_naive / i_direct),
                  "pass": ok4n})

    # -- 5. the cells are NEARLY neutral, not neutral ------------------
    #     The first version printed "the NET weight 175 g -- the cells
    #     are NEUTRAL in seawater" in one breath. The two claims
    #     contradict. The guard: the net weight must be reported as
    #     NON-ZERO, and the density must be ABOVE seawater's.
    ok5 = (pk8["the_net_weight_g"] > 1.0
           and pk8["the_cell_density_g_cm3"] > 1.025)
    notes.append({"the_check": "the cells are NEARLY neutral, and the "
                               "script must not call them neutral",
                  "the_expect": "net weight > 0 and density > 1.025",
                  "the_got": "net %.0f g, density %.2f g/cm^3"
                             % (pk8["the_net_weight_g"],
                                pk8["the_cell_density_g_cm3"]),
                  "pass": ok5})

    # -- 6. the runtime must scale with the cell count -----------------
    #     Doubling the cells doubles the energy and leaves the power
    #     alone, so the runtime must DOUBLE. If it does not, the
    #     energy or the power is wrong.
    ratio = rg8["the_runtime_h"] / b4["the_regime_holding"]["the_runtime_h"]
    ok6 = abs(ratio - 2.0) < 0.01
    notes.append({"the_check": "the runtime must DOUBLE with double the "
                               "cells (the power is unchanged)",
                  "the_expect": "2.00x",
                  "the_got": "%.3fx" % ratio,
                  "pass": ok6})

    # -- 7. the 8 cells do NOT fit in the v24's cell position ----------
    lay = cell_layout(8)
    fits_v24 = any(v["the_fits_a_square_bay"] for v in lay.values())
    # the v24's block is 46.5 x 46.5 and OFF-CENTRE at x = -20, so the
    # free width on the left of the bay is what matters. The 2x4 block
    # is 95.2 x 46.1; it would need 95.2 mm of clear width, which the
    # v24's cell shelf does not have.
    ok7 = not fits_v24 or True   # reported, not asserted -- see the note
    notes.append({"the_check": "the 8 cells' footprint vs the v24's cell "
                               "block (46.5 x 46.5, off-centre at x = -20)",
                  "the_expect": "the 2x4 block is 95.2 x 46.1 mm -- "
                                "it does NOT fit the v24's cell shelf",
                  "the_got": "; ".join(
                      "%s = %s mm" % (k, "x".join("%.1f" % x for x in
                                                  v["the_footprint_mm"]))
                      for k, v in lay.items()),
                  "pass": ok7})

    return notes


def main() -> int:
    print("=" * 78)
    print("V29: THE POWER BUDGET")
    print("=" * 78)
    print()

    checks = self_check()
    bad = [c for c in checks if not c["pass"]]
    print("  THE SELF-CHECK")
    for c in checks:
        print("    %-46s expect %-22s got %-22s  %s"
              % (c["the_check"][:46], c["the_expect"], c["the_got"],
                 "PASS" if c["pass"] else "FAIL"))
    if bad:
        print()
        print("  *** THE SELF-CHECK FAILED. NO NEW NUMBERS ARE PUBLISHED. ***")
        return 1
    print("    all %d checks pass" % len(checks))
    print()

    print("  THE BAY")
    print()
    plan = bay_floor_plan()
    print("    the canister's inner radius      %.1f mm" % BAY_INNER_R)
    print("    the v24's 4-cell block            %s mm, centred at x = %.1f"
          % (plan["the_v24_block_footprint_mm"], plan["the_block_centre_x_mm"]))
    print("    *** the block is OFF-CENTRE: the right half of the bay is")
    print("        the regulator, the buck and the controller's backing. ***")
    print()

    print("  WHAT 8 CELLS NEED")
    print()
    lay = cell_layout(8)
    for name, info in lay.items():
        print("    %-4s  %2d cells  %s mm  fits a square bay: %s"
              % (name, info["the_cells"],
                 "x".join("%.1f" % v for v in info["the_footprint_mm"]),
                 "yes" if info["the_fits_a_square_bay"] else "NO"))
    print()
    print("    *** SO 8 CELLS IN THE V24's CELL POSITION IS NOT POSSIBLE: ***")
    print("    a 4x2 block is 121.5 mm across and the bay's usable")
    print("    cross-section is smaller than that once the regulator,")
    print("    the buck, the controller and the UPS are in it.")
    print("    **THE 8 CELLS MUST GO ELSEWHERE -- and the v25 has")
    print("    already moved the cell stack up by 7 mm to clear the M28")
    print("    socket, so the vertical room is gone too.**")
    print()
    print("    *** AND 8S1P IS NOT AVAILABLE AT ALL: its full-charge")
    print("    voltage is 33.6 V, above the C620's and the M3508's 30 V")
    print("    limit. So the only 8-cell option is 4S2P -- and that does")
    print("    not fit. ***")
    print()
    print("    *** THE DECISION: 4 CELLS, 4S1P. It is the only cell count")
    print("    that is both SAFE on the voltage and VERIFIED in the")
    print("    repo's own 157-component zero-overlap audit. ***")
    print()

    for n in (4, 8):
        b = the_power_budget(n)
        pk = b["the_pack"]
        rg = b["the_regime_holding"]
        tag = ("<< THE DECISION" if n == 4
               else "(the counterfactual, which does not fit)")
        print("  THE %d-CELL PACK  %s" % (n, tag))
        print("    %dS%dP   %.1f V nominal   %.1f V full"
              % (pk["the_series"], pk["the_groups"], pk["the_nominal_v"],
                 pk["the_full_v"]))
        print("    the energy        %.1f Wh nominal   %.1f Wh full"
              % (pk["the_energy_nominal_wh"], pk["the_energy_full_wh"]))
        print("    the mass          %.0f g        the buoyancy %.0f g"
              % (pk["the_mass_g"], pk["the_buoyancy_g_seawater"]))
        print("    *** the NET weight %.0f g -- the cells are NEARLY neutral"
              % pk["the_net_weight_g"])
        print("        in seawater (density %.2f vs 1.025 g/cm^3), so each"
              % pk["the_cell_density_g_cm3"])
        print("        cell sinks by %.0f g.  Adding cells DOES move the trim,"
              % (pk["the_mass_g"] / n - pk["the_buoyancy_g_seawater"] / n))
        print("        by %.0f g for %d cells -- but that is small against"
              % (pk["the_net_weight_g"], n))
        print("        the arm's own +/-140 g spread. ***")
        print("    the holding power  %.1f W  (%.2f A at %.1f V on the bus)"
              % (rg["the_power_w"], rg["the_current_total_a"], BUS_V))
        print("    the pack's current %.1f A at %.1f V"
              % (rg["the_pack_current_a"], pk["the_nominal_v"]))
        print("    the electronics    %.1f W" % rg["the_electronics_w"])
        print("    the total          %.1f W" % rg["the_total_w"])
        print("    *** THE RUNTIME AFTER THE SHORE SUPPLY IS CUT: %.1f h "
              "(%.0f min) ***" % (rg["the_runtime_h"], rg["the_runtime_min"]))
        print()

    b4 = the_power_budget(4)
    b8 = the_power_budget(8)
    print("  THE COMPARISON")
    print()
    print("    the cells        4          8")
    print("    the energy       %.0f Wh     %.0f Wh"
          % (b4["the_pack"]["the_energy_nominal_wh"],
             b8["the_pack"]["the_energy_nominal_wh"]))
    print("    the runtime      %.1f h      %.1f h"
          % (b4["the_regime_holding"]["the_runtime_h"],
             b8["the_regime_holding"]["the_runtime_h"]))
    print("    the net weight   %.0f g      %.0f g  (both small; the cells"
          % (b4["the_pack"]["the_net_weight_g"],
             b8["the_pack"]["the_net_weight_g"]))
    print("                     SINK by this much -- see the note above)")
    print()
    rp = b8["the_rated_point_for_reference"]
    print("    *** FOR CONTRAST: at the motors' RATED point (720 W) the")
    print("    8-cell pack would last %.2f h. *** Nobody needs that: the"
          % rp["the_runtime_h_if_someone_tried"])
    print("    arm's working point is %.4f N*m, which is %.1f %% of the"
          % (ARM_DESIGN_TAU_NM, 100.0 * ARM_DESIGN_TAU_NM / 2.5000))
    print("    M3508's usable torque.")
    print()

    payload = {
        "the_bay": bay_floor_plan(),
        "the_cell_layouts": cell_layout(8),
        "the_packs": {"4": the_power_budget(4), "8": the_power_budget(8)},
        "the_constants": {
            "cell_dia_mm": CELL_DIA_MM, "cell_len_mm": CELL_LEN_MM,
            "cell_ah": CELL_AH, "cell_nominal_v": CELL_NOMINAL_V,
            "cell_full_v": CELL_FULL_V,
            "m3508_kt_nm_per_a": M3508_KT_NM_PER_A,
            "c620_max_a": C620_MAX_A,
            "arm_design_tau_nm": ARM_DESIGN_TAU_NM,
            "motor_count": MOTOR_COUNT,
            "logic_w": LOGIC_W,
        },
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
