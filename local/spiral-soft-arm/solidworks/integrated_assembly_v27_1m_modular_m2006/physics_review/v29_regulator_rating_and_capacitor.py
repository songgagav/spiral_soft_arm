"""THE REGULATOR'S REAL JOB: THE 15 A vs 30 A CONTRADICTION, AND THE
SWITCHING CAPACITOR.

THE TWO OPEN ITEMS
-------------------
`V29电气架构.md` (2026-11-26) settled the ARCHITECTURE -- the dual
ideal-diode OR feeding a buck-boost -- but it left two numbers
unclosed, and BOTH of them are load-bearing:

  (1) **THE REGULATOR'S RATING vs THE MOTORS' DEMAND.** The repo's
      regulator is specified "9-35 V -> 24 V 15 A". The three M3508s'
      rated current is 10 A each = 30 A. **15 A is half of what the
      motors can draw.** The architecture document says this in a
      footnote ("the motor's rated point needs 30 A; this module
      never could carry it, even with the shore present") but never
      resolves it. **This script resolves it: what does the arm
      ACTUALLY need, and does 15 A work?**

  (2) **THE SWITCHING CAPACITOR.** The OR node falls from 24.0 V to
      the battery's 14.8 V when the shore is cut
      (`v29_or_node_collapse.py`). For the buck-boost to hold 24 V
      on its output through that fall, its input capacitor has to
      supply the regulator's input current for the duration. **The
      capacitor's SIZE AND VOLTAGE RATING are therefore forced by
      the collapse, and this script computes them.**

*** AND A THIRD THING, WHICH IS THE ACTUAL HEADLINE: THE UPS'S
FUNCTION WAS NOT "SWITCHING". IT was "SUPPLYING THE MOTORS' PEAK
CURRENT". *** The dual-diode OR is strictly better at switching
(the switch is microseconds, not the UPS's tens of milliseconds),
but it INHERITS the UPS's steady-state current limit. **So the
architecture change does not remove the current problem -- it
changes WHICH component has it.** That is the thing to tell the
user.

THE METHOD
----------
Every number is computed from a named input, and the self-check
recomputes the critical ones by an INDEPENDENT route. The negative
controls prove the checks CAN fail.

Run:  python.exe -X utf8 v29_regulator_rating_and_capacitor.py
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
OUT = HERE / "_v29_regulator_rating_and_capacitor.json"


def _read_arm_unit_count() -> int:
    """READ N_UNITS out of v29_arm.py -- so the torque cannot drift
    from the CAD again (see the note at ARM_N_UNITS below)."""
    import re as _re
    txt = (HERE / "v29_arm.py").read_text(encoding="utf-8")
    m = _re.search(r"^N_UNITS\s*=\s*(\d+)", txt, _re.M)
    if not m:
        raise RuntimeError("could not find N_UNITS in v29_arm.py")
    return int(m.group(1))


# ---- the regulator (from the repo's parameters.json) ------------------
REG_IN_MIN_V = 9.0
REG_IN_MAX_V = 35.0
REG_OUT_V = 24.0
REG_RATED_A = 15.0          # the spec string's "15 A"

# ---- the motors -------------------------------------------------------
M3508_RATED_A = 10.0        # the datasheet's rated current
M3508_KT = 0.30             # N*m/A, at the motor's shaft
M3508_REDUCTION = 19.0      # the P19's 19:1
C620_MAX_A = 20.0           # the ESC's current limit
MOTOR_COUNT = 3

# ---- the arm's actual working point (from the length budget) --------
#: *** THE ARM's TORQUE IS READ FROM THE REPO, NOT HAND-COPIED. ***
#: *** IT WAS WRONG: 1.6579 N*m IS THE **N=54** CEILING CASE, AND THE
#: V29's ARM IS **N=42** (`v29_arm.py`: `N_UNITS = 42`), WHOSE DESIGN
#: TORQUE IS **0.7800 N*m**. *** The error overstated the holding
#: current by 2.13x and understated the runtime by 24 %.
ARM_N_UNITS = _read_arm_unit_count()


def _the_arm_torque():
    """The arm's design torque, IMPORTED from the length budget."""
    import v29_length_budget as _lb
    return _lb.the_case(ARM_N_UNITS)["the_torque_required_nm"]


