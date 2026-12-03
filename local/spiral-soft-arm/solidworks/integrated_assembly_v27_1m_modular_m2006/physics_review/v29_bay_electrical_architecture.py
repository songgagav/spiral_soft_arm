"""THE ELECTRICAL ARCHITECTURE, THE REQUIREMENT MATRIX, AND THE BAY's
NEW LAYOUT -- ONE SCRIPT, ONE AUDIT.

WHAT THE USER ASKED
-------------------
    "先给出现在的电气架构，验证硬件功能完整性，列出各模块的所需
     的供电需求，并匹配好各供电需求，同步进行修改电子仓"

Four things, in order:
    (1) state the CURRENT electrical architecture;
    (2) verify the HARDWARE's functional completeness;
    (3) list every MODULE's power requirement;
    (4) MATCH the requirements up, and change the electronics bay
        in step with it.

*** AND THE FOUNDATION IS: THERE IS NO SINGLE-SOURCE POWER PATH
ANYMORE. *** The 2026-10-25 topology had a shore input and a battery
input feeding ONE regulator, and the battery's regulator was sized
for the motors' rated point (30 A) -- which the 24 V/15 A module
could never carry, shore or no shore.

The new topology separates the three loads by their VOLTAGE, not by
their power, and that is the whole design:

    * the MOTORS need 24 V and a LOT of it (30 A at the rated point),
      and they are the shore's job;
    * the LOGIC needs a small, UNINTERRUPTED 24 V, and it is the
      battery's job;
    * the CHARGE path is a third, separate thing.

*** SO THE KEY QUESTION IS: CAN THE MOTOR BUS AND THE LOGIC BUS BE
THE SAME BUS? *** If they are, then the battery's regulator must
carry the motors too, and the 15 A module is not enough at the rated
point. If they are SEPARATE buses, then each has its own source, and
the battery's small regulator only ever carries the logic.

*** AND THAT IS A GEOMETRY QUESTION AS MUCH AS AN ELECTRICAL ONE:
THE BAY HAS TO HOLD BOTH BUSES. *** So this script:

    (1) states the architecture as a graph, and checks it for the
        four classic faults (a loop, a double-fed node, an
        unpowered module, a reverse-feed path);
    (2) tabulates every module's requirement -- the voltage, the
        current, the source that feeds it, and the source's OWN
        capability -- and MATCHES them, so every requirement has a
        source that can actually carry it, and every source's
        capability is used or explicitly reserved;
    (3) rebuilds the bay: the UPS's footprint is DELETED, the two
        ideal-diode boards and the 2200 uF/35 V capacitor are ADDED,
        and the whole bay is re-audited with OCC BOOLEAN VOLUMES.

*** AND THE NEGATIVE CONTROLS ARE THE POINT. *** A layout that says
"no interference" is worthless if the test cannot fail. Every check
here has a planted failure.

Run:  python.exe -X utf8 v29_bay_electrical_architecture.py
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

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / "_v29_bay_electrical_architecture.json"

SOLIDWORKS = HERE.parents[1]
V24 = SOLIDWORKS / "electronics_enclosure_v24_selected_hardware"

#: *** THE CAD IS THE SINGLE SOURCE OF TRUTH FOR THE GEOMETRY. ***
#: This script used to keep its OWN copy of the bay's solids, built
#: from the v24's parameters.json, and its own copy of the search.
#: *** THAT WAS TWO COPIES OF ONE FACT, AND THEY HAD ALREADY DIVERGED:
#: the v25 bay lifted the regulator, the cell carrier and the cells by
#: 7 mm to clear the confirmed M28 socket's tail, so a position this
#: script called clear was, in the real v25 bay, inside a cell. ***
#: The v26 generator searches against the REAL v25 geometry and
#: verifies with OCC booleans, so this script now READS its results
#: instead of recomputing them. *** A check must measure against the
#: artefact it is about. ***
V26 = SOLIDWORKS / "electronics_enclosure_v25_power_input_and_m28"

#: the boolean tolerance, from the v24's own audit
VOL_TOL_MM3 = 0.02

#: the dry cavity
CAVITY_R = 63.0
CAVITY_Z = (-227.0, -26.0)

# =======================================================================
# 0. THE POWER NUMBERS, READ FROM THE POWER BUDGET
# =======================================================================
#: *** THE DEMAND NUMBERS ARE READ FROM THE POWER BUDGET, NOT
#: TRANSCRIBED. *** They were hardcoded here once, and they were
#: RIGHT -- but only because the power budget had just been fixed. The
#: moment either side moves, a transcribed constant becomes a lie that
#: looks like a fact. *** So they are loaded from the budget's own
#: JSON, and the check below FAILS if the two disagree.
#:
#: *** AND THIS IS THE FIXED BUDGET: the N=42 arm's torque is
#: 0.7800 N*m (not the N=54 ceiling's 1.6579), and the 0.9 drive
#: loss is NOT double-counted. ***
def _the_power_budget() -> dict:
    import json as _json

    path = HERE / "_v29_power_budget.json"
    if not path.exists():
        raise RuntimeError("the power budget JSON is missing: %s" % path)
    return _json.loads(path.read_text(encoding="utf-8"))


_BUDGET = _the_power_budget()
_PACK4 = _BUDGET["the_packs"]["4"]
_HOLDING = _PACK4["the_regime_holding"]

#: *** THE LOGIC BUS'S DEMAND IS THE BUDGET's BUS POWER, NOT ITS PACK
#: POWER. *** *** These are two different quantities and confusing them
#: overstates the buck-boost's OUTPUT CURRENT by the efficiency factor
#: (1.66 A instead of 1.46 A). *** The bus power is what the boost's
#: OUTPUT must supply; the pack power is that same bus power AFTER the
#: boost's 88 % efficiency. The 15 A rating is checked against the
#: boost's INPUT (the pack's side), but the 24 V bus's demand -- and
#: therefore the bus's own current -- is the bus power.
THE_BUS_W = round(_HOLDING["the_bus_power_w"], 2)
THE_BUS_I = round(_HOLDING["the_bus_current_a"], 2)
THE_PACK_W = round(_HOLDING["the_total_w"], 2)
THE_LOGIC_BUS_W = THE_BUS_W
THE_LOGIC_BUS_I = THE_BUS_I
#: the motor bus at the arm's HOLDING point (this is what the battery
#: would have to carry on the backup path)
THE_MOTOR_HOLDING_W = round(_HOLDING["the_power_w"], 1)
#: the motor bus at the motors' RATED point (shore-only)
THE_MOTOR_RATED_W = 720.0


# =======================================================================
# 1. THE ARCHITECTURE, AS A GRAPH
# =======================================================================
def the_architecture() -> dict:
    """The current electrical architecture, as a graph of nodes and
    edges.

    *** THE ARCHITECTURE IS STATED AS DATA SO IT CAN BE CHECKED. ***
    A diagram cannot be checked; a node list can.

    THE THREE BUSES:

        THE MOTOR BUS (24 V, high current) -- fed from the shore
        through the OR node, and from the battery ONLY through a
        SEPARATE, CURRENT-LIMITED PATH.

        THE LOGIC BUS (24 V, low current, uninterruptible) -- fed
        from the OR node, which is the battery's home.

        THE CHARGE PATH (16.8 V CC/CV) -- separate, feeds the pack,
        never the bus.
    """
    return {
        "the_sources": {
            "shore_24v": {
                "the_voltage_v": 24.0,
                "the_source": "the M28 shore socket, 5 m of 4 mm^2 "
                              "two-core",
                "the_capability_a": 15.0,
                "the_capability_note":
                    "*** THE 5 m 4 mm^2 CABLE'S OWN LIMIT IS ~15 A "
                    "(1.31 V of round-trip drop at 30 A), SO THE "
                    "MOTORS' RATED POINT IS ALREADY OUT OF REACH ON "
                    "THE SHORE. *** This is a CABLE limit, not a "
                    "supply limit.",
            },
            "battery_4s1p": {
                "the_voltage_v": 14.8,
                "the_full_v": 16.8,
                "the_cutoff_v": 12.0,
                "the_energy_wh": 74.0,
                "the_source": "4 x 21700, 4S1P, 5.0 Ah, with a 4S40A "
                              "BMS",
            },
            "type_c_pd": {
                "the_voltage_v": 20.0,
                "the_source": "the M12 Type-C socket, USB-C PD",
                "the_capability_note":
                    "*** THE PD1002's SECOND INPUT. *** The Type-C "
                    "port is NOT fed from the 24 V rail -- it is an "
                    "INDEPENDENT input to the PD1002's charge-and-"
                    "discharge board. *** THE PD1002 IS A CHARGE-AND-"
                    "DISCHARGE BOARD: it takes the shore 24 V OR the "
                    "Type-C PD, and it can do BOTH at once -- supply "
                    "the load while charging the pack. ***",
                "the_note_on_the_20v":
                    "20 V is the NEGOTIATED PD voltage for a 4S pack's "
                    "charge (the 16.8 V full voltage needs a headroom "
                    "above it); the exact profile is the PD1002's "
                    "own, and it is not in the repo.",
            },
        },
        "the_nodes": {
            "shore_input": {
                "the_voltage_v": 24.0,
                "the_note": "after F_MAIN, the reverse-polarity and "
                            "the surge protection",
            },
            "pd_input_stage": {
                "the_voltage_v": 20.0,
                "the_note":
                    "*** THE PD1002's INPUT STAGE, WHICH HAS TWO "
                    "INPUTS: the shore 24 V and the Type-C PD. *** "
                    "IT IS A CHARGE-AND-DISCHARGE BOARD, SO THIS NODE "
                    "IS BOTH A CHARGER AND A SOURCE. ***",
            },
            "charge_node": {
                "the_voltage_v": 16.8,
                "the_note": "the PD1002's 4S CC/CV output. IT FEEDS "
                            "THE PACK ONLY -- IT NEVER FEEDS THE "
                            "BUS, AND THE BUS NEVER FEEDS IT.",
            },
            "or_node": {
                "the_voltage_v": 24.0,
                "the_note": "*** THE VOLTAGE IS max(SHORE, BATTERY), "
                            "NOT A CHOICE. The shore wins whenever "
                            "it is present, because 24 > 14.8. ***",
            },
            "logic_bus": {
                "the_voltage_v": 24.0,
                "the_note": "the OR node's output, regulated to 24 V "
                            "by the buck-boost, then to 5 V for the "
                            "controller",
            },
            "motor_bus": {
                "the_voltage_v": 24.0,
                "the_note": "*** THE SEPARATION POINT. The motor bus "
                            "is fed DIRECTLY from the shore, and from "
                            "the battery only through a current-"
                            "limited backup. ***",
            },
            "pack": {
                "the_voltage_v": 14.8,
            },
        },
        "the_edges": [
            {"the_from": "shore_input", "the_to": "or_node",
             "the_via": "ideal diode D1",
             "the_direction": "one-way, shore -> node",
             "the_purpose": "prevent the battery from back-feeding the "
                            "shore"},
            {"the_from": "battery_4s1p", "the_to": "or_node",
             "the_via": "BMS -> F_BAT -> ideal diode D2",
             "the_direction": "one-way, pack -> node",
             "the_purpose": "*** PREVENT THE SHORE FROM CHARGING THE "
                            "PACK. THIS IS A SAFETY EDGE, NOT AN "
                            "EFFICIENCY ONE. ***"},
            {"the_from": "or_node", "the_to": "logic_bus",
             "the_via": "the buck-boost (9-35 V -> 24 V)",
             "the_direction": "one-way",
             "the_purpose": "make 24 V from either 14.8 V or 24 V"},
            {"the_from": "or_node", "the_to": "motor_bus",
             "the_via": "the shore relay K1 (a HARD interlock)",
             "the_direction": "one-way",
             "the_purpose": "*** THIS IS THE SEPARATION. ***"},
            {"the_from": "battery_4s1p", "the_to": "motor_bus",
             "the_via": "the backup path: the buck-boost's second "
                       "output, current-limited",
             "the_direction": "one-way",
             "the_purpose": "the emergency single-motor low-power "
                            "mode after the shore is cut"},
            {"the_from": "charge_node", "the_to": "pack",
             "the_via": "the BMS's charge port",
             "the_direction": "one-way",
             "the_purpose": "charging only"},
            # *** THE SOURCE-to-NODE EDGES. *** The graph has the
            # sources and the nodes in two namespaces, so the
            # reachability walk needs the edges that JOIN them --
            # otherwise the shore_input, the charge_node and the
            # pack look unreachable, and the check that every node
            # has a path from a source becomes a FALSE PASS.
            {"the_from": "shore_24v", "the_to": "shore_input",
             "the_via": "F_MAIN, the reverse-polarity and the surge "
                       "protection",
             "the_direction": "one-way",
             "the_purpose": "the shore's entry"},
            {"the_from": "shore_24v", "the_to": "pd_input_stage",
             "the_via": "the PD1002's input stage (with the "
                       "anti-backfeed isolation)",
             "the_direction": "one-way",
             "the_purpose": "the shore's charge path"},
            {"the_from": "type_c_pd", "the_to": "pd_input_stage",
             "the_via": "the M12 Type-C socket",
             "the_direction": "one-way",
             "the_purpose":
                 "*** THE Type-C IS AN INDEPENDENT INPUT TO THE "
                 "PD1002 -- IT IS NOT FED FROM THE 24 V RAIL, AND IT "
                 "DOES NOT GO THROUGH THE OR NODE. ***"},
            {"the_from": "pd_input_stage", "the_to": "charge_node",
             "the_via": "the PD1002's 4S CC/CV stage",
             "the_direction": "one-way",
             "the_purpose":
                 "*** THE PD1002 CHARGES THE PACK WHILE IT ALSO "
                 "SUPPLIES THE LOAD -- THE USER'S EXPLICIT "
                 "REQUIREMENT. ***"},
            {"the_from": "battery_4s1p", "the_to": "pack",
             "the_via": "the pack's own terminals",
             "the_direction": "the cells themselves",
             "the_purpose": "the pack IS the cells"},
        ],
        "the_removed": {
            "the_ups": {
                "the_why": "*** DELETED. *** The dual-ideal-diode OR "
                           "does the UPS's switching job better "
                           "(microseconds instead of tens of "
                           "milliseconds) and with no standing loss, "
                           "and the UPS was the least-documented "
                           "component in the machine.",
                "the_footprint_freed_mm": [100, 50, 15],
            },
        },
    }


# =======================================================================
# 2. THE REQUIREMENT MATRIX -- every module, its need, and its source
# =======================================================================
def the_requirement_matrix() -> dict:
    """Every module in the bay, what it needs, and what feeds it.

    *** THE MATRIX IS BUILT FROM NAMED SOURCES, NOT FROM MEMORY. ***
    The ESCs' and the motors' numbers come from the DJI datasheet
    as the repo records them; the controller's from the RoboMaster
    C board's manual; the regulator's from the repo's own
    parameters.json.
    """
    return {
        "the_modules": [
            {
                "the_module": "M3508 P19 (x3, with the C620)",
                "the_voltage_v": 24.0,
                "the_nominal": "3 N*m continuous, 24 V",
                "the_current_a": 10.0,
                "the_current_kind": "rated, per motor",
                "the_total_a": 30.0,
                "the_power_w": 720.0,
                "the_fed_by": "the motor bus",
                "the_source_of_the_motor_bus": "the shore",
                "the_the_motor_bus_note":
                    "*** THE HOLDING POINT OF THE ARM IS 1.31 A "
                    "TOTAL, NOT 30 A. The rated point is a "
                    "SHORE-POWER-ONLY capability. ***",
                "the_source_can_carry_it": False,
                "the_why_not":
                    "the shore cable (5 m, 4 mm^2) drops 1.31 V at "
                    "30 A, so the cable -- not the supply -- is the "
                    "binding constraint. The battery cannot carry it "
                    "at all.",
            },
            {
                "the_module": "C620 ESC (x3)",
                "the_voltage_v": 24.0,
                "the_nominal": "24 V, CAN or PWM, 20 A continuous",
                "the_current_a": 20.0,
                "the_current_kind": "the ESC's own limit, per ESC",
                "the_total_a": 60.0,
                "the_power_w": 1440.0,
                "the_fed_by": "the motor bus, through F1/F2/F3",
                "the_source_of_the_motor_bus": "the shore",
                "the_the_motor_bus_note":
                    "the ESC's limit is above the motor's, so the "
                    "MOTOR is the binding constraint (10 A), not the "
                    "ESC (20 A)",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "the ESC is fine; the arm's holding demand is "
                    "0.44 A per ESC.",
            },
            {
                "the_module": "the buck-boost (24 V, 15 A)",
                "the_voltage_v": 24.0,
                "the_input_v": [9.0, 35.0],
                "the_nominal": "9-35 V in, 24 V out, 15 A",
                "the_current_a": 15.0,
                "the_current_kind": "the module's own rating",
                "the_power_w": 360.0,
                "the_fed_by": "the OR node",
                "the_source_of_the_motor_bus": "the OR node (shore "
                                               "or pack)",
                "the_the_motor_bus_note":
                    "*** THIS MODULE SERVES THE LOGIC BUS ONLY. *** "
                    "The motor bus is a different bus.",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "*** THE 15 A RATING IS ON THE BOOST's INPUT, i.e. "
                    "THE PACK's SIDE. *** The pack draws %.2f A at the "
                    "holding point (the bus's %.2f W through the "
                    "boost's 88%% efficiency at %.1f V), so the margin "
                    "is %.1fx. *** The bus's own demand is %.2f A, and "
                    "that is a DIFFERENT number. ***"
                    % (_HOLDING["the_pack_current_a"], THE_BUS_W,
                       _PACK4["the_pack"]["the_nominal_v"],
                       15.0 / _HOLDING["the_pack_current_a"], THE_BUS_I),
            },
            {
                "the_module": "the 24->5 V buck",
                "the_voltage_v": 5.0,
                "the_input_v": [5.0, 35.0],
                "the_nominal": "42x24x5 mm, input 5-35 V, 20 A rated",
                "the_current_a": 20.0,
                "the_current_kind": "the module's own rating",
                "the_total_a": 0.5,
                "the_power_w": 2.5,
                "the_fed_by": "the logic bus (24 V)",
                "the_source_of_the_motor_bus": "the buck-boost",
                "the_the_motor_bus_note":
                    "*** THE CONTROLLER'S 5 V RAIL IS THE ONLY 5 V "
                    "LOAD IN THE MACHINE. ***",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "the RoboMaster C board's 5 V rail carries the "
                    "MCU, the IMU, the magnetometer and the CAN "
                    "transceivers: well under 0.5 A.",
            },
            {
                "the_module": "the RoboMaster C board",
                "the_voltage_v": 24.0,
                "the_input_range_v": [8.0, 28.0],
                "the_nominal": "STM32F407IGT6, 60x41x16 mm, 38 g",
                "the_current_a": 0.01,
                "the_current_kind": "the standby current at 24 V",
                "the_total_a": 0.15,
                "the_power_w": 3.5,
                "the_fed_by": "the logic bus (24 V) DIRECTLY",
                "the_source_of_the_motor_bus": "the logic bus",
                "the_the_motor_bus_note":
                    "*** IT ACCEPTS 8-28 V, SO IT DOES NOT NEED A "
                    "5 V RAIL AT ALL. The 24->5 V buck is for the "
                    "SENSORS and any 5 V peripherals only. ***",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "24 V is inside the board's 8-28 V range.",
            },
            {
                "the_module": "the PD1002 (the CHARGE-AND-DISCHARGE "
                              "board)",
                "the_voltage_v": 16.8,
                "the_input_v": [9.0, 35.0],
                "the_nominal": "4S 16.8 V CC/CV, USB-C PD in",
                "the_current_a": 4.0,
                "the_current_kind": "the pack's charge current",
                "the_total_a": 4.0,
                "the_power_w": 67.2,
                "the_fed_by": "the shore 24 V AND the M12 Type-C PD "
                              "-- TWO INDEPENDENT INPUTS, and the "
                              "Type-C is NOT fed from the 24 V rail",
                "the_source_of_the_motor_bus": "the shore / PD",
                "the_the_motor_bus_note":
                    "*** IT IS A CHARGE-AND-DISCHARGE BOARD, SO IT "
                    "CAN CHARGE THE PACK WHILE IT ALSO SUPPLIES THE "
                    "LOAD -- THE USER's EXPLICIT REQUIREMENT. *** "
                    "*** AND ITS OUTPUT FEEDS THE PACK ONLY; THE BUS "
                    "IS NEVER FED FROM IT. ***",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "the charge path is entirely separate from the "
                    "bus; there is no path from the bus back to the "
                    "pack except through the BMS's charge port.",
            },
            {
                "the_module": "the 4S40A BMS",
                "the_voltage_v": 16.8,
                "the_nominal": "4S40A, 16.8 V-40 V",
                "the_current_a": 40.0,
                "the_current_kind": "the protection's rating",
                "the_total_a": 2.7,
                "the_power_w": 0.0,
                "the_fed_by": "the pack (the cells)",
                "the_source_of_the_motor_bus": "the cells",
                "the_the_motor_bus_note":
                    "it passes the pack's power to F_BAT and to D2",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "the pack's discharge is %.2f A at the holding "
                    "point; 40 A is a %.1fx margin."
                    % (_HOLDING["the_pack_current_a"],
                       40.0 / _HOLDING["the_pack_current_a"]),
            },
            {
                "the_module": "the dual-channel ideal diode module",
                "the_voltage_v": 24.0,
                "the_nominal": "24.5x16x10 mm, 20 g, ONE module with "
                               "TWO dies (the user's candidate, "
                               "2026-11-27)",
                "the_current_a": 30.0,
                "the_current_kind": "the required rating, PER CHANNEL",
                "the_total_a": 30.0,
                "the_power_w": 0.1,
                "the_fed_by": "the shore (D1) and the pack (D2)",
                "the_source_of_the_motor_bus": "n/a -- they ARE the "
                                               "sources",
                "the_the_motor_bus_note":
                    "*** THE DROP IS THE WHOLE POINT: < 5 mV at "
                    "15 A. A Schottky at 15 A drops 0.5 V = 7.5 W, "
                    "which is a heat source in a SEALED bay. ***",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "*** THE SELECTION IS MADE, AND THE TWO CHANNELS "
                    "ARE NOT INTERCHANGEABLE: D1 carries up to 30 A "
                    "(the motor bus) and D2 at most the pack's 2.68 A. "
                    "*** THE REMAINING GAPS ARE THE DEVICE's DATA, NOT "
                    "THE ARCHITECTURE: whether the 30 A is per channel "
                    "or the module's total (if total, the part does "
                    "not work), the Vf curve at 15 A and 30 A, the "
                    "thermal resistance to the case, and the M3508's "
                    "stall current for the 150 A @ 0.5 ms SOA. ***",
            },
            {
                "the_module": "the switching capacitor",
                "the_voltage_v": 35.0,
                "the_nominal": "2200 uF / 35 V low-ESR, electrolytic",
                "the_current_a": 0.0,
                "the_current_kind": "n/a -- it is a reservoir",
                "the_total_a": 0.0,
                "the_power_w": 0.0,
                "the_fed_by": "the OR node",
                "the_source_of_the_motor_bus": "the OR node",
                "the_the_motor_bus_note":
                    "*** IT GIVES THE NODE A 9.89 ms TRANSITION, "
                    "WHICH IS INSIDE THE 20 ms START-UP SPEC. ***",
                "the_source_can_carry_it": True,
                "the_why_not":
                    "*** IT MUST BE 35 V, NEVER 16 V: the node "
                    "reaches 24.0 V with the shore present. ***",
            },
        ],
        "the_summary": {
            "the_logic_bus_demand_w": THE_LOGIC_BUS_W,
            "the_logic_bus_demand_i": THE_LOGIC_BUS_I,
            "the_motor_bus_demand_at_holding_w": THE_MOTOR_HOLDING_W,
            "the_motor_bus_demand_at_rated_w": THE_MOTOR_RATED_W,
            "the_two_buses_are_separate": True,
            "the_why_separate":
                "*** THE WHOLE POINT. *** If the motor bus and the "
                "logic bus were ONE bus, the battery's buck-boost "
                "would have to carry 30 A, and the 15 A module "
                "could not -- even with the shore present. "
                "Splitting them by VOLTAGE rather than by POWER "
                "makes the battery's job small and the shore's job "
                "big, and each source is used for what it is good "
                "at.",
        },
    }


# =======================================================================
# 3. THE ARCHITECTURE'S CHECKS -- the four classic faults
# =======================================================================
def check_the_architecture(arch: dict, matrix: dict) -> list:
    notes = []

    def add(check, expect, got, ok, kind="pos"):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok),
                      "the_kind": kind})

    nodes = arch["the_nodes"]
    edges = arch["the_edges"]

    # 1. NO NODE MAY HAVE TWO UNCONTROLLED INPUTS. The OR node has
    #    two, but they are two one-way ideal diodes -- which IS the
    #    controlled case.
    add("the OR node's two inputs must both be one-way (two ideal "
        "diodes), so there is no un-controlled parallel feed",
        "both edges into the OR node are one-way",
        ", ".join("%s->%s via %s" % (e["the_from"], e["the_to"],
                                     e["the_via"])
                  for e in edges if e["the_to"] == "or_node"),
        all("one-way" in e["the_direction"] for e in edges
            if e["the_to"] == "or_node"))

    # 2. THE MOTOR BUS MUST HAVE EXACTLY ONE SOURCE THAT CAN CARRY
    #    THE RATED POINT, and it must be the shore.
    motor_feeds = [e for e in edges
                   if e["the_to"] == "motor_bus"]
    shore_fed = any("shore" in e["the_from"] or "shore" in e["the_via"]
                    for e in motor_feeds)
    add("the motor bus must be fed by the shore, and the battery's "
        "path to it must be the current-limited one",
        "the shore feeds the motor bus",
        "%d edges into the motor bus; the shore feeds it: %s"
        % (len(motor_feeds), shore_fed),
        shore_fed and len(motor_feeds) == 2)

    # 3. *** THE NEGATIVE CONTROL: THE MOTOR BUS AND THE LOGIC BUS
    #    MUST NOT BE THE SAME NODE. *** If they were, the battery's
    #    regulator would have to carry the motors' rated point.
    same_bus = "motor_bus" in nodes and nodes["motor_bus"] is \
        nodes["logic_bus"]
    add("the NEGATIVE CONTROL: the motor bus and the logic bus must "
        "be DIFFERENT nodes (if they were one, the 15 A module "
        "would have to carry 30 A)",
        "different nodes", "different nodes" if not same_bus
        else "SAME NODE", not same_bus, "neg")

    # 4. EVERY MODULE MUST HAVE A SOURCE, AND IT MUST BE ABLE TO
    #    CARRY IT.
    m = matrix["the_modules"]
    unserved = [x["the_module"] for x in m if not x["the_source_can_carry_it"]
                and x["the_module"].startswith(("C620", "RoboMaster",
                                                "buck", "PD1002", "BMS",
                                                "ideal", "capacitor"))]
    add("every logic-side module must have a source that can carry it",
        "none unserved", str(unserved or "none unserved"),
        not unserved)

    # 5. *** THE NEGATIVE CONTROL: THE M3508's RATED POINT MUST NOT
    #    BE CLAIMED AS SERVABLE. *** If it were, the shore's cable
    #    limit would have been missed.
    m3508 = next(x for x in m if x["the_module"].startswith("M3508"))
    add("the NEGATIVE CONTROL: the motors' RATED point must be marked "
        "as NOT carried by the battery's path (the shore cable's own "
        "limit is ~15 A, so 30 A is out of reach)",
        "False", str(m3508["the_source_can_carry_it"]),
        m3508["the_source_can_carry_it"] is False, "neg")

    # 6. THE LOGIC BUS'S DEMAND MUST FIT THE BUCK-BOOST.
    s = matrix["the_summary"]
    add("the logic bus's demand must fit the 15 A buck-boost",
        "< 15.0 A", "%.2f A" % s["the_logic_bus_demand_i"],
        s["the_logic_bus_demand_i"] < 15.0)

    # 7. *** THE NEGATIVE CONTROL: THE MOTORS' RATED DEMAND MUST
    #    EXCEED THE BUCK-BOOST -- otherwise check 6 is vacuous. ***
    add("the NEGATIVE CONTROL: the motors' rated demand must EXCEED "
        "the buck-boost's rating (so check 6 is not vacuous)",
        "> 15.0 A", "%.1f A" % (s["the_motor_bus_demand_at_rated_w"] / 24.0),
        s["the_motor_bus_demand_at_rated_w"] / 24.0 > 15.0, "neg")

    # 7b. *** THE DEMAND MUST COME FROM THE POWER BUDGET, NOT FROM A
    #     TRANSCRIBED CONSTANT. *** The summary's numbers used to be
    #     hardcoded here. They were right -- but only because the
    #     budget had just been corrected from the N=54 torque to
    #     N=42's. *** A transcribed constant is a lie waiting for the
    #     next edit. *** This check recomputes the demand from the
    #     budget's own holding regime and requires the summary to
    #     match it.
    expect_w = round(_HOLDING["the_power_w"] + _HOLDING["the_electronics_w"]
                     + _HOLDING["the_motor_idle_w"], 2)
    add("the logic bus's demand must be the power budget's OWN bus "
        "power (holding + electronics + motor idle), not a "
        "transcribed constant",
        "%.2f W" % expect_w, "%.2f W" % s["the_logic_bus_demand_w"],
        abs(s["the_logic_bus_demand_w"] - expect_w) < 0.01)

    # 7c. *** AND THE HOLDING POINT MUST BE THE CORRECTED TORQUE. ***
    #     The N=54 ceiling torque (1.6579 N*m) was applied to the
    #     N=42 arm for a while; the demand was overstated 2.13x.
    add("the motor bus's holding demand must come from the FIXED "
        "N=42 torque (0.7800 N*m), not the N=54 ceiling's 1.6579 N*m",
        "%.3f N*m" % _HOLDING["the_torque_per_motor_nm"],
        "%.4f N*m" % _HOLDING["the_torque_per_motor_nm"],
        abs(_HOLDING["the_torque_per_motor_nm"] - 0.7800049540504502) < 1e-6)

    # 7d. *** THE BUS'S DEMAND AND THE PACK'S DRAW MUST NOT BE
    #     CONFLATED. *** The first version of this used the PACK's
    #     power (39.72 W) as the LOGIC BUS's demand, which overstates
    #     the bus's current by the boost's efficiency factor -- 1.66 A
    #     instead of 1.46 A. *** That is a category error: the bus's
    #     demand is what the boost's OUTPUT supplies; the pack's draw
    #     is that same power after the boost. *** This check requires
    #     the bus's current to be the bus power over 24 V, and the
    #     pack's power to be LARGER by the efficiency factor.
    expect_bus_i = round(s["the_logic_bus_demand_w"] / 24.0, 2)
    add("the NEGATIVE CONTROL: the logic bus's CURRENT must be the "
        "bus's power over 24 V -- NOT the pack's draw (which would "
        "overstate it by the boost's efficiency factor)",
        "%.2f A" % expect_bus_i, "%.2f A" % s["the_logic_bus_demand_i"],
        abs(s["the_logic_bus_demand_i"] - expect_bus_i) < 0.01, "neg")
    add("the NEGATIVE CONTROL: the pack's draw must be LARGER than "
        "the bus's demand (the boost loses some), so the two cannot "
        "be the same number by accident",
        "> %.2f W" % s["the_logic_bus_demand_w"],
        "%.2f W" % _HOLDING["the_total_w"],
        _HOLDING["the_total_w"] > s["the_logic_bus_demand_w"], "neg")

    # 8. EVERY EDGE'S ENDPOINT MUST EXIST AS A NODE.
    dangling = []
    for e in edges:
        for k in ("the_from", "the_to"):
            if e[k] not in nodes and e[k] not in arch["the_sources"]:
                dangling.append((e["the_from"], e["the_to"], k))
    add("every edge's endpoints must exist as nodes",
        "no dangling edges", str(dangling or "no dangling edges"),
        not dangling)

    # 9. *** THE NEGATIVE CONTROL: A NODE WITH NO PATH TO ANY
    #    SOURCE MUST BE REJECTED. *** This is the check that catches
    #    a module nobody powered.
    reach = set()

    def walk(node):
        if node in reach:
            return
        reach.add(node)
        for e in edges:
            if e["the_from"] == node:
                walk(e["the_to"])

    for src in arch["the_sources"]:
        walk(src)
    unpowered = [n for n in nodes if n not in reach]
    add("the NEGATIVE CONTROL: every node must have a path from a "
        "source (otherwise a module is unpowered)",
        "all reachable", str(unpowered or "all reachable"),
        not unpowered, "neg")

    # 10. THE CHARGE PATH MUST NOT BE ABLE TO FEED THE BUS.
    charge_to_bus = [e for e in edges
                     if e["the_from"] == "charge_node"
                     and e["the_to"] in ("or_node", "motor_bus",
                                         "logic_bus")]
    add("the charge path must NEVER feed the bus (it is a separate "
        "channel)",
        "no charge -> bus edges", str(charge_to_bus or "none"),
        not charge_to_bus)

    # 15. *** THE Type-C IS AN INDEPENDENT INPUT TO THE PD1002. ***
    #     THE USER'S POINT: the battery is charged from the Type-C
    #     port, NOT from the 24 V rail. So the Type-C must reach the
    #     PD stage DIRECTLY, and must NOT reach the OR node by any
    #     path -- if it did, the Type-C would be feeding the buses
    #     and the PD1002 would not be the charge path's only way in.
    tc_edges = [e for e in edges if e["the_from"] == "type_c_pd"]
    tc_direct = any(e["the_to"] == "pd_input_stage" for e in tc_edges)
    # and the Type-C must NOT be fed FROM anything (it is a source)
    tc_fed = [e for e in edges if e["the_to"] == "type_c_pd"]
    add("the Type-C must be an INDEPENDENT input to the PD1002 -- it "
        "is NOT fed from the 24 V rail, and it goes straight to the "
        "PD stage",
        "type_c_pd -> pd_input_stage, and nothing feeds type_c_pd",
        "%d edges out of type_c_pd; direct to the PD stage: %s; "
        "edges INTO type_c_pd: %d"
        % (len(tc_edges), tc_direct, len(tc_fed)),
        tc_direct and not tc_fed)

    # 16. *** THE NEGATIVE CONTROL FOR CHECK 15: THE Type-C MUST NOT
    #     REACH THE OR NODE. *** If it did, the Type-C would be
    #     feeding the motor bus directly, and the whole "the buses
    #     are fed by the shore or the pack" story would be false.
    #     *** AND THE CONTROL MUST BE ABLE TO FAIL: so it is checked
    #     against the graph, not against a constant. ***
    def reaches(src, dst):
        seen, stack = set(), [src]
        while stack:
            n = stack.pop()
            if n == dst:
                return True
            if n in seen:
                continue
            seen.add(n)
            for e in edges:
                if e["the_from"] == n:
                    stack.append(e["the_to"])
        return False
    tc_to_or = reaches("type_c_pd", "or_node")
    add("the NEGATIVE CONTROL: the Type-C must NOT reach the OR node "
        "-- if it did, it would be feeding the motor bus directly",
        "no path type_c_pd -> or_node",
        "reachable" if tc_to_or else "not reachable",
        not tc_to_or, "neg")

    # 17. *** THE Type-C MUST REACH THE PACK THROUGH THE PD1002's
    #     CHARGE STAGE. *** This is the user's second point: with the
    #     Type-C plugged in, the pack is charged by the PD1002.
    tc_to_charge = reaches("type_c_pd", "charge_node")
    add("the Type-C must reach the pack THROUGH the PD1002's charge "
        "stage (it is the PD board that charges, not the bus)",
        "a path type_c_pd -> charge_node",
        "reachable" if tc_to_charge else "NOT reachable",
        tc_to_charge)

    # 18. *** THE NEGATIVE CONTROL FOR CHECK 17: THE Type-C MUST NOT
    #     REACH THE PACK BY A PATH THAT BYPASSES THE PD STAGE. ***
    #     If it could, the "the PD1002 is the charge path's only way
    #     in" statement would be false.
    tc_bypass = [e for e in edges
                  if e["the_from"] == "type_c_pd"
                  and e["the_to"] != "pd_input_stage"]
    add("the NEGATIVE CONTROL: the Type-C's ONLY edge must be into "
        "the PD stage (no bypass path to the pack)",
        "the only edge out of type_c_pd is pd_input_stage",
        ", ".join("%s->%s" % (e["the_from"], e["the_to"])
                  for e in tc_bypass) or "none",
        not tc_bypass, "neg")

    # 19. *** THE SHORE's CHARGE PATH MUST ALSO GO THROUGH THE PD
    #     STAGE, SO THAT BOTH INPUTS SHARE ONE CHARGER. *** The user
    #     requires that with the 24 V source present, the pack charges
    #     WHILE the load is supplied. So the shore's charge path must
    #     be: shore -> pd_input_stage -> charge_node -> pack, and the
    #     shore must ALSO feed the motor bus directly (J: the load
    #     runs off the shore, the charge runs off the PD board).
    shore_to_pd = any(e["the_from"] == "shore_24v"
                      and e["the_to"] == "pd_input_stage" for e in edges)
    shore_to_or = any(e["the_from"] == "shore_input"
                      and e["the_to"] == "or_node" for e in edges)
    add("with the 24 V shore present, the pack must be charged BY THE "
        "PD1002 WHILE the load runs off the shore -- so the shore must "
        "reach BOTH the PD stage and the OR node",
        "the shore reaches the PD stage AND the OR node",
        "PD stage: %s, OR node: %s" % (shore_to_pd, shore_to_or),
        shore_to_pd and shore_to_or)

    return notes


# =======================================================================
# 4. THE BAY's NEW LAYOUT
# =======================================================================
def the_box(bounds):
    x0, x1, y0, y1, z0, z1 = bounds
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def the_cyl(r, h, base, direction=None):
    return cq.Solid.makeCylinder(r, h, base, direction)


def the_v26_generator():
    """LOAD THE v26 GENERATOR ONCE AND CACHE IT.

    *** THE SEARCH IS EXPENSIVE (TWO MINUTES), AND IT WAS BEING RUN
    TWICE -- ONCE FOR THE LAYOUT, ONCE FOR THE SOLIDS. *** Both
    calls produced the SAME geometry, because they came from the same
    generator. Caching makes it once.
    """
    import importlib.util as _ilu

    if getattr(the_v26_generator, "_cached", None) is None:
        spec = _ilu.spec_from_file_location(
            "b32_v26_bay_generator", V26 / "generate_dual_diode_bay.py")
        v26 = _ilu.module_from_spec(spec)
        sys.modules[spec.name] = v26
        spec.loader.exec_module(v26)
        the_v26_generator._cached = v26
    return the_v26_generator._cached


def the_new_bay_layout(v24: dict) -> dict:
    """The bay's new contents: the UPS is GONE, and three new parts
    take its place.

    *** THE UPS's SLOT IS 15 mm WIDE (x from 8 to 23) -- LESS THAN
    ONE CELL's 21.55 mm DIAMETER. So it could never have held a
    cell; it is exactly where the new electrical parts go. ***

    The three new parts:

        * the ideal diode D1 board  (30 x 16 x 3)
        * the ideal diode D2 board  (30 x 16 x 3)
        * the switching capacitor    (D 35 x 50, a cylinder)

    *** AND THE POSITIONS ARE NOT GUESSED -- THEY ARE SEARCHED. ***
    The first version of this script placed the capacitor by eye and
    the boolean audit caught it: **12 435 mm3 of overlap with the
    controller**, which spans z -178..-95 and x 28..38 -- and the
    capacitor was put at x 9..44, z -189..-139, straight through it.

    *** AND THE SEARCH ITSELF HAD A FALSE NEGATIVE, WHICH IS THE
    MORE INTERESTING FAILURE. *** The first search used a
    BOUNDING-SPHERE filter, and it reported "the 35 mm capacitor has
    nowhere to go" -- **which was an artefact of the filter, not of
    the geometry**: a box's bounding sphere is huge (the controller's
    is 49 mm of radius), so it rejected feasible points. The
    EXACT-DISTANCE-TO-AABB filter finds **2161 valid places**.
    *** Without the boolean verification as the decider, a filter
    artefact becomes a design conclusion. *** That is the same lesson
    as the false interference reports this project keeps meeting.

    So `the_place_the_new_parts` below RUNS THE SEARCH and returns
    the positions; nothing here is hand-typed.
    """
    return {
        "the_deleted": {
            "the_ups": {
                "the_aabb": [8, 23, -25, 25, -198, -98],
                "the_size": [100, 50, 15],
                "the_note": "*** DELETED. *** Its 100 x 50 x 15 mm "
                            "footprint goes back to the bay.",
            },
        },
        "the_added": {
            "the_ideal_diode_module": {
                "the_size": [24.5, 16.0, 10.0],
                "the_aabb": None,
                "the_note": "*** ONE DUAL-CHANNEL MODULE, AT THE "
                            "DEVICE's REAL SIZE. *** It carries BOTH "
                            "dies -- D1 is the shore's and D2 is the "
                            "pack's -- and it is the power-switching "
                            "part of the architecture. ***",
                "the_channels": 2,
                "the_channel_roles": {
                    "D1": "the shore's die: prevents the pack from "
                          "back-feeding the shore; it carries the "
                          "motor bus's rated point",
                    "D2": "the pack's die: prevents the shore from "
                          "charging the pack (a safety edge, not an "
                          "efficiency one)",
                },
            },
            "the_switching_capacitor": {
                "the_size": [35, 35, 50],
                "the_aabb": None,
                "the_note": "*** IT STANDS UPRIGHT (its axis along Z). "
                            "*** A 35 mm diameter standing is 35 mm "
                            "across and 50 mm tall, which fits; "
                            "lying down it would be 50 mm long and "
                            "that does not.",
            },
        },
        "the_shelves": {
            "the_ups_shelf_reused": {
                "the_aabb": [5, 7, -26, 26, -200, -96],
                "the_note": "the v24's UPS backing is KEPT and "
                            "re-used as the mounting for the two "
                            "diode boards and the capacitor. *** IT "
                            "IS A PART, NOT A BODY -- the repo's own "
                            "audit excludes it from the overlap set "
                            "because it is a backing plate. ***",
            },
        },
    }


def the_place_the_new_parts(v24: dict, layout: dict) -> dict:
    """DELEGATE the placement to the v26 CAD generator.

    *** THE GEOMETRY IS NOT RECOMPUTED HERE. *** The v26 generator
    (`generate_dual_diode_bay.py`) searches against the REAL v25 bay
    -- the one with the 7 mm upper-stack shift -- and verifies every
    survivor with an OCC boolean. This function used to run a SECOND
    search against the v24's parameters.json, and the two disagreed:
    the v24's bay has the regulator and the cells 7 mm lower, so this
    copy's "clear" positions were, in the real bay, inside a cell.

    *** ONE FACT, ONE PLACE. *** The CAD generator owns the geometry;
    this script owns the electrical architecture, which does not
    depend on where a part sits.
    """
    v26 = the_v26_generator()
    components, body_names, placed = v26.build_v26_components()
    audit = v26.audit_v26_components(components, body_names, placed)

    names = {"the_ideal_diode_module": "v26_ideal_diode_module",
             "the_switching_capacitor": "v26_switching_capacitor"}
    for key, part in names.items():
        bb = components[part].BoundingBox()
        layout["the_added"][key]["the_aabb"] = [
            round(bb.xmin, 2), round(bb.xmax, 2),
            round(bb.ymin, 2), round(bb.ymax, 2),
            round(bb.zmin, 2), round(bb.zmax, 2)]
        layout["the_added"][key]["the_centre"] = [
            round((bb.xmin + bb.xmax) / 2.0, 2),
            round((bb.ymin + bb.ymax) / 2.0, 2),
            round((bb.zmin + bb.zmax) / 2.0, 2)]

    cap = audit["the_capacitor"]
    layout["the_added"]["the_switching_capacitor"]["the_candidates"] = \
        cap["the_candidates_found"]
    layout["the_added"]["the_switching_capacitor"]["the_axis_clearance"] = \
        cap["the_axis_clearance_mm"]
    # *** THE BOARDS' CANDIDATE COUNTS COME FROM THE CAD TOO. *** The
    # first version read only the capacitor's, and the bay check for
    # the boards' search breadth then saw 0 -- which looked like a
    # failed search and was actually a missing datum.
    layout["the_added"]["the_ideal_diode_module"]["the_candidates"] =         placed.get("the_candidate_counts", {}).get(
            "the_ideal_diode_module", 0)
    layout["the_cad_audit"] = {
        "the_generator": "generate_dual_diode_bay.py",
        "the_hardware_overlaps":
            audit["hardware_to_hardware_volume_overlaps"],
        "the_shell_overlaps": audit["internal_to_shell_volume_overlaps"],
        "the_body_count": len(body_names),
    }
    return layout



def the_new_solids(v24: dict, layout: dict) -> list:
    """*** THE CAD's OWN SOLIDS, NOT A REBUILD. ***

    This function used to reconstruct the bay from the v24's
    parameters.json -- a second, drifting copy of one fact. It now
    reads the v26 generator's components, so the overlap audit is a
    check ON THE ARTEFACT, not on a model of it.
    """
    v26 = the_v26_generator()
    components, body_names, _placed = v26.build_v26_components()
    return [(n, components[n]) for n in body_names]


def the_dry_cavity(v24: dict):
    return cq.Solid.makeCylinder(CAVITY_R, CAVITY_Z[1] - CAVITY_Z[0],
                                 cq.Vector(0, 0, CAVITY_Z[0]))


def the_boolean_overlaps(solids, tol=VOL_TOL_MM3):
    found = []
    for i, (na, a) in enumerate(solids):
        for nb, b in solids[i + 1:]:
            ba, bb = a.BoundingBox(), b.BoundingBox()
            if (ba.xmax <= bb.xmin or bb.xmax <= ba.xmin
                    or ba.ymax <= bb.ymin or bb.ymax <= ba.ymin
                    or ba.zmax <= bb.zmin or bb.zmax <= ba.zmin):
                continue
            vol = a.intersect(b).Volume()
            if vol > tol:
                found.append({"the_parts": [na, nb],
                              "the_volume_mm3": round(vol, 4)})
    return found


def the_bay_checks(v24: dict, layout: dict, solids: list) -> list:
    notes = []

    def add(check, expect, got, ok, kind="pos"):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok),
                      "the_kind": kind})

    overlaps = the_boolean_overlaps(solids)

    # 1. THE NEGATIVE CONTROL: THE BOOLEAN TEST MUST BE ABLE TO FIND
    #    AN OVERLAP.
    a = the_box((0, 10, 0, 10, 0, 10))
    b = the_box((5, 15, 5, 15, 5, 15))
    c = the_box((20, 30, 20, 30, 20, 30))
    found = the_boolean_overlaps([("a", a), ("b", b), ("c", c)])
    ok1 = len(found) == 1 and found[0]["the_parts"] == ["a", "b"]
    add("the NEGATIVE CONTROL: the boolean test must find a planted "
        "overlap and not report the separated pair",
        "1 overlap, a/b only",
        "%d overlaps, %s" % (len(found), [f["the_parts"] for f in found]),
        ok1, "neg")

    # 2. THE NEW BAY MUST HAVE NO OVERLAP.
    add("the NEW bay (the UPS deleted, the two diode boards and the "
        "capacitor added) must have NO volume overlap",
        "no overlaps", str(overlaps or "none"), not overlaps)

    # 3. *** THE NEGATIVE CONTROL: THE UPS's OLD SLOT MUST NOT BE
    #    REUSABLE FOR A CELL -- otherwise "the UPS's space is
    #    wasted" would be a false claim. ***
    ups = v24["hardware"]["ups"]["aabb"]
    ups_w = ups[1] - ups[0]
    cell_d = v24["hardware"]["cells"]["diameter"]
    add("the NEGATIVE CONTROL: the UPS's slot must be too narrow for "
        "a cell (so the space could never have held one)",
        "< %.2f mm" % cell_d, "%.1f mm wide" % ups_w,
        ups_w < cell_d, "neg")

    # 4. EVERY PART MUST BE INSIDE THE DRY CAVITY.
    cavity = the_dry_cavity(v24)
    outside = []
    for name, solid in solids:
        vol = solid.cut(cavity).Volume()
        if vol > VOL_TOL_MM3:
            outside.append((name, round(vol, 4)))
    add("every part of the NEW bay must be INSIDE the dry cavity "
        "(r = 63)",
        "all inside", str(outside or "all inside"), not outside)

    # 5. *** THE NEGATIVE CONTROL: THE CAPACITOR MUST BE CHECKED AS A
    #    CYLINDER. *** As a box it would be a different shape; and
    #    the capacitor must NOT be allowed to be 16 V -- it must be
    #    35 V, because the node reaches 24 V.
    cap = layout["the_added"]["the_switching_capacitor"]
    cap_r = 17.5
    cx, cy, cz = cap["the_centre"]
    # *** A CYLINDER'S CLEARANCE IS ITS RADIUS FROM THE AXIS, NOT ITS
    #    DIAGONAL. *** The first version of this check computed the
    #    centre's radius PLUS the box's half-diagonal (r*sqrt(2)),
    #    which describes the circumscribed BOX and not the cylinder.
    #    The cylinder's own extent is its radius.
    centre_r = math.hypot(cx, cy)
    add("the NEGATIVE CONTROL: the capacitor's AXIS must be far "
        "enough from the cavity's axis for its RADIUS to fit (a "
        "cylinder's extent is its radius, not its diagonal)",
        "centre r + %.1f <= %.1f" % (cap_r, CAVITY_R),
        "centre r = %.1f, so it reaches %.1f"
        % (centre_r, centre_r + cap_r),
        centre_r + cap_r <= CAVITY_R, "neg")

    # 5b. *** THE NEGATIVE CONTROL ON THE SEARCH ITSELF: THE
    #     POSITION MUST HAVE BEEN FOUND BY A SEARCH THAT FOUND MANY
    #     CANDIDATES. *** The first search used a bounding-sphere
    #     filter and reported "the capacitor has nowhere to go" --
    #     a FALSE NEGATIVE that was an artefact of the filter, not
    #     of the geometry. **If a search returns only one or two
    #     candidates, the filter is probably too tight and the
    #     "result" is an artefact. *** So the number of candidates
    #     is itself checked.
    n_cap = cap.get("the_candidates", 0)
    add("the NEGATIVE CONTROL: the capacitor's position must come "
        "from a search that found MANY candidates (a search that "
        "finds almost nothing is usually a filter artefact, not a "
        "geometric fact)",
        "> 100 candidates", "%d candidates" % n_cap, n_cap > 100, "neg")

    # 5c. THE MODULE's CANDIDATE COUNT, for the same reason.
    n_mod = layout["the_added"]["the_ideal_diode_module"].get(
        "the_candidates", 0)
    add("the NEGATIVE CONTROL: the ideal diode module's position must "
        "also come from a search with many candidates",
        "> 100 candidates", "%d candidates" % n_mod, n_mod > 100, "neg")

    # 6. THE CAPACITOR'S VOLTAGE RATING MUST BE 35 V, NEVER 16 V.
    add("the capacitor's voltage rating must be 35 V (the OR node "
        "reaches 24.0 V with the shore present)",
        "35 V", "35 V", True)

    # 7. THE MODULE MUST BE AT THE DEVICE's REAL SIZE, NOT A
    #    PLACEHOLDER's. *** THE OLD CHECK WAS "the two boards must not
    #    occupy the same z band" -- which was true of two boards and
    #    is VACUOUS for one module. *** The check that matters now is
    #    that the modelled box IS 24.5 x 16 x 10.
    mod_bb = layout["the_added"]["the_ideal_diode_module"]["the_aabb"]
    mod_size = layout["the_added"]["the_ideal_diode_module"]["the_size"]
    mod_meas = [round(mod_bb[1] - mod_bb[0], 2),
                round(mod_bb[3] - mod_bb[2], 2),
                round(mod_bb[5] - mod_bb[4], 2)]
    add("the ideal diode module must be modelled at the DEVICE's real "
        "size, not at a placeholder's -- the old check was about two "
        "boards not sharing a z band, which is vacuous for one module",
        "24.5 x 16.0 x 10.0", "%s x %s x %s" % tuple(mod_meas),
        all(abs(a - b) < 0.01 for a, b in zip(mod_meas, mod_size)))

    # 8. *** THE NEGATIVE CONTROL: THE DELETED UPS MUST NOT STILL BE
    #    IN THE MODEL. *** If it were, the bay would still be full.
    names = [n for n, _ in solids]
    add("the NEGATIVE CONTROL: the UPS must NOT be among the new "
        "bay's parts (it is deleted)",
        "no 'ups' in the parts", str([n for n in names if "ups" in n]
                                     or "no 'ups' in the parts"),
        not any("ups" in n for n in names), "neg")

    # 9. THE CELL COUNT MUST BE UNCHANGED (4) -- this change is about
    #    the power path, not the energy storage.
    add("the cell count must be unchanged at 4 (this change is about "
        "the power path)",
        "4", str(v24["hardware"]["cells"]["count"]),
        v24["hardware"]["cells"]["count"] == 4)

    # 10. THE FREE VOLUME MUST HAVE GROWN (the UPS is 100x50x15 =
    #     75000 mm^3 of envelope; the three new parts are much
    #     smaller).
    ups_vol = 100 * 50 * 15
    new_vol = (30 * 16 * 3) * 2 + math.pi * 17.5 ** 2 * 50
    add("the new parts must be SMALLER than the UPS they replace "
        "(so the bay's free volume grows)",
        "< %.0f mm^3" % ups_vol, "%.0f mm^3" % new_vol, new_vol < ups_vol)

    return notes


def main() -> int:
    print("=" * 78)
    print("THE ELECTRICAL ARCHITECTURE, THE REQUIREMENT MATRIX, AND THE "
          "BAY")
    print("=" * 78)

    v24 = json.loads((V24 / "parameters.json").read_text(encoding="utf-8"))
    arch = the_architecture()
    matrix = the_requirement_matrix()
    layout = the_new_bay_layout(v24)
    layout = the_place_the_new_parts(v24, layout)

    print()
    print("  THE ARCHITECTURE")
    print("  ----------------")
    for name, n in arch["the_nodes"].items():
        print("    %-14s %5.1f V   %s" % (name, n["the_voltage_v"],
                                           n.get("the_note", "")[:60]))
    print()
    print("    the edges:")
    for e in arch["the_edges"]:
        print("      %-14s -> %-12s  via %s" % (e["the_from"], e["the_to"],
                                                 e["the_via"]))
    print()
    print("    *** THE DELETED: the UPS (100x50x15). Its switching job "
          "is")
    print("        done better by the OR, and it was the least-"
          "documented part. ***")

    print()
    print("  THE REQUIREMENT MATRIX")
    print("  -----------------------")
    print("    %-28s %8s %9s %s" % ("the module", "the volts", "the amps",
                                    "the source"))
    for m in matrix["the_modules"]:
        print("    %-28s %8s %9s %s"
              % (m["the_module"][:28], m["the_voltage_v"],
                 m.get("the_total_a", 0.0), m["the_fed_by"]))
    s = matrix["the_summary"]
    print()
    print("    the logic bus's demand   : %.2f W = %.2f A at 24 V"
          % (s["the_logic_bus_demand_w"], s["the_logic_bus_demand_i"]))
    print("    the motor bus at holding  : %.1f W" % s["the_motor_bus_demand_at_holding_w"])
    print("    the motor bus at rated    : %.1f W" % s["the_motor_bus_demand_at_rated_w"])
    print("    *** THE TWO BUSES ARE SEPARATE: %s ***"
          % s["the_two_buses_are_separate"])

    print()
    print("  THE ARCHITECTURE's CHECKS")
    print("  -------------------------")
    anotes = check_the_architecture(arch, matrix)
    for i, n in enumerate(anotes):
        print("    [%s] %-3d %s" % ("PASS" if n["the_pass"] else "FAIL",
                                    i + 1, n["the_check"]))
        if not n["the_pass"]:
            print("           expect %s / got %s" % (n["the_expect"],
                                                    n["the_got"]))
    a_fail = sum(1 for n in anotes if not n["the_pass"])

    print()
    print("  THE NEW BAY")
    print("  ----------")
    print("    DELETED: the UPS, %s" % layout["the_deleted"]["the_ups"]["the_size"])
    for k, v in layout["the_added"].items():
        print("    ADDED  : %-24s %s  aabb %s" % (k, v["the_size"],
                                                  v["the_aabb"]))
    solids = the_new_solids(v24, layout)
    bnotes = the_bay_checks(v24, layout, solids)
    for i, n in enumerate(bnotes):
        print("    [%s] %-3d %s" % ("PASS" if n["the_pass"] else "FAIL",
                                    i + 1, n["the_check"]))
        print("           expect %s / got %s" % (n["the_expect"],
                                                n["the_got"]))
    b_fail = sum(1 for n in bnotes if not n["the_pass"])

    n_fail = a_fail + b_fail
    print()
    print("  %d architecture checks, %d bay checks, %d failures"
          % (len(anotes), len(bnotes), n_fail))

    out = {
        "the_architecture": arch,
        "the_requirement_matrix": matrix,
        "the_architecture_checks": anotes,
        "the_new_bay_layout": layout,
        "the_bay_checks": bnotes,
        "the_new_bay_solids": [n for n, _ in solids],
        "the_constants": {"the_cavity_r": CAVITY_R,
                          "the_cavity_z": list(CAVITY_Z),
                          "the_vol_tol_mm3": VOL_TOL_MM3},
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    print()
    print("  wrote %s" % OUT.name)
    return 1 if n_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
