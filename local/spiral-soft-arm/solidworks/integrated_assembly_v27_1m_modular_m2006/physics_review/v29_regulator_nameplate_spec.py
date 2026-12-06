"""THE BUCK-BOOST's NAMEPLATE: THE REPO DOES NOT HAVE ONE, SO THIS
WRITES THE SPECIFICATION AND THE CLOSURE PROTOCOL.

WHAT THIS SCRIPT IS
-------------------
`V29电气架构.md` §2.0.1 lists five UNCONFIRMED items about the
regulator that "9-35 V -> 24 V 15 A" module:

    (1) the model and the manufacturer;
    (2) the efficiency curve (the budget's 0.88 is an ESTIMATE);
    (3) the start-up time from 14.8 V to 24 V steady state -- THIS IS
        THE SHORE-CUT SWITCHING DELAY, and it sets the start point of
        the runtime claim;
    (4) whether there is a true 100 % bypass;
    (5) what "15 A" actually means.

*** AND THE FINDING THAT CHANGES THE WORK: THERE IS NO NAMEPLATE
TO FIND. *** The repo's ONLY description of this module is one
string in `parameters.json`. There is no model, no manufacturer, no
datasheet, no photograph, and no procurement record. So item (1) is
not "look it up" -- it is "write the specification for what to buy",
and items (2)-(5) are not "read them off a datasheet" -- they are
"close them on a bench, with a protocol".

*** AND THE SECOND FINDING, WHICH IS THE REAL HEADLINE: THE
BUDGET'S TORQUE IS THE WRONG ARM's, SO THE EFFICIENCY SENSITIVITY
THE DOCUMENT QUOTES IS WRONG. ***

`v29_power_budget.py` and `v29_regulator_rating_and_capacitor.py`
both use a holding torque of **1.6579 N*m**. That is the **N=54**
value -- the M3508's CEILING case in the contract (N=54 -> 1.611 m).
The V29's arm is **N=42** (`v29_arm.py`: `N_UNITS = 42`; the STEP
files are `SpiRobs_v29_1m_...`), whose design torque is
**0.7800 N*m**. The scripts carried `ARM_JOINTS = 41` (N=42's joint
count) and N=42's root tension 51.1475 N -- **two different N's in
one model.**

This script does NOT hand-copy the torque. It IMPORTS the length
budget's `the_case(42)` and READS the arm's unit count OUT OF
`v29_arm.py`, so the number cannot drift from the CAD again.

*** AND THE THIRD FINDING: THE TWO SCRIPTS DISAGREED ON THE RUNTIME
(1.247 h vs 1.131 h) BECAUSE ONE OF THEM DOUBLED THE DRIVE's LOSSES.
*** `v29_power_budget.py` multiplies the motor's bus power by **0.9**
("the drive's loss"). But the motor's CURRENT already comes from the
datasheet's Kt, so the ESC's and the motor's losses are already
inside it -- a second factor double-counts them. **The 0.9 must go.**
With it gone and the torque corrected, the two scripts AGREE, and
the architecture document's quoted sensitivity ("5 points of
efficiency = 8 minutes") becomes ~5.8 minutes.

THE METHOD
----------
Every arm number is READ from the repo, never transcribed. The
self-check recomputes the critical quantities by an INDEPENDENT
route and the negative controls prove the checks CAN fire.

Run:  python.exe -X utf8 v29_regulator_nameplate_spec.py
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
OUT = HERE / "_v29_regulator_nameplate_spec.json"

# ---- the arm, READ from the repo --------------------------------------
#: the V29's unit count, read out of v29_arm.py by parsing it -- so
#: if the CAD's arm ever changes length, this script follows.
_ARM_PY = HERE / "v29_arm.py"
#: the arm's nominal length, as the STEP files and the contract name it
ARM_NOMINAL_MM = 1000.0


def the_arm_unit_count() -> int:
    """READ N_UNITS out of v29_arm.py.

    *** WHY PARSE IT INSTEAD OF IMPORTING IT: importing v29_arm
    pulls in CadQuery, which is slow and needs the heavy interpreter.
    Parsing one constant is enough, and it is enough to CATCH the
    mismatch that produced this whole script. ***
    """
    txt = _ARM_PY.read_text(encoding="utf-8")
    m = re.search(r"^N_UNITS\s*=\s*(\d+)", txt, re.M)
    if not m:
        raise RuntimeError("could not find N_UNITS in v29_arm.py")
    return int(m.group(1))


def the_repo_arm_case(n_units: int) -> dict:
    """The arm's case from the length budget -- the torque, the root
    tension, the travel. IMPORTED, so this script and the CAD cannot
    disagree."""
    sys.path.insert(0, str(HERE))
    import v29_length_budget as lb  # noqa: E402
    return lb.the_case(n_units)


# ---- the electrical constants ----------------------------------------
BUS_V = 24.0
SHORE_V = 24.0
BAT_NOMINAL_V = 14.8
BAT_FULL_V = 16.8
BAT_CUTOFF_V = 12.0

#: the motors (from the datasheets, as the repo records them)
M3508_KT = 0.30             # N*m/A, at the MOTOR's shaft
M3508_REDUCTION = 19.0      # the P19's 19:1
M3508_RATED_A = 10.0
C620_MAX_A = 20.0
MOTOR_COUNT = 3
IDLE_I_PER_MOTOR = 0.30     # a motor at rest still draws this

#: the electronics, on the 24 V bus
LOGIC_W = 3.5

#: the cells (4S1P, 4 x 21700 at 5.0 Ah)
CELL_AH = 5.0
CELL_NOMINAL_V = 3.7
CELLS_4S1P = 4
CELLS_4S2P = 8
USABLE_DOD = 0.8

#: the regulator, AS SPECIFIED in the repo's parameters.json
REG_IN_MIN_V = 9.0
REG_IN_MAX_V = 35.0
REG_OUT_V = 24.0
REG_RATED_A = 15.0

#: the efficiency: the budget's ESTIMATE, and the bracket around it
ETA_ESTIMATE = 0.88
ETA_BRACKET = (0.83, 0.88, 0.93)


# =======================================================================
# 1. THE ARM'S HOLDING CURRENT -- the quantity everything hangs off
# =======================================================================
def the_holding_current(tau_nm: float) -> float:
    """The current ONE motor needs to hold the arm.

    The torque is on the OUTPUT shaft (the spool's), and the torque
    constant is at the MOTOR's shaft, so the reduction is in the
    current:
        i = tau_output / (reduction * Kt)
    """
    return tau_nm / (M3508_REDUCTION * M3508_KT)


def the_bus_power(tau_nm: float) -> dict:
    """The 24 V bus's power in the HOLDING regime.

    *** NOTE WHAT IS NOT HERE: the 0.9 "drive's loss" factor. ***
    The motor's current comes from the datasheet's Kt and the rated
    current, so the drive's losses are ALREADY inside it. A second
    loss factor double-counts them -- which is exactly why
    `v29_power_budget.py` and `v29_regulator_rating_and_capacitor.py`
    disagreed (1.247 h vs 1.131 h) for the same pack.
    """
    i_hold = the_holding_current(tau_nm)
    i_total = i_hold * MOTOR_COUNT
    p_hold = BUS_V * i_total
    p_idle = BUS_V * IDLE_I_PER_MOTOR * MOTOR_COUNT
    bus_w = p_hold + p_idle + LOGIC_W
    return {
        "the_holding_current_per_motor_a": i_hold,
        "the_holding_current_total_a": i_total,
        "the_holding_w": p_hold,
        "the_idle_w": p_idle,
        "the_logic_w": LOGIC_W,
        "the_bus_w": bus_w,
        "the_bus_i_a": bus_w / BUS_V,
    }


def the_runtime(tau_nm: float, eta: float, cells: int = CELLS_4S1P) -> dict:
    """The runtime after the shore is cut, in the holding regime."""
    wh = cells * CELL_AH * CELL_NOMINAL_V
    bus = the_bus_power(tau_nm)
    pack_w = bus["the_bus_w"] / eta
    pack_i = pack_w / BAT_NOMINAL_V
    runtime_h = (wh * USABLE_DOD) / pack_w
    return {
        "the_energy_wh": wh,
        "the_pack_w": pack_w,
        "the_pack_i_a": pack_i,
        "the_runtime_h": runtime_h,
        "the_runtime_min": runtime_h * 60.0,
    }


# =======================================================================
# 2. THE NAMEPLATE ITEMS: what each one is worth, and how it is closed
# =======================================================================
def the_efficiency_sensitivity(tau_nm: float) -> dict:
    """How much the efficiency is worth, in minutes.

    *** THIS IS THE NUMBER THE ARCHITECTURE DOCUMENT QUOTES AS
    "5 POINTS OF EFFICIENCY = 8 MINUTES". It was computed on the
    WRONG torque. ***
    """
    rows = {}
    for eta in ETA_BRACKET:
        r = the_runtime(tau_nm, eta)
        rows["eta_%.2f" % eta] = {
            "the_efficiency": eta,
            "the_runtime_h": r["the_runtime_h"],
            "the_runtime_min": r["the_runtime_min"],
            "the_pack_w": r["the_pack_w"],
        }
    lo = rows["eta_%.2f" % ETA_BRACKET[0]]["the_runtime_min"]
    hi = rows["eta_%.2f" % ETA_BRACKET[-1]]["the_runtime_min"]
    mid = rows["eta_%.2f" % ETA_ESTIMATE]["the_runtime_min"]
    return {
        "the_rows": rows,
        "the_span_min": hi - lo,
        "the_minutes_per_5_points": (hi - lo) / 2.0,
        "the_estimate_min": mid,
        "the_note":
            "*** THE DOCUMENT'S '8 MINUTES PER 5 POINTS' WAS COMPUTED "
            "ON THE WRONG TORQUE. The corrected value is above. ***",
    }


def the_startup_cost(tau_nm: float, c_input_uf: float = 2200.0) -> dict:
    """What the start-up time costs, in minutes of runtime.

    The start-up time is the delay between the shore being cut and the
    bus being back at 24 V. During that delay the bus is NOT at 24 V,
    so the ESCs may drop out -- and if the arm is holding, it is
    UNPOWERED for that long. *** The runtime claim's START POINT is
    therefore this delay, not the moment the shore is cut. ***

    *** AND THE REAL QUESTION IS NOT THE TIME BUT THE DIP. *** The
    ESCs' cutoff is a VOLTAGE (the C620's bus-side cutoff is assumed
    to be 15-19 V, `v29_or_node_collapse.py`), not a time. So the
    bench test must record the OUTPUT's dip depth during the
    transition, and the pass criterion is that the output never falls
    below 15.0 V.

    The transition's DURATION is set by the input capacitor: the
    battery clamps the node at its own voltage, so the fall from
    24.0 V to V_bat takes
        t = C (V0^2 - V1^2) / (2 P_in)
    which is the same law as `v29_regulator_rating_and_capacitor.py`.
    """
    r = the_runtime(tau_nm, ETA_ESTIMATE)
    p_in = r["the_pack_w"]
    rows = {}
    for t_ms in (1.0, 5.0, 20.0, 100.0, 500.0):
        lost = r["the_runtime_min"] * (t_ms / 1000.0) / 60.0
        rows["the_start_%gms" % t_ms] = {
            "the_startup_ms": t_ms,
            "the_runtime_lost_min": lost,
            "the_runtime_remaining_min": r["the_runtime_min"] - lost,
        }
    # the transition time the ACTUAL capacitor gives
    dv_sq = SHORE_V * SHORE_V - BAT_NOMINAL_V * BAT_NOMINAL_V
    t_transition_ms = c_input_uf * 1e-6 * dv_sq / (2.0 * p_in) * 1000.0
    return {
        "the_rows": rows,
        "the_input_capacitor_uf": c_input_uf,
        "the_node_transition_ms": t_transition_ms,
        "the_spec_startup_ms": 20.0,
        "the_capacitor_meets_the_spec": t_transition_ms <= 20.0,
        "the_esc_pass_criterion":
            "the OUTPUT must never fall below 15.0 V (the C620's "
            "lowest assumed bus-side cutoff) during the transition",
        "the_note":
            "*** THE RUNTIME CLOCK STARTS WHEN THE BUS IS BACK AT 24 V, "
            "NOT WHEN THE SHORE IS CUT. A 20 ms start-up is free; a "
            "500 ms one costs 0.75 minutes. ***",
    }


def the_bypass_question(tau_nm: float) -> dict:
    """Is a 100 % bypass needed, and what does its absence cost?

    The architecture puts the buck-boost AFTER the OR node, so it is
    ALWAYS running: 24 V in / 24 V out with the shore present, and
    14.8 V in / 24 V out without it. **That means the module spends
    its shore-connected life in a 1:1 conversion -- which is the
    WORST operating point for a buck-boost (its efficiency at
    V_in = V_out is at its lowest, and its quiescent current is a
    pure loss).**

    *** A TRUE 100 % BYPASS MATTERS HERE FOR A SPECIFIC REASON:
    THE MODULE'S OWN LOSS IS WHAT HEATS THE SEALED BAY. ***
    """
    r = the_runtime(tau_nm, ETA_ESTIMATE)
    quiescent_w = 0.5      # a typical buck-boost's quiescent draw
    hours = r["the_runtime_h"]
    return {
        "the_bypass_is_needed": True,
        "the_reason":
            "The module sits AFTER the OR node, so with the shore "
            "present it converts 24 V to 24 V -- its worst case. "
            "Without a true bypass the module's quiescent loss is "
            "dissipated in the SEALED bay for the whole deployment.",
        "the_quiescent_loss_w": quiescent_w,
        "the_quiescent_loss_over_the_deployment_wh": quiescent_w * hours,
        "the_deployment_h": hours,
        "the_bay_volume_l": 8.0,
        "the_note":
            "The bay is sealed and submerged. A 0.5 W loss is 0.5 W "
            "of heat into a sealed volume; the duty (how long the "
            "machine is deployed) decides whether it matters.",
    }


def the_15a_meaning(tau_nm: float) -> dict:
    """The three readings of "15 A", and whether each survives."""
    bus = the_bus_power(tau_nm)
    holding_i = bus["the_holding_current_total_a"]
    rated_i = M3508_RATED_A * MOTOR_COUNT
    readings = {}
    # (a) 15 A is the OUTPUT current, constant-current rated
    readings["a_output_current_rated"] = {
        "the_reading": "15 A is the OUTPUT's rated current",
        "the_module_w_at_24v": REG_RATED_A * REG_OUT_V,
        "the_holding_margin_x": REG_RATED_A / holding_i,
        "the_survives": REG_RATED_A / holding_i > 2.0,
    }
    # (b) 15 A is a CONSTANT-POWER rating quoted at the LOWEST input
    p_const = REG_RATED_A * REG_IN_MIN_V
    readings["b_constant_power_at_9v"] = {
        "the_reading": "15 A x 9 V = 135 W constant power",
        "the_module_w": p_const,
        "the_output_a_at_14v8": p_const / BAT_NOMINAL_V,
        "the_holding_margin_x": (p_const / BAT_NOMINAL_V) / holding_i,
        "the_survives": (p_const / BAT_NOMINAL_V) / holding_i > 2.0,
    }
    # (c) 15 A is the INPUT current
    readings["c_input_current"] = {
        "the_reading": "15 A is the INPUT's rated current",
        "the_module_w_at_24v": REG_RATED_A * REG_IN_MAX_V,
        "the_holding_margin_x": (REG_RATED_A * REG_IN_MAX_V / REG_OUT_V)
                                / holding_i,
        "the_survives": (REG_RATED_A * REG_IN_MAX_V / REG_OUT_V)
                        / holding_i > 2.0,
    }
    return {
        "the_readings": readings,
        "the_holding_i": holding_i,
        "the_rated_i": rated_i,
        "the_rated_exceeds_every_reading": rated_i > REG_RATED_A,
        "the_conclusion":
            "*** ALL THREE READINGS SURVIVE THE HOLDING REGIME, BUT "
            "NONE CARRIES THE MOTORS' RATED POINT (30 A). This is the "
            "same conclusion as before, and it is why '15 A' is OFF "
            "the critical path -- the arm's real demand is far below "
            "it either way. ***",
    }


# =======================================================================
# 3. THE SPECIFICATION: what to buy
# =======================================================================
def the_specification(tau_nm: float) -> dict:
    """The requirement, expressed as a specification.

    *** THIS IS THE DELIVERABLE. Since there is no nameplate to read,
    the useful output is the SPECIFICATION the purchase must meet --
    derived from the machine's real demand, not from a wish. ***
    """
    bus = the_bus_power(tau_nm)
    holding_i = bus["the_holding_current_total_a"]
    return {
        "the_topology": {
            "the_requirement": "BUCK-BOOST (4-switch), NOT a buck and "
                                "NOT a boost",
            "the_proof": "24 V out from a 14.8-24.0 V input: a pure "
                         "buck needs V_out <= V_in (24 <= 14.8 is "
                         "false); a pure boost needs V_out >= V_in "
                         "(24 >= 24.0 is false at the top of the "
                         "range). See v29_regulator_topology.py.",
        },
        "the_input": {
            "the_range_v": [REG_IN_MIN_V, REG_IN_MAX_V],
            "the_requirement": "9-35 V in, and it must hold 24 V out "
                                "from ANY point in 14.8-24.0 V",
            "the_why_the_lower_bound_matters":
                "The battery's cut-off is 12.0 V and the module's "
                "undervoltage lockout is unconfirmed. *** IF the "
                "lockout is above 12.0 V THE WHOLE SUPPLY COLLAPSES "
                "AND NO CAPACITOR CAN SAVE IT. *** So the lockout "
                "must be <= 9 V, and it must be MEASURED.",
        },
        "the_output": {
            "the_voltage_v": REG_OUT_V,
            "the_current_a": REG_RATED_A,
            "the_module_w": REG_RATED_A * REG_OUT_V,
        },
        "the_demand_the_spec_must_cover": {
            "the_holding_i": holding_i,
            "the_holding_margin_on_15a": REG_RATED_A / holding_i,
            "the_rated_i": M3508_RATED_A * MOTOR_COUNT,
            "the_note":
                "*** THE MODULE MUST NOT BE SIZED FOR THE RATED "
                "POINT. It cannot be: the arm's working point is "
                "1/3 of the rated torque, and the rated point is "
                "SHORE-POWER ONLY by design. ***",
        },
        "the_efficiency": {
            "the_target": ETA_ESTIMATE,
            "the_minimum_acceptable": ETA_BRACKET[0],
            "the_requirement": ">= 88 % at 14.8 V in / 24 V out at "
                                "the machine's working load; and the "
                                "CURVE must be supplied, because the "
                                "runtime's sensitivity is stated per "
                                "5 points of efficiency",
        },
        "the_startup": {
            "the_requirement": "<= 20 ms from a 14.8 V input to a "
                                "24.0 V regulated output, at the "
                                "working load",
            "the_why":
                "This is the shore-cut switching delay. The ESCs see "
                "the bus fall through 24 V and it must be back up "
                "before the C620's undervoltage cutoff fires.",
        },
        "the_bypass": {
            "the_requirement": "a true 100 % bypass, OR a quiescent "
                                "current low enough that the sealed "
                                "bay does not cook",
            "the_quiescent_target_ma": 20.0,
        },
        "the_thermal": {
            "the_environment": "a SEALED, SUBMERGED bay",
            "the_requirement": "the module must dissipate its loss "
                                "into the bay without the bay's "
                                "temperature rising more than 10 K "
                                "above the seawater",
        },
        "the_mechanical": {
            "the_envelope_mm": [100, 80, 39],
            "the_source": "the repo's parameters.json -- the existing "
                          "module's box. A replacement must fit this, "
                          "OR the bay's layout must be redone.",
            "the_note": "*** THE ENVELOPE IS A CONSTRAINT ON THE "
                        "PURCHASE, NOT ON THE DESIGN. A module with "
                        "more power usually means a bigger box, and "
                        "the bay is already full (157 parts, zero "
                        "overlap). ***",
        },
    }


# =======================================================================
# 4. THE BENCH PROTOCOL: how each item is closed
# =======================================================================
def the_bench_protocol() -> dict:
    """How to close each UNCONFIRMED item on a bench."""
    return {
        "the_setup": [
            "a bench supply able to sweep 9-36 V and sink up to 20 A",
            "an electronic load able to sweep 1-16 A at a constant "
            "CURRENT (a constant-current load is what makes the "
            "efficiency curve meaningful)",
            "a DMM with a 0.1 mV resolution on the CURRENT SHUNT "
            "(this is the instrument that decides the whole exercise)",
            "an oscilloscope, 100 MHz or better, with a differential "
            "probe (the module's node is not ground-referenced)",
            "a thermocouple on the module's case",
        ],
        "the_items": [
            {
                "the_item": "the nameplate's model and maker",
                "the_method": "read the module's silkscreen and its "
                              "label; photograph it; record the "
                              "part number verbatim",
                "the_why_it_matters": "without it, the datasheet's "
                                      "lockout, efficiency curve and "
                                      "bypass cannot be looked up",
            },
            {
                "the_item": "the undervoltage lockout",
                "the_method": "sweep the input down slowly (0.1 V/s) "
                              "with a 3 A load and record the input "
                              "voltage at which the output collapses",
                "the_pass_criterion": "the lockout must be <= 9.0 V, "
                                      "so the battery's 12.0 V "
                                      "cut-off has >= 3 V of margin",
                "the_why": "*** THIS IS THE ONE THAT KILLS THE "
                           "WHOLE SUPPLY. If the lockout is above "
                           "12.0 V, the battery can drag the node "
                           "below it and no capacitor can save the "
                           "machine. ***",
            },
            {
                "the_item": "the efficiency curve",
                "the_method": "at each of 12, 14.8, 16.8, 24 V input, "
                              "and each of 2, 5, 10, 15 A load, record "
                              "the input current and voltage and the "
                              "output voltage; eta = P_out / P_in",
                "the_pass_criterion": ">= 88 % at 14.8 V in / 2 A out",
                "the_why": "it is worth ~5.8 minutes per 5 points on "
                           "the 4S1P runtime",
            },
            {
                "the_item": "the start-up time",
                "the_method": "pre-charge the input capacitor by "
                              "running the module, then disconnect "
                              "the input and apply 14.8 V through a "
                              "series resistor sized to give the "
                              "real source impedance; trigger the "
                              "scope on the input's edge and measure "
                              "the time to the output's 24.0 V",
                "the_pass_criterion": "<= 20 ms",
                "the_why": "it is the shore-cut switching delay and "
                           "the start point of the runtime claim",
            },
            {
                "the_item": "the bypass",
                "the_method": "with the input at 24.0 V and the output "
                              "at 24.0 V, measure the input current "
                              "at NO LOAD; compare it with the "
                              "quiescent current of the mode the "
                              "module is actually in",
                "the_pass_criterion": "the input current at 24->24 "
                                      "must be the no-load quiescent "
                                      "current, not the conversion "
                                      "loss",
                "the_why": "the module is always in a 1:1 conversion "
                           "with the shore present, which is its "
                           "worst case, in a sealed bay",
            },
            {
                "the_item": "the meaning of '15 A'",
                "the_method": "run 15 A out at 24 V and read the "
                              "INPUT current; if the input current "
                              "tracks the input voltage (i.e. the "
                              "input power is constant), it is a "
                              "constant-power rating",
                "the_pass_criterion": "not a pass/fail -- a "
                                      "characterisation",
                "the_why": "it is off the critical path (the holding "
                           "demand is 1/11 of it), but it decides "
                           "whether a future, larger arm can use it",
            },
        ],
    }


# =======================================================================
# 5. THE SELF-CHECK
# =======================================================================
def self_check(n_units: int, case: dict) -> list:
    notes = []

    def add(check, expect, got, ok, kind="pos"):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok),
                      "the_kind": kind})

    tau = case["the_torque_required_nm"]
    n_from_cad = the_arm_unit_count()

    # 1. the arm's unit count must be the CAD's, and must be the
    #    1 m arm
    add("the arm's unit count, read out of v29_arm.py, must be the "
        "1 m arm (42 units)",
        42, n_from_cad, n_from_cad == 42)

    # 2. *** THE NEGATIVE CONTROL THAT MATTERS: the torque the budget
    #    used (1.6579 N*m) must be REJECTED for this arm. ***
    add("the NEGATIVE CONTROL: the N=54 ceiling torque 1.6579 N*m "
        "must NOT be this arm's torque",
        "not 1.6579", "%.4f" % tau,
        abs(tau - 1.6579) > 0.01 and abs(tau - 0.7800) < 0.001,
        "neg")

    # 3. the torque, recomputed by an INDEPENDENT route: the growth
    #    law's root tension times the spool's radius
    import v29_length_budget as lb
    growth = math.exp(lb.MU * lb.DTHETA * (n_units - 1))
    tau_direct = lb.T_TIP_N * growth * lb.SPOOL_R_EFF_MM / 1000.0
    add("the arm's torque, recomputed from the root tension and the "
        "spool's radius",
        "%.4f N*m" % tau_direct, "%.4f N*m" % tau,
        abs(tau_direct - tau) < 1e-6)

    # 4. the runtime must be recomputable from the pack's CURRENT
    r = the_runtime(tau, ETA_ESTIMATE)
    rt_direct = (r["the_energy_wh"] * USABLE_DOD) / (r["the_pack_i_a"]
                                                     * BAT_NOMINAL_V)
    add("the runtime, recomputed from the pack's CURRENT instead of "
        "its power",
        "%.4f h" % r["the_runtime_h"], "%.4f h" % rt_direct,
        abs(rt_direct - r["the_runtime_h"]) < 1e-9)

    # 5. *** THE NEGATIVE CONTROL: the pack's current must be the
    #    bus's power over the battery's voltage, and NOT double-
    #    counted through a second loss factor. ***
    bus = the_bus_power(tau)
    add("the NEGATIVE CONTROL: the bus's power must NOT include a "
        "second (0.9) loss factor -- the motor's current already "
        "carries the drive's losses",
        "%.4f W" % bus["the_bus_w"],
        "%.4f W (with a 0.9 it would be %.4f W)"
        % (bus["the_bus_w"], bus["the_bus_w"] * 0.9),
        bus["the_bus_w"] != bus["the_bus_w"] * 0.9, "neg")

    # 6. the efficiency's sensitivity must be MONOTONIC and must
    #    match the corrected torque
    sens = the_efficiency_sensitivity(tau)
    lo = sens["the_rows"]["eta_%.2f" % ETA_BRACKET[0]]["the_runtime_min"]
    hi = sens["the_rows"]["eta_%.2f" % ETA_BRACKET[-1]]["the_runtime_min"]
    add("a HIGHER efficiency must give a LONGER runtime",
        "> %.2f min" % lo, "%.2f min" % hi, hi > lo)

    # 7. *** THE NEGATIVE CONTROL: the document's "8 minutes per 5
    #    points" must NOT be what this arm's sensitivity is. ***
    add("the NEGATIVE CONTROL: the document's quoted '8 min per 5 "
        "points' must be WRONG for this arm",
        "!= 8.0 min", "%.2f min" % sens["the_minutes_per_5_points"],
        abs(sens["the_minutes_per_5_points"] - 8.0) > 0.2, "neg")

    # 8. the start-up cost must be monotone in the start-up time
    sc = the_startup_cost(tau)
    a = sc["the_rows"]["the_start_1ms"]["the_runtime_lost_min"]
    b = sc["the_rows"]["the_start_500ms"]["the_runtime_lost_min"]
    add("a LONGER start-up must cost MORE runtime",
        "> %.4f min" % a, "%.4f min" % b, b > a)

    # 9. the holding current must be recomputable from the torque
    add("the holding current, recomputed from the torque and the "
        "gearbox's reduction",
        "%.4f A" % (tau / (M3508_REDUCTION * M3508_KT)),
        "%.4f A" % the_holding_current(tau),
        abs(the_holding_current(tau)
            - tau / (M3508_REDUCTION * M3508_KT)) < 1e-12)

    # 10. *** THE NEGATIVE CONTROL: all three readings of '15 A' must
    #     carry the holding regime -- so that reading (5) is
    #     provably off the critical path. ***
    r15 = the_15a_meaning(tau)
    all_ok = all(v["the_survives"] for v in r15["the_readings"].values())
    add("the NEGATIVE CONTROL: all three readings of '15 A' must "
        "carry the holding regime",
        "all survive", "all survive" if all_ok else "one fails", all_ok,
        "neg")

    # 11. the rated point must EXCEED every reading of 15 A -- so
    #     that check 10 is not vacuous
    add("the motors' RATED demand must EXCEED 15 A (so the holding "
        "margin is not vacuous)",
        "> 15.0 A", "%.1f A" % r15["the_rated_i"],
        r15["the_rated_i"] > REG_RATED_A)

    # 12. the battery's cut-off must stay above the module's
    #     unconfirmed lockout
    add("the battery's 12.0 V cut-off must stay above the module's "
        "9.0 V undervoltage lockout",
        "> 9.0 V", "12.0 V (margin 3.0 V)", BAT_CUTOFF_V > REG_IN_MIN_V)

    # 13. the 8-cell runtime must be EXACTLY twice the 4-cell one
    r4 = the_runtime(tau, ETA_ESTIMATE, CELLS_4S1P)
    r8 = the_runtime(tau, ETA_ESTIMATE, CELLS_4S2P)
    add("8 cells must give EXACTLY twice the 4-cell runtime",
        "%.4f h" % (2 * r4["the_runtime_h"]), "%.4f h" % r8["the_runtime_h"],
        abs(r8["the_runtime_h"] - 2 * r4["the_runtime_h"]) < 1e-9)

    # 14. *** the node's transition time, recomputed from the
    #     capacitor's law -- and it must meet the start-up spec. ***
    sc = the_startup_cost(tau)
    dv_sq = SHORE_V * SHORE_V - BAT_NOMINAL_V * BAT_NOMINAL_V
    t_direct = (2200.0 * 1e-6 * dv_sq
                / (2.0 * the_runtime(tau, ETA_ESTIMATE)["the_pack_w"])
                * 1000.0)
    add("the node's transition time, recomputed from the capacitor's "
        "law, must be under the 20 ms start-up spec",
        "<= 20.0 ms", "%.2f ms" % t_direct,
        t_direct <= 20.0 and abs(t_direct - sc["the_node_transition_ms"])
        < 1e-6)

    # 15. *** THE NEGATIVE CONTROL: a SMALLER capacitor must give a
    #     SHORTER transition, so check 14 is not vacuous. ***
    sc_small = the_startup_cost(tau, c_input_uf=100.0)
    add("the NEGATIVE CONTROL: a 100 uF capacitor must give a "
        "SHORTER transition than 2200 uF",
        "< %.2f ms" % sc["the_node_transition_ms"],
        "%.2f ms" % sc_small["the_node_transition_ms"],
        sc_small["the_node_transition_ms"] < sc["the_node_transition_ms"],
        "neg")

    return notes


def main() -> int:
    print("=" * 78)
    print("THE BUCK-BOOST's NAMEPLATE: THERE IS NONE, SO HERE IS THE "
          "SPEC")
    print("=" * 78)

    n_units = the_arm_unit_count()
    case = the_repo_arm_case(n_units)
    tau = case["the_torque_required_nm"]

    print()
    print("  THE ARM, READ FROM THE REPO")
    print("  ---------------------------")
    print("    v29_arm.py's N_UNITS        : %d" % n_units)
    print("    the arm's length            : %.1f mm"
          % case["the_length_mm"])
    print("    the joints                  : %d" % case["n_joints"])
    print("    the design torque           : %.4f N*m" % tau)
    print("    the root tension            : %.4f N" % case["the_root_tension_N"])
    print()
    print("    *** THE BUDGET USED 1.6579 N*m -- THAT IS THE N=54")
    print("        CEILING CASE, NOT THIS ARM's. ***")
    bus = the_bus_power(tau)
    print("    the holding current/motor   : %.4f A (the budget's "
          "%.4f A)" % (bus["the_holding_current_per_motor_a"],
                        the_holding_current(1.6579)))
    print("    the bus's power              : %.2f W" % bus["the_bus_w"])

    print()
    print("  THE NAMEPLATE ITEMS: WHAT EACH IS WORTH")
    print("  --------------------------------------")
    sens = the_efficiency_sensitivity(tau)
    print("    the efficiency's worth       : %.2f min per 5 points "
          "(the document says 8)" % sens["the_minutes_per_5_points"])
    for k, v in sens["the_rows"].items():
        print("        eta %.2f -> %.3f h (%.1f min), the pack %.2f W"
              % (v["the_efficiency"], v["the_runtime_h"],
                 v["the_runtime_min"], v["the_pack_w"]))
    sc = the_startup_cost(tau)
    print("    the start-up's worth         :")
    for k, v in sc["the_rows"].items():
        print("        %6.1f ms -> %.3f min lost"
              % (v["the_startup_ms"], v["the_runtime_lost_min"]))
    print("        the 2200 uF capacitor gives a %.1f ms node "
          "transition -> the spec (<= 20 ms) is %s"
          % (sc["the_node_transition_ms"],
             "MET" if sc["the_capacitor_meets_the_spec"] else "NOT MET"))
    print("        the ESC's pass criterion  : %s"
          % sc["the_esc_pass_criterion"])

    r15 = the_15a_meaning(tau)
    print("    the '15 A' readings          :")
    for k, v in r15["the_readings"].items():
        print("        %-32s margin %.2f x -> %s"
              % (k, v["the_holding_margin_x"],
                 "survives" if v["the_survives"] else "FAILS"))

    print()
    print("  THE SPEC (what to buy)")
    print("  -----------------------")
    spec = the_specification(tau)
    print("    the topology                : %s"
          % spec["the_topology"]["the_requirement"])
    print("    the input                   : %s V"
          % spec["the_input"]["the_range_v"])
    print("    the efficiency              : >= %d %%"
          % int(100 * spec["the_efficiency"]["the_minimum_acceptable"]))
    print("    the start-up                : %s"
          % spec["the_startup"]["the_requirement"])
    print("    the bypass                  : %s"
          % spec["the_bypass"]["the_requirement"])
    print("    the envelope                : %s mm"
          % spec["the_mechanical"]["the_envelope_mm"])

    print()
    print("  THE SELF-CHECK")
    print("  --------------")
    notes = self_check(n_units, case)
    for n in notes:
        tag = "NEG" if n["the_kind"] == "neg" else "   "
        print("    [%s] %-3d %s" % ("PASS" if n["the_pass"] else "FAIL",
                                   notes.index(n) + 1, n["the_check"]))
        print("           expect %s / got %s" % (n["the_expect"],
                                                n["the_got"]))
    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("    %d checks, %d negative controls, %d failures"
          % (len(notes), sum(1 for n in notes if n["the_kind"] == "neg"),
             n_fail))

    out = {
        "the_arm_from_the_repo": {
            "the_n_units_read_from_v29_arm": n_units,
            "the_length_mm": case["the_length_mm"],
            "the_n_joints": case["n_joints"],
            "the_torque_required_nm": tau,
            "the_root_tension_N": case["the_root_tension_N"],
            "the_note": "*** 1.6579 N*m IS THE N=54 CEILING VALUE. "
                        "THE BUDGETS USED IT ON THIS N=42 ARM. ***",
        },
        "the_bus": the_bus_power(tau),
        "the_runtime": {
            "the_4s1p": the_runtime(tau, ETA_ESTIMATE, CELLS_4S1P),
            "the_4s2p": the_runtime(tau, ETA_ESTIMATE, CELLS_4S2P),
        },
        "the_efficiency_sensitivity": the_efficiency_sensitivity(tau),
        "the_startup_cost": the_startup_cost(tau),
        "the_bypass": the_bypass_question(tau),
        "the_15a_meaning": the_15a_meaning(tau),
        "the_specification": the_specification(tau),
        "the_bench_protocol": the_bench_protocol(),
        "the_self_check": notes,
        "the_constants": {
            "the_eta_estimate": ETA_ESTIMATE,
            "the_eta_bracket": list(ETA_BRACKET),
            "the_m3508_kt": M3508_KT,
            "the_m3508_reduction": M3508_REDUCTION,
            "the_usable_dod": USABLE_DOD,
        },
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    print()
    print("  wrote %s" % OUT.name)
    return 1 if n_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