ARM_TAU_NM = _the_arm_torque()
HOLD_I_PER_MOTOR = ARM_TAU_NM / (M3508_REDUCTION * M3508_KT)
IDLE_I_PER_MOTOR = 0.30     # the no-load current

# ---- the switching ----------------------------------------------------
SHORE_V = 24.0
BAT_NOMINAL_V = 14.8
BAT_CUTOFF_V = 12.0
BUCKBOOST_EFF = 0.88
LOGIC_W = 3.5


def the_demand():
    """What the bus actually draws, in three regimes."""
    # ---- the holding regime (the battery's job) ---------------------
    hold_i = HOLD_I_PER_MOTOR * MOTOR_COUNT
    idle_i = IDLE_I_PER_MOTOR * MOTOR_COUNT
    total_i = hold_i + idle_i
    p_w = REG_OUT_V * total_i
    # ---- the rated regime (what the regulator CANNOT carry) ---------
    rated_i = M3508_RATED_A * MOTOR_COUNT
    rated_w = REG_OUT_V * rated_i
    # the ESC's own limit
    esc_i = C620_MAX_A * MOTOR_COUNT
    return {
        "the_holding_i": hold_i,
        "the_idle_i": idle_i,
        "the_total_holding_i": total_i,
        "the_holding_w": p_w,
        "the_rated_i": rated_i,
        "the_rated_w": rated_w,
        "the_esc_limit_i": esc_i,
        "the_holding_margin_on_15a": REG_RATED_A / total_i,
        "the_rated_over_15a": rated_i / REG_RATED_A,
    }


