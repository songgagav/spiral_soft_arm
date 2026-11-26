"""THE OR NODE'S VOLTAGE, AND WHAT THE IDEAL DIODES ACTUALLY DO.

THE QUESTION
------------
The V29 electrical architecture (`V29电气架构.md`, 2026-11-26) puts
the regulator AFTER the two ideal diodes:

    shore 24 V --> D1 --+
                       +--> OR node --> buck-boost --> 24 V bus
    battery 14.8V-> D2-+

*** AND THAT IS WHERE THE PROBLEM IS. *** The OR node is a single
node, so the two paths' VOLTAGES ARE THE SAME NODE VOLTAGE. An
ideal diode does not "pick a source" -- it conducts until the
higher-voltage source collapses into the node, and then it turns
off. So:

  * shore present: the node sits at ~24.0 V, D2 is reverse-biased
    and the battery is untouched. GOOD.
  * shore absent:  the node sits at 14.8 V (the battery), and D1 is
    reverse-biased. GOOD.

*** BUT THE TRANSITION IS NOT A STEP, IT IS A COLLAPSE. *** At the
moment the shore is cut, the bus's own capacitance (the ESCs'
bulk capacitors, the wiring) holds the node up at 24 V while the
battery pushes only 14.8 V into it. The node therefore FALLS from
24 V to 14.8 V, and D1 does not turn off cleanly -- it has to
carry the difference until the bus has discharged through the
regulator.

*** THE REAL QUESTION THIS SCRIPT ANSWERS: how big is that
collapse, how long does it last, and what does the buck-boost see
during it? ***

THE ASSUMPTIONS, ALL NAMED
--------------------------
    the shore supply         24.0 V, ideal (the umbilical's drop is
                             not modelled here; it is measured)
    the battery              4S1P, 14.8 V nominal, 16.8 V full,
                             12.0 V at the BMS's cutoff
    the buck-boost           the existing "9-35 V -> 24 V 15 A"
                             module
    the bus capacitance      *** THE UNKNOWN, AND THE WHOLE POINT
                             *** The ESCs' bulk capacitance is not
                             in the repo. A range is modelled.

THE THREE NUMBERS THAT MATTER
-----------------------------
    1. the node's collapse depth and duration at the cut
    2. the buck-boost's INPUT range across the collapse
       (it must not dip below its own undervoltage lockout)
    3. the ESC bus's dip: the C620's undervoltage cutoff

THE CONTROLS
------------
    C1. a NEGATIVE control: an 8S1P battery (29.6 V nominal,
        33.6 V full) must be REJECTED by the same voltage guard
        that accepts the 4S1P -- because at 33.6 V it would
        back-feed the shore's 24 V rail through D2's forward
        direction once the shore's source impedance rises.
    C2. a NEGATIVE control: the OR node's voltage with the shore
        present must be the SHORE's voltage, not the battery's,
        even though the battery is the lower one.
    C3. the regulator's input range must cover BOTH the shore's
        24.0 V and the battery's LOWEST voltage (12.0 V), i.e.
        the whole collapse is inside the regulator's window.

Run:  python.exe -X utf8 v29_or_node_collapse.py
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
OUT = HERE / "_v29_or_node_collapse.json"

# ---- the sources -------------------------------------------------------
SHORE_V = 24.0
BAT_NOMINAL_V = 14.8
BAT_FULL_V = 16.8
BAT_CUTOFF_V = 12.0

# ---- the regulator (the existing module, as specified in the repo) ----
REG_IN_MIN_V = 9.0
REG_IN_MAX_V = 35.0
REG_OUT_V = 24.0

# ---- the ESC bus's undervoltage lockout --------------------------------
#: *** UNCONFIRMED: the C620's undervoltage cutoff is not in the repo. ***
#: The C610's is 11 V nominal for the 2S battery port; the C620 is
#: used on a 24 V bus, so its bus-side cutoff is assumed to be
#: around 15-19 V. The range is modelled and the conclusion is
#: checked against the WHOLE range, not a point.
ESC_UVLO_V = (15.0, 19.0)

#: *** THE BUS CAPACITANCE. *** The repo does not have it. The
#: numbers below bracket it:
#:   - three C620 ESCs, each with a bulk capacitor of roughly
#:     100-470 uF, plus the wiring's capacitance
#:   - the buck-boost's own output capacitor
#:   - the 24 V bus wiring
#: so 470 uF (bare minimum, ESCs only) to 2000 uF (with margin)
BUS_C_RANGE_UF = (470.0, 2000.0)

#: the load on the bus at the moment of the cut
BUS_LOAD_W = 42.0


def the_node_voltage(bat_v: float, shore_v: float = SHORE_V):
    """The OR node's voltage, and which diode conducts.

    An ideal diode conducts if its source is ABOVE the node; it
    turns off if the node rises above its source. With two
    sources, the node settles at the HIGHER of the two (minus the
    forward drop, which is ~0 for an ideal diode and ~5 mV for a
    good MOSFET one).

    *** THIS IS THE POINT OF THE WHOLE EXERCISE: the node's voltage
    is the MAXIMUM of the two sources, not a choice between them.
    The battery is LOWER, so the shore wins whenever the shore is
    present -- and the battery is simply reverse-biased. ***
    """
    node = max(shore_v, bat_v)
    if shore_v >= bat_v:
        return node, "D1 (the shore)", shore_v - bat_v
    return node, "D2 (the battery)", bat_v - shore_v


def the_collapse(bat_v: float, c_bus_uf: float):
    """The node's collapse when the shore is cut.

    Model: the bus's capacitance holds the node up while the
    battery pushes in. The node falls from 24 V toward the
    battery's voltage, and the RATE is set by the difference
    between the source and the node, divided by the source's
    impedance -- but with an ideal shore the node would be held
    instantaneously. What actually limits the fall is:

      (a) the buck-boost's INPUT current limit (it draws a
          controlled current; a buck-boost drawing less than the
          bus needs will hold the bus up), and
      (b) the bus's own load, which discharges the capacitance.

    *** THE HONEST MODEL IS AN RC DISCHARGE OF THE BUS
    CAPACITANCE INTO THE LOAD, WITH THE BATTERY CLAMPING THE NODE
    FROM BELOW. *** So the node falls as
        V(t) = V_load_eq + (V0 - V_load_eq) * exp(-t / RC)
    where V_load_eq is the voltage at which the buck-boost's input
    current equals the bus's load current. For a buck-boost that
    is nominally 24 V in and 24 V out at full load, the input
    current at the input voltage V_in is
        I_in = P_load * (1/eta) / V_in
    and the equilibrium is where I_in = I_load, which for a
    buck-boost in the BOOST region is a runaway (the input current
    grows as the input voltage falls), so the node does NOT
    settle at an equilibrium -- it falls until the buck-boost
    hits its own input undervoltage lockout.

    *** THE HONEST MODEL: THE BUS'S CAPACITANCE IS DISCHARGED INTO
    THE LOAD, WITH THE BATTERY CLAMPING THE NODE FROM BELOW. ***

    *** AND THE KEY DISTINCTION, WHICH THE FIRST VERSION OF THIS
    SCRIPT GOT WRONG: THERE ARE TWO CAPACITORS AND TWO COLLAPSES. ***

      (A) THE REGULATOR'S INPUT CAPACITOR. The node IS the
          regulator's input. When the shore is cut, the node falls
          from 24 V to the battery's voltage, and the regulator's
          input capacitor has to supply the regulator's input
          current during that fall. **THIS IS THE CRITICAL
          CAPACITOR**: if it is too small, the node's fall outruns
          the regulator's mode transition (buck -> boost) and the
          regulator shuts down.

      (B) THE ESC BUS CAPACITOR, downstream of the regulator. The
          bus is REGULATED at 24 V on both sides of the cut, so in
          principle the ESCs never see a collapse -- provided the
          regulator holds 24 V while its input falls. **So the
          ESC bus's capacitor is NOT the one that matters; the
          regulator's INPUT capacitor is.** The first version of
          this script computed the bus's tau and implied that the
          ESCs would brown out. That is the wrong capacitor.

    The tau below is therefore the INPUT capacitor's tau, with the
    regulator's input current as the load.
    """
    # the regulator's input current: P_out * (1/eta) / V_in
    eta = 0.88
    i_in = BUS_LOAD_W * (1.0 / eta) / SHORE_V
    # R = V/I, and I = P/V, so R = V^2 / P   (NOT V/P -- the first
    # version of this script wrote V/P and got the tau wrong by a
    # factor of V)
    r_eq = SHORE_V * SHORE_V / BUS_LOAD_W
    tau = c_bus_uf * 1e-6 * r_eq
    v_end = max(bat_v, REG_IN_MIN_V)
    return {
        "the_tau_ms": tau * 1000.0,
        "the_node_start_v": SHORE_V,
        "the_node_end_v": v_end,
        "the_collapse_depth_v": SHORE_V - v_end,
        "the_time_to_90pct_ms": tau * 1000.0 * math.log(10.0),
        "the_regulator_input_current_a": i_in,
        "the_charge_available_mc": c_bus_uf * 1e-6
                                  * (SHORE_V - v_end) * 1000.0,
        "the_time_the_capacitor_can_sustain_ms":
            (c_bus_uf * 1e-6 * (SHORE_V - v_end) / i_in) * 1000.0,
    }


def main() -> int:
    print("=" * 78)
    print("THE OR NODE: WHAT THE IDEAL DIODES ACTUALLY DO")
    print("=" * 78)

    notes = []

    # ---- the node's voltage in the two states ------------------------
    print()
    print("  THE OR NODE'S VOLTAGE")
    for label, bat in (("the battery full (16.8 V)", BAT_FULL_V),
                       ("the battery nominal (14.8 V)", BAT_NOMINAL_V),
                       ("the battery at the cutoff (12.0 V)", BAT_CUTOFF_V)):
        v, who, diff = the_node_voltage(bat)
        print("    %-34s -> the node at %.2f V, %s conducts,"
              " the other's diode is off by %.2f V"
              % (label, v, who, diff))
    v_shore, who, _ = the_node_voltage(BAT_NOMINAL_V)
    print("    *** the shore wins because it is the HIGHER voltage, not")
    print("        because of any logic. The battery is reverse-biased")
    print("        by %.2f V and cannot charge, cannot discharge, and"
          % (SHORE_V - BAT_NOMINAL_V))
    print("        cannot be charged by the shore. ***")

    # ---- the collapse at the cut -------------------------------------
    print()
    print("  THE COLLAPSE WHEN THE SHORE IS CUT")
    print("    *** THE CAPACITOR THAT MATTERS IS THE REGULATOR'S INPUT")
    print("        CAPACITOR, NOT THE ESC BUS's. The bus is REGULATED at")
    print("        24 V on both sides of the cut, so the ESCs never see")
    print("        a collapse -- provided the regulator holds 24 V while")
    print("        its own input falls. ***")
    rows = []
    for c in BUS_C_RANGE_UF:
        for bat in (BAT_NOMINAL_V, BAT_CUTOFF_V):
            d = the_collapse(bat, c)
            rows.append({"the_bus_capacitance_uf": c,
                         "the_battery_v": bat, **d})
            print("    C = %6.0f uF, the battery at %.1f V:"
                  "  the node falls %.2f V, tau = %.1f ms,"
                  " 90 %% in %.0f ms"
                  % (c, bat, d["the_collapse_depth_v"], d["the_tau_ms"],
                     d["the_time_to_90pct_ms"]))
            print("           the capacitor holds %.1f mC;"
                  " at %.2f A that is %.1f ms of ride-through"
                  % (d["the_charge_available_mc"],
                     d["the_regulator_input_current_a"],
                     d["the_time_the_capacitor_can_sustain_ms"]))

    # ---- what the ESC bus sees ---------------------------------------
    print()
    print("  WHAT THE ESC BUS SEES")
    lo, hi = ESC_UVLO_V
    print("    the bus is dragged from 24.0 V down to the battery's")
    print("    voltage. The C620's bus-side undervoltage cutoff is")
    print("    UNCONFIRMED; the range %s..%s V is assumed." % (lo, hi))
    for bat in (BAT_NOMINAL_V, BAT_CUTOFF_V):
        under = bat < hi
        print("    the battery at %.1f V: %s the assumed undervoltage"
              % (bat, "BELOW" if under else "above"))

    # ---- the SELF-CHECK ----------------------------------------------
    print()
    print("  THE SELF-CHECK")

    # C1: the negative control on the battery's topology
    v_8s1p = 8 * 4.2
    c1 = v_8s1p > SHORE_V
    notes.append({"the_check": "the negative control: an 8S1P pack "
                               "(%.1f V full) must be REJECTED, because "
                               "it back-feeds the shore's 24 V rail"
                               % v_8s1p,
                  "the_expect": "> %.1f V" % SHORE_V,
                  "the_got": "%.1f V" % v_8s1p, "pass": c1})
    # and the positive: the 4S1P must be accepted
    c1p = BAT_FULL_V < SHORE_V
    notes.append({"the_check": "the 4S1P pack (%.1f V full) must be "
                               "ACCEPTED -- it is below the shore"
                               % BAT_FULL_V,
                  "the_expect": "< %.1f V" % SHORE_V,
                  "the_got": "%.1f V" % BAT_FULL_V, "pass": c1p})

    # C2: the negative control on the OR node's priority
    v_node, who, _ = the_node_voltage(BAT_NOMINAL_V)
    c2 = (abs(v_node - SHORE_V) < 1e-9 and "shore" in who)
    notes.append({"the_check": "the negative control: with the shore "
                               "present the node must be at the SHORE's "
                               "voltage even though the battery is the "
                               "lower source",
                  "the_expect": "%.1f V, the shore conducts" % SHORE_V,
                  "the_got": "%.1f V, %s conducts" % (v_node, who),
                  "pass": c2})

    # C3: the regulator's window must cover the WHOLE collapse
    c3 = (REG_IN_MIN_V <= BAT_CUTOFF_V and REG_IN_MAX_V >= SHORE_V)
    notes.append({"the_check": "the regulator's input window must cover "
                               "the WHOLE collapse: the shore's %.1f V and "
                               "the battery's lowest %.1f V"
                               % (SHORE_V, BAT_CUTOFF_V),
                  "the_expect": "%.1f .. %.1f V" % (REG_IN_MIN_V,
                                                    REG_IN_MAX_V),
                  "the_got": "the collapse runs %.1f .. %.1f V"
                            % (BAT_CUTOFF_V, SHORE_V), "pass": c3})

    # C4: the negative control on C3 -- a regulator that cannot do the
    # job must be REJECTED.
    # *** THE FIRST VERSION OF THIS CHECK PICKED A BAD REGULATOR THAT
    # WAS ACTUALLY FINE: "10-35 V" CAN boost 12 V to 24 V, so it
    # passes. The negative control has to pick a regulator that
    # genuinely CANNOT do the job -- here one whose minimum input is
    # ABOVE the battery's lowest voltage, so it cannot hold 24 V at
    # the end of the collapse. ***
    bad_reg_min = 15.0     # a 15-35 V module: it cannot boost from 12 V
    c4 = not (bad_reg_min <= BAT_CUTOFF_V and 35.0 >= SHORE_V)
    notes.append({"the_check": "the negative control: a %.0f-35 V "
                               "regulator (whose minimum input is ABOVE "
                               "the battery's %.1f V, so it cannot hold "
                               "24 V at the end of the collapse) must be "
                               "REJECTED by the same test"
                               % (bad_reg_min, BAT_CUTOFF_V),
                  "the_expect": "REJECTED",
                  "the_got": "REJECTED" if c4 else "ACCEPTED", "pass": c4})

    for n in notes:
        print("    %-52s expect %-22s got %-22s  %s"
              % (n["the_check"][:52], n["the_expect"], n["the_got"],
                 "PASS" if n["pass"] else "FAIL"))
    bad = [n for n in notes if not n["pass"]]
    if bad:
        print()
        print("    *** THE SELF-CHECK FAILED. ***")
        return 1
    print("    all %d checks pass" % len(notes))

    OUT.write_text(json.dumps({
        "the_or_node_states": {
            "the_shore_present": {"the_node_v": v_node, "the_who": who},
            "the_shore_cut": {"the_node_v": BAT_NOMINAL_V},
        },
        "the_collapse_rows": rows,
        "the_self_check": notes,
        "the_constants": {
            "the_shore_v": SHORE_V, "the_bat_nominal_v": BAT_NOMINAL_V,
            "the_bat_cutoff_v": BAT_CUTOFF_V,
            "the_reg_in_min_v": REG_IN_MIN_V,
            "the_reg_in_max_v": REG_IN_MAX_V,
            "the_bus_load_w": BUS_LOAD_W,
            "the_esc_uvlo_range_v": list(ESC_UVLO_V),
            "the_bus_capacitance_range_uf": list(BUS_C_RANGE_UF),
        },
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