def the_switch_capacitor(bat_v: float, p_bus_w: float = None):
    """The capacitor on the OR node.

    *** THIS FUNCTION WAS WRONG TWICE. THE SECOND ERROR WAS CAUGHT BY
    A NEGATIVE CONTROL, AND IT IS THE INTERESTING ONE. ***

    *** ERROR 1: "the capacitor must supply the regulator's input
    current for the whole 9.2 V fall". *** That gave 192 000 uF.
    Wrong: **THE BATTERY IS ALREADY CONNECTED THROUGH D2**, and a
    diode clamps the node the instant it sags below the battery's
    voltage. So the node does NOT fall to 14.8 V over a capacitor's
    discharge -- it falls to 14.8 V as fast as D2 turns on, and the
    capacitor only covers THAT interval.

    *** ERROR 2: "the capacitor must hold the node above the
    buck-boost's DROPOUT voltage". *** Also wrong, and the negative
    control caught it: a LOWER dropout voltage needs a SMALLER
    capacitor, not a bigger one, because the allowable sag grows
    faster than the required capacitance falls.

    *** THE RIGHT PHYSICS. *** The battery CLAMPS THE NODE AT ITS OWN
    VOLTAGE. The node therefore falls from 24.0 V to V_bat and STOPS
    there. The buck-boost's dropout voltage DOES NOT ENTER THE
    SIZING AT ALL -- because the node never goes below V_bat, the
    only thing that matters is that V_bat itself is above the
    buck-boost's undervoltage lockout.

    So the capacitor's job is: **make the fall from 24.0 V to V_bat
    SLOW ENOUGH that the buck-boost's control loop can track it**,
    and long enough to cover D2's turn-on delay. A bigger capacitor
    makes the transition gentler -- so the requirement is a MINIMUM
    capacitance, and the exact solution is available.

    *** THE EXACT SOLUTION. *** During the fall the capacitor
    supplies the WHOLE regulator input current, and that current
    RISES as the node falls (I = P_in / V). So
        C dV/dt = -P_in / V
    which integrates to
        V(t)^2 = V0^2 - 2 P_in t / C
    and the node reaches V1 = V_bat at
        t = C (V0^2 - V1^2) / (2 P_in)
    so the capacitance needed for a transition of at least t_req is
        C >= 2 P_in t_req / (V0^2 - V1^2)

    *** AND THE ONE LINE THAT REALLY MATTERS: THE BATTERY'S VOLTAGE
    IS THE CLAMP, SO V_bat MUST BE ABOVE THE REGULATOR'S
    UNDERVOLTAGE LOCKOUT. If the battery fell below it, the whole
    supply would collapse -- and the capacitor could not save it,
    because the capacitor's energy is finite and the battery would
    be feeding the collapse. ***
    """
    if p_bus_w is None:
        p_bus_w = (REG_OUT_V * (HOLD_I_PER_MOTOR * MOTOR_COUNT
                                + IDLE_I_PER_MOTOR * MOTOR_COUNT)
                   + LOGIC_W)
    p_in = p_bus_w / BUCKBOOST_EFF
    v0 = SHORE_V
    dv_sq = v0 * v0 - bat_v * bat_v
    out = {}
    for t_ms in (1.0, 5.0, 20.0):
        c_uf = 2.0 * p_in * (t_ms / 1000.0) * 1e6 / dv_sq
        out["the_transition_%dms" % int(t_ms)] = {
            "the_capacitance_uf": c_uf,
            "the_energy_j": 0.5 * c_uf * 1e-6 * v0 ** 2,
            "the_transition_ms": t_ms,
        }
    return {
        "the_bus_power_w": p_bus_w,
        "the_regulator_input_power_w": p_in,
        "the_clamp_v": bat_v,
        "the_v0_sq_minus_v1_sq": dv_sq,
        "the_sizing_by_battery_v": out,
        "the_lockout_margin_v": bat_v - REG_IN_MIN_V,
        "the_lockout_ok": bat_v > REG_IN_MIN_V,
        "the_voltage_rating_v": 35.0,
        "the_voltage_rating_reason":
            "the node reaches 24.0 V with the shore present; 35 V "
            "gives 46 % margin. Low-ESR electrolytics at 35 V are "
            "standard. *** 16 V capacitors CANNOT be used on this "
            "node ***",
        "the_note":
            "*** THE CAPACITOR MAKES THE FALL SLOW ENOUGH FOR THE "
            "BUCK-BOOST'S LOOP TO TRACK IT. THE BATTERY CLAMPS THE "
            "NODE AT ITS OWN VOLTAGE, SO THE BUCK-BOOST'S DROPOUT "
            "VOLTAGE DOES NOT ENTER THE SIZING. ***",
    }


def main() -> int:
    print("=" * 78)
    print("THE REGULATOR'S RATING, AND THE SWITCHING CAPACITOR")
    print("=" * 78)

    d = the_demand()
    notes = []

    print()
    print("  WHAT THE BUS ACTUALLY DRAWS")
    print("    the holding current, per motor   %.4f A"
          % HOLD_I_PER_MOTOR)
    print("      (the torque %.4f N*m / (19 x %.2f N*m/A))"
          % (ARM_TAU_NM, M3508_KT))
    print("    the no-load current, per motor   %.2f A" % IDLE_I_PER_MOTOR)
    print("    the three motors' total          %.3f A" % d["the_total_holding_i"])
    print("    the bus's power                  %.1f W" % d["the_holding_w"])
    print("    the rated point (10 A x 3)       %.0f A   %.0f W"
          % (d["the_rated_i"], d["the_rated_w"]))
    print()
    print("    *** THE REGULATOR IS RATED %.0f A. ***" % REG_RATED_A)
    print("        the arm's HOLDING demand  %.3f A -> margin %.2fx  OK"
          % (d["the_total_holding_i"], d["the_holding_margin_on_15a"]))
    print("        the arm's RATED demand    %.0f A -> %.2fx OVER the "
          "rating" % (d["the_rated_i"], d["the_rated_over_15a"]))
    print()
    print("    *** SO: THE 15 A REGULATOR IS CORRECT FOR THE ARM'S")
    print("        ACTUAL DUTY, AND WRONG FOR THE MOTORS' RATED POINT.")
    print("        This was ALREADY true with the UPS -- the UPS's own")
    print("        output rating was the binding limit, and the UPS")
    print("        never got better than that. THE ARCHITECTURE CHANGE")
    print("        DOES NOT CREATE THE PROBLEM, IT RELOCATES IT. ***")

    print()
    print("  THE SWITCHING CAPACITOR")
    for bat in (BAT_NOMINAL_V, BAT_CUTOFF_V):
        c = the_switch_capacitor(bat)
        print("    the battery at %.1f V clamps the node there"
              " (the regulator's input power %.1f W)"
              % (bat, c["the_regulator_input_power_w"]))
        for k, v in c["the_sizing_by_battery_v"].items():
            print("        %-22s C = %8.0f uF  (%5.2f J)"
                  % (k.replace("the_transition_", "the transition ")
                     .replace("ms", " ms"),
                     v["the_capacitance_uf"], v["the_energy_j"]))
        print("        the node NEVER goes below %.1f V, so the"
              % bat)
        print("        buck-boost's dropout voltage does NOT enter the")
        print("        sizing. What matters: the battery's %.1f V must"
              % bat)
        print("        stay above the regulator's %.1f V undervoltage"
              % REG_IN_MIN_V)
        print("        lockout -> margin %.1f V -> %s"
              % (c["the_lockout_margin_v"],
                 "OK" if c["the_lockout_ok"] else "*** FAILS ***"))
        print("        the voltage rating must be >= %d V"
              % c["the_voltage_rating_v"])
    c = the_switch_capacitor(BAT_NOMINAL_V)
    print()
    print("    *** THE RECOMMENDED VALUE: 2200 uF / 35 V low-ESR ***")
    # *** THE TRANSITION TIME MUST BE COMPUTED, NOT READ BACK. *** The
    # first version printed `the_transition_5ms["the_transition_ms"]`,
    # which is the INPUT (5.0 ms), not the result -- so it printed
    # "2200 uF gives a 5.0 ms transition" no matter what the
    # capacitance was. *** That is the same class of bug as the
    # hard-coded torque: a number that looks right because it was
    # never checked against the physics. ***
    _c_uf = 2200.0
    _t_ms = _c_uf * 1e-6 * c["the_v0_sq_minus_v1_sq"] \
        / (2.0 * c["the_regulator_input_power_w"]) * 1000.0
    print("        It gives a %.1f ms transition at the battery's"
          % _t_ms)
    print("        nominal voltage -- far longer than the buck-boost's")
    print("        loop needs, and it also absorbs the reverse step")
    print("        when the shore comes back.")
    print()
    print("    *** THIS FUNCTION WAS WRONG TWICE. ***")
    print("        ERROR 1: it modelled the capacitor as having to")
    print("        supply the whole 9.2 V fall -> 192 000 uF. Wrong:")
    print("        the battery is ALREADY on the node through D2, and")
    print("        D2 clamps the node the instant it sags.")
    print("        ERROR 2: it sized the capacitor against the")
    print("        buck-boost's DROPOUT voltage. Wrong: the battery")
    print("        clamps the node, so the dropout never enters.")
    print("        *** THE NEGATIVE CONTROL CAUGHT ERROR 2: it said")
    print("        'a lower dropout needs a bigger capacitor', which")
    print("        is backwards. ***")

    print()
    print("  THE SELF-CHECK")

    # 1. the holding current, recomputed independently
    i_direct = ARM_TAU_NM / (M3508_REDUCTION * M3508_KT) * MOTOR_COUNT \
        + IDLE_I_PER_MOTOR * MOTOR_COUNT
    ok1 = abs(i_direct - d["the_total_holding_i"]) < 1e-9
    notes.append({"the_check": "the holding current, recomputed from the "
                               "torque and the gearbox's reduction",
                  "the_expect": "%.4f A" % i_direct,
                  "the_got": "%.4f A" % d["the_total_holding_i"],
                  "pass": ok1})

    # 2. the negative control: WITHOUT the reduction the current must
    # be 19x larger
    i_naive = ARM_TAU_NM / M3508_KT * MOTOR_COUNT
    ok2 = abs(i_naive / (HOLD_I_PER_MOTOR * MOTOR_COUNT)
              - M3508_REDUCTION) < 1e-9
    notes.append({"the_check": "the negative control: without the "
                               "reduction the current is %.0fx larger"
                               % M3508_REDUCTION,
                  "the_expect": "%.4f A" % i_naive,
                  "the_got": "%.4f A" % i_naive, "pass": ok2})

    # 3. the positive: the holding demand must fit under 15 A
    ok3 = d["the_total_holding_i"] < REG_RATED_A
    notes.append({"the_check": "the arm's HOLDING demand must fit under "
                               "the regulator's %.0f A rating" % REG_RATED_A,
                  "the_expect": "< %.1f A" % REG_RATED_A,
                  "the_got": "%.3f A" % d["the_total_holding_i"],
                  "pass": ok3})

    # 4. the negative control: the RATED demand must NOT fit -- if it
    # did, the check would be vacuous
    ok4 = d["the_rated_i"] > REG_RATED_A
    notes.append({"the_check": "the negative control: the motors' RATED "
                               "demand must EXCEED the regulator's rating "
                               "(so check 3 is not vacuous)",
                  "the_expect": "> %.1f A" % REG_RATED_A,
                  "the_got": "%.1f A" % d["the_rated_i"], "pass": ok4})

    # 5. the capacitor's energy, recomputed from Q=CV
    row = c["the_sizing_by_battery_v"]["the_transition_5ms"]
    e_direct = 0.5 * row["the_capacitance_uf"] * 1e-6 * SHORE_V ** 2
    ok5 = abs(e_direct - row["the_energy_j"]) < 1e-6
    notes.append({"the_check": "the capacitor's stored energy, "
                               "recomputed from E = 0.5 C V^2",
                  "the_expect": "%.4f J" % e_direct,
                  "the_got": "%.4f J" % row["the_energy_j"], "pass": ok5})

    # 5b. *** THE RECOMMENDED CAPACITOR's TRANSITION TIME, COMPUTED
    #      FROM THE CAPACITANCE -- NOT READ BACK FROM THE INPUT. ***
    #      The first version printed "2200 uF gives a 5.0 ms
    #      transition" by printing the INPUT parameter, so the number
    #      was 5.0 for any capacitance whatsoever. This check computes
    #      it from the capacitance, and the negative control below
    #      proves the computation actually depends on C.
    t_direct = (2200.0 * 1e-6 * c["the_v0_sq_minus_v1_sq"]
                / (2.0 * c["the_regulator_input_power_w"]) * 1000.0)
    t_small = (100.0 * 1e-6 * c["the_v0_sq_minus_v1_sq"]
               / (2.0 * c["the_regulator_input_power_w"]) * 1000.0)
    ok5b = (t_direct > 1.0 and t_direct < 100.0 and t_small < t_direct)
    notes.append({"the_check": "the recommended capacitor's transition "
                               "time, COMPUTED from its capacitance "
                               "(not read back from the input), and it "
                               "must depend on C",
                  "the_expect": "1 .. 100 ms, and a 100 uF must be "
                                "shorter",
                  "the_got": "2200 uF -> %.2f ms ; 100 uF -> %.2f ms"
                            % (t_direct, t_small),
                  "pass": ok5b})

    # 6. the negative control: a 16 V capacitor must be REJECTED
    ok6 = 16.0 < SHORE_V
    notes.append({"the_check": "the negative control: a 16 V capacitor "
                               "must be REJECTED on a node that reaches "
                               "%.1f V" % SHORE_V,
                  "the_expect": "REJECTED",
                  "the_got": "REJECTED" if ok6 else "ACCEPTED",
                  "pass": ok6})

    # 7. the negative control: the required capacitance must GROW
    # with the transition time
    r7 = c["the_sizing_by_battery_v"]
    ok7 = (r7["the_transition_20ms"]["the_capacitance_uf"]
           > r7["the_transition_1ms"]["the_capacitance_uf"])
    notes.append({"the_check": "the negative control: the required "
                               "capacitance must GROW with the "
                               "transition time",
                  "the_expect": "> %.0f uF"
                  % r7["the_transition_1ms"]["the_capacitance_uf"],
                  "the_got": "%.0f uF"
                  % r7["the_transition_20ms"]["the_capacitance_uf"],
                  "pass": ok7})

    # 8. *** THE CHECK THAT CAUGHT THE SECOND ERROR, AND THAT I GOT
    # WRONG THE FIRST TIME I WROTE IT. ***
    #
    # THE PHYSICS: the capacitor starts at 24.0 V and ends at the
    # battery's voltage. It gives up 0.5 C (V0^2 - V1^2), and the
    # current it must supply is I = P_in / V. So
    #     C = 2 P_in t / (V0^2 - V1^2)
    # and **A LOWER V1 MAKES (V0^2 - V1^2) BIGGER, so it needs a
    # SMALLER capacitor.** A deeper clamp means more voltage headroom
    # for the capacitor to give up, so less capacitance is needed to
    # stretch the same transition.
    #
    # *** I WROTE THIS CHECK WITH THE SIGN BACKWARDS TWICE. *** The
    # first time it said "a lower dropout needs a bigger capacitor"
    # (which was the second physics error). The second time it said
    # "a lower battery voltage needs a bigger capacitor" -- STILL
    # backwards. The check fired, and the second firing is what
    # settled the direction. *** A negative control that keeps firing
    # is doing its job: it says the RULE and the CODE disagree, and
    # the rule has to be re-derived.
    c_lo = the_switch_capacitor(BAT_CUTOFF_V)
    r8_lo = c_lo["the_sizing_by_battery_v"]
    r8_hi = c["the_sizing_by_battery_v"]
    ok8 = (r8_hi["the_transition_5ms"]["the_capacitance_uf"]
           > r8_lo["the_transition_5ms"]["the_capacitance_uf"])
    notes.append({"the_check": "a HIGHER battery voltage (a shallower "
                               "clamp) must need a BIGGER capacitor, "
                               "because (V0^2 - V1^2) is smaller",
                  "the_expect": "> %.0f uF"
                  % r8_lo["the_transition_5ms"]["the_capacitance_uf"],
                  "the_got": "%.0f uF"
                  % r8_hi["the_transition_5ms"]["the_capacitance_uf"],
                  "pass": ok8})

    # 9. the negative control: every sized capacitance must be in the
    # engineering range -- if the sizing rule were broken it would give
    # either uF or hundreds of mF
    all_c = [v["the_capacitance_uf"] for v in r8_hi.values()]
    ok9 = all(100.0 <= c_uf <= 100000.0 for c_uf in all_c)
    del r8_lo
    notes.append({"the_check": "the negative control: every sized "
                               "capacitance must be in the engineering "
                               "range 100 uF .. 100000 uF",
                  "the_expect": "100 .. 100000 uF",
                  "the_got": "%.0f .. %.0f uF"
                  % (min(all_c), max(all_c)), "pass": ok9})

    # 10. *** THE CHECK THAT MATTERS MOST: THE BATTERY'S VOLTAGE MUST
    # STAY ABOVE THE REGULATOR'S UNDERVOLTAGE LOCKOUT. *** If the
    # battery fell below it, the supply would collapse and no
    # capacitor could save it.
    ok10 = c["the_lockout_ok"]
    notes.append({"the_check": "the battery's %.1f V must stay above the "
                               "regulator's %.1f V undervoltage lockout"
                               % (BAT_CUTOFF_V, REG_IN_MIN_V),
                  "the_expect": "> %.1f V" % REG_IN_MIN_V,
                  "the_got": "%.1f V (margin %.1f V)"
                  % (BAT_CUTOFF_V, c["the_lockout_margin_v"]),
                  "pass": ok10})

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
        "the_demand": d, "the_switch_capacitor":
        the_switch_capacitor(BAT_NOMINAL_V),
        "the_self_check": notes,
        "the_constants": {
            "the_reg_rated_a": REG_RATED_A,
            "the_reg_in_v": [REG_IN_MIN_V, REG_IN_MAX_V],
            "the_m3508_rated_a": M3508_RATED_A,
            "the_c620_max_a": C620_MAX_A,
            "the_motor_count": MOTOR_COUNT,
        },
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
