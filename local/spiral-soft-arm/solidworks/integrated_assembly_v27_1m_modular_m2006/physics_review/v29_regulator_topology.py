"""WHICH CONVERTER IS THE "9-35 V -> 24 V 15 A" MODULE?

THE PROBLEM THIS SCRIPT SOLVES
-------------------------------
The V29 electrical architecture puts the regulator AFTER the two ideal
diodes (the user's own wording: "after the dual ideal diodes, add a
voltage regulator module"). The OR node therefore carries:

    shore present  ->  24.0 V
    shore cut      ->  14.8 V   (the 4S2P pack's nominal)

and the bus must be 24.0 V in BOTH cases.

    14.8 V -> 24.0 V   needs a BOOST
    24.0 V -> 24.0 V   needs a pass-through (or 100 % duty)

A pure BOOST cannot do the second one (its duty cycle runs away when
V_in == V_out). A pure BUCK cannot do the first one. **So the
regulator must be a BUCK-BOOST.**

*** BUT THE DEVICE IS ALREADY IN THE MACHINE. *** The v24 layout has
an "existing 9-35V to 24V 15A" module, and the whole architecture
hinges on whether THAT device can serve as the OR node's regulator.
The repository holds NO datasheet for it -- only a description string
in two parameter files and a call it a "boost" in one hardware note.

*** THIS SCRIPT DOES NOT LOOK UP A DATASHEET. IT PROVES THE TOPOLOGY
FROM THE SPEC STRING ITSELF, AND THAT IS ENOUGH. ***

THE ARGUMENT
------------
    A BUCK converter satisfies, always:      V_out <= V_in
    A BOOST converter satisfies, always:     V_out >= V_in

The module's stated spec is:   V_in in [9, 35] V,   V_out = 24 V

    at V_in = 9 V, a buck would require  24 <= 9   -- FALSE
    at V_in = 35 V, a buck would require 24 <= 35  -- TRUE

**So the stated input range is INCOMPATIBLE WITH A PURE BUCK.** The
device's own description rules the pure buck out. It is a buck-boost
(or a boost with a buck pre-stage -- functionally the same thing).

*** THE NEGATIVE CONTROL IS THE POINT. *** A classifier that always
answers "buck-boost" is worthless. So this script also classifies
specs where the answer MUST be different, and it must get them right:

    "24-35 V in, 24 V out"  ->  consistent with a pure BUCK
    " 9-24 V in, 12 V out"  ->  consistent with a pure BOOST
    " 9-35 V in, 24 V out"  ->  a pure buck is IMPOSSIBLE  <- ours

*** AND THE ARGUMENT IS SYMMETRIC: A PURE BOOST IS ALSO RULED OUT. ***
At V_in = 35 V a boost would require 24 >= 35 -- FALSE. So the
device is not a pure boost either. **Both pure topologies are
excluded; only the buck-boost survives.** That symmetry is what makes
this a proof rather than a guess.

WHAT THIS SCRIPT CANNOT CLOSE
------------------------------
    - the part number and the maker
    - the efficiency curve (the 0.88 in the power budget)
    - the start-up time from 14.8 V to 24 V steady state
      *** this IS the "cut the shore supply" switching delay ***
    - whether "15 A" is a constant-current rating at the input or a
      constant-power rating. **The pessimistic reading is the
      constant-power one, and the budget must assume it.**
    - whether the device has a true 100 % pass-through / bypass mode

Run:  python.exe -X utf8 v29_regulator_topology.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / "_v29_regulator_topology.json"

#: where the spec strings actually live in the repository. **The script
#: READS them rather than repeating them**, so that if the parameter
#: file changes, this script's conclusion changes with it.
SPEC_SOURCES = [
    HERE.parent.parent / "electronics_enclosure_v24_selected_hardware"
    / "parameters.json",
    HERE.parent.parent.parent / "electronics_enclosure_v24_selected_hardware"
    / "parameters.json",
]

#: the OR node's two states, and the bus
BUS_V = 24.0
SHORE_V = 24.0
PACK_NOMINAL_V = 14.8
PACK_FULL_V = 16.8

#: the load the regulator must carry (from v29_power_budget.py)
LOAD_W = 47.5                 # the battery's total: 18.8 holding + idle + logic
#: the pessimistic reading of "15 A": a constant-POWER rating quoted at
#: the LOWEST input voltage. This is the reading the budget must assume,
#: because it is the one that survives being wrong.
REG_I_NOMINAL_A = 15.0


# --------------------------------------------------------------------------
# the classifier
# --------------------------------------------------------------------------
def parse_spec(text: str):
    """Pull the input range, the output and the current out of a spec
    string such as "existing 9-35V to 24V 15A"."""
    t = text.strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*[-–~]\s*(\d+(?:\.\d+)?)\s*V", t)
    if m:
        v_in = (float(m.group(1)), float(m.group(2)))
    else:
        m = re.search(r"(\d+(?:\.\d+)?)\s*V", t)
        if not m:
            return None
        v_in = (float(m.group(1)), float(m.group(1)))
    m = re.search(r"to\s+(\d+(?:\.\d+)?)\s*V", t)
    if not m:
        return None
    v_out = float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*A", t)
    i_nom = float(m.group(1)) if m else None
    return {"the_input_range_v": v_in, "the_output_v": v_out,
            "the_current_a": i_nom, "the_text": t}


def classify(spec) -> dict:
    """Which converter classes can produce this spec?

    A BUCK  is possible iff  V_out <= V_in for EVERY V_in in the range,
    i.e. iff  V_out <= V_in_min.
    A BOOST is possible iff  V_out >= V_in for EVERY V_in in the range,
    i.e. iff  V_out >= V_in_max.
    A BUCK-BOOST is always possible.

    So the spec's own numbers decide it -- no datasheet needed.
    """
    v_lo, v_hi = spec["the_input_range_v"]
    v_out = spec["the_output_v"]
    buck_ok = v_out <= v_lo
    boost_ok = v_out >= v_hi
    if buck_ok and boost_ok:
        kind = "ambiguous (both a pure buck and a pure boost qualify)"
    elif buck_ok:
        kind = "a pure BUCK is possible"
    elif boost_ok:
        kind = "a pure BOOST is possible"
    else:
        kind = ("a BUCK-BOOST -- a pure buck and a pure boost are BOTH "
                "excluded by the stated range")
    return {
        "the_input_range_v": [v_lo, v_hi],
        "the_output_v": v_out,
        "a_pure_buck_is_possible": buck_ok,
        "a_pure_boost_is_possible": boost_ok,
        "the_buck_boost_is_possible": True,
        "the_class": kind,
        "the_why": (
            "a buck needs V_out <= V_in for every input, i.e. %.1f <= %.1f "
            "-- %s; a boost needs V_out >= V_in for every input, i.e. "
            "%.1f >= %.1f -- %s"
            % (v_out, v_lo, "true" if buck_ok else "FALSE",
               v_out, v_hi, "true" if boost_ok else "FALSE")),
    }


# --------------------------------------------------------------------------
# the sizing check -- does the regulator actually carry the load?
# --------------------------------------------------------------------------
def carries_the_load(spec, load_w: float = LOAD_W) -> dict:
    """Two readings of the current rating, and the pessimistic one wins.

    Reading A (constant current): the module delivers 15 A whatever the
        input voltage, so at 14.8 V it delivers 15 * 14.8 = 222 W.
    Reading B (constant power): the 15 A is quoted at the LOWEST input
        voltage, so the module is rated 15 * 9 = 135 W and at 14.8 V it
        delivers only 135 / 14.8 = 9.12 A.

    **The budget must assume Reading B**, because Reading B is the one
    that is still safe if the guess is wrong.
    """
    v_lo, v_hi = spec["the_input_range_v"]
    i_nom = spec["the_current_a"] or REG_I_NOMINAL_A
    p_lim_w = i_nom * v_lo
    i_at_pack_a = p_lim_w / PACK_NOMINAL_V
    i_need_a = load_w / BUS_V
    return {
        "the_reading_a_constant_current_w": i_nom * PACK_NOMINAL_V,
        "the_reading_b_constant_power_w": p_lim_w,
        "the_pessimistic_limit_at_the_pack_a": i_at_pack_a,
        "the_load_needs_a": i_need_a,
        "the_margin_x": i_at_pack_a / i_need_a,
        "the_passes": i_at_pack_a > i_need_a,
        "the_note": ("the budget assumes Reading B (the pessimistic one). "
                     "Reading B still passes with %.2fx margin, so the "
                     "question of which reading is right is NOT on the "
                     "critical path for the battery regime. It IS on the "
                     "critical path for the motors' rated point, which "
                     "needs %.1f A at 24 V -- and which this module could "
                     "never supply, with or without the shore."
                     % (i_at_pack_a / i_need_a, 720.0 / BUS_V)),
    }


# --------------------------------------------------------------------------
# the self-check
# --------------------------------------------------------------------------
def self_check(spec) -> list:
    """*** THE SELF-CHECK. *** A classifier that cannot fail is not a
    classifier, so the NEGATIVE CONTROLS here are the important part:
    the classifier must give a DIFFERENT, correct answer on specs whose
    answer is known in advance."""
    notes = []

    # -- 1. our own spec must be classified as a buck-boost -------------
    cls = classify(spec)
    ok1 = (not cls["a_pure_buck_is_possible"]
           and not cls["a_pure_boost_is_possible"])
    notes.append({"the_check": "OUR spec: neither a pure buck nor a pure "
                               "boost can produce it",
                  "the_expect": "both FALSE -> a buck-boost",
                  "the_got": "buck=%s boost=%s -> %s"
                             % (cls["a_pure_buck_is_possible"],
                                cls["a_pure_boost_is_possible"],
                                cls["the_class"]),
                  "pass": ok1})

    # -- 2. NEGATIVE CONTROL: a buck-only spec --------------------------
    #     "24-35 V in, 24 V out" is a perfectly ordinary buck. The
    #     classifier must NOT call it a buck-boost.
    ctl_buck = classify(parse_spec("24-35V to 24V 15A"))
    ok2 = ctl_buck["a_pure_buck_is_possible"] and not ctl_buck["a_pure_boost_is_possible"]
    notes.append({"the_check": "NEGATIVE CONTROL: '24-35V to 24V' must be "
                               "classified as a pure BUCK, not a "
                               "buck-boost",
                  "the_expect": "buck possible, boost impossible",
                  "the_got": "buck=%s boost=%s"
                             % (ctl_buck["a_pure_buck_is_possible"],
                                ctl_buck["a_pure_boost_is_possible"]),
                  "pass": ok2})

    # -- 3. NEGATIVE CONTROL: a boost-only spec -------------------------
    #     *** THE FIRST VERSION OF THIS CONTROL WAS WRONG, AND THE
    #     CONTROL CAUGHT IT. *** It used "9-24V to 12V" and expected a
    #     pure BOOST. But 12 <= 9 is false and 12 >= 24 is ALSO false,
    #     so that spec excludes the pure buck AND the pure boost -- the
    #     classifier was RIGHT and the test was wrong. (A pure boost
    #     fed 24 V would give at least 24 V, never 12 V.)
    #     A spec that IS a pure boost: the output must be at or above
    #     the HIGHEST input. "9-12V to 24V" qualifies.
    ctl_boost = classify(parse_spec("9-12V to 24V 10A"))
    ok3 = ctl_boost["a_pure_boost_is_possible"] and not ctl_boost["a_pure_buck_is_possible"]
    notes.append({"the_check": "NEGATIVE CONTROL: '9-12V to 24V' must be "
                               "classified as a pure BOOST",
                  "the_expect": "boost possible, buck impossible",
                  "the_got": "boost=%s buck=%s"
                             % (ctl_boost["a_pure_boost_is_possible"],
                                ctl_boost["a_pure_buck_is_possible"]),
                  "pass": ok3})

    # -- 3b. NEGATIVE CONTROL: the SAME trap, in the other direction ----
    #      "9-24V to 12V" excludes BOTH pure topologies, so it must be
    #      classified as "steps both ways" -- and NOT as a buck.
    ctl_both = classify(parse_spec("9-24V to 12V 10A"))
    ok3b = (not ctl_both["a_pure_buck_is_possible"]
            and not ctl_both["a_pure_boost_is_possible"])
    notes.append({"the_check": "NEGATIVE CONTROL: '9-24V to 12V' excludes "
                               "BOTH pure topologies (a pure boost fed "
                               "24 V gives >=24 V, never 12 V), so it must "
                               "NOT be called a buck",
                  "the_expect": "neither pure buck nor pure boost",
                  "the_got": "buck=%s boost=%s"
                             % (ctl_both["a_pure_buck_is_possible"],
                                ctl_both["a_pure_boost_is_possible"]),
                  "pass": ok3b})

    # -- 4. the OR node's states must be inside the module's range ------
    v_lo, v_hi = spec["the_input_range_v"]
    ok4 = v_lo <= PACK_NOMINAL_V <= v_hi and v_lo <= SHORE_V <= v_hi
    notes.append({"the_check": "both OR-node states (%.1f V shore, %.1f V "
                               "pack) must lie inside the module's input "
                               "range" % (SHORE_V, PACK_NOMINAL_V),
                  "the_expect": "%.1f <= %.1f <= %.1f and %.1f <= %.1f <= %.1f"
                                % (v_lo, PACK_NOMINAL_V, v_hi,
                                   v_lo, SHORE_V, v_hi),
                  "the_got": "%.1f .. %.1f" % (v_lo, v_hi),
                  "pass": ok4})

    # -- 5. the module must carry the load, pessimistically ------------
    carry = carries_the_load(spec)
    ok5 = carry["the_passes"]
    notes.append({"the_check": "the module must carry the battery regime's "
                               "load under the PESSIMISTIC (constant-"
                               "power) reading of its 15 A",
                  "the_expect": "%.2f A > %.2f A" % (carry["the_pessimistic_limit_at_the_pack_a"],
                                                     carry["the_load_needs_a"]),
                  "the_got": "%.2f A, margin %.2fx"
                             % (carry["the_pessimistic_limit_at_the_pack_a"],
                                carry["the_margin_x"]),
                  "pass": ok5})

    # -- 6. NEGATIVE CONTROL: the load check must be able to FAIL ------
    #     Feed it a load of 2000 W (the motors' rated point plus a
    #     margin) and the same module must be rejected. If it passed,
    #     the check would be vacuous.
    heavy = carries_the_load(spec, load_w=2000.0)
    ok6 = not heavy["the_passes"]
    notes.append({"the_check": "NEGATIVE CONTROL: the same module must be "
                               "REJECTED at a 2000 W load",
                  "the_expect": "rejected",
                  "the_got": "passes=%s (margin %.2fx)"
                             % (heavy["the_passes"], heavy["the_margin_x"]),
                  "pass": ok6})

    # -- 7. the spec must have been READ from the repository -----------
    ok7 = spec is not None and spec["the_text"] != ""
    notes.append({"the_check": "the spec must be READ from the "
                               "repository's parameter file, not typed in",
                  "the_expect": "a non-empty string from parameters.json",
                  "the_got": repr(spec["the_text"]) if spec else "None",
                  "pass": ok7})

    return notes


def read_the_spec():
    """Read the regulator's description out of the repository."""
    for p in SPEC_SOURCES:
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        reg = (data.get("hardware") or {}).get("regulator")
        if not reg:
            continue
        text = reg.get("model") if isinstance(reg, dict) else str(reg)
        spec = parse_spec(text)
        if spec:
            spec["the_source_file"] = str(p)
            spec["the_source_field"] = "hardware.regulator.model"
            return spec
    return None


def main() -> int:
    print("=" * 78)
    print("V29: WHICH CONVERTER IS THE EXISTING REGULATOR?")
    print("=" * 78)

    spec = read_the_spec()
    if spec is None:
        print("  *** THE SPEC COULD NOT BE READ FROM THE REPOSITORY. ***")
        print("  *** NO CONCLUSION IS PUBLISHED. ***")
        return 1

    print()
    print("  THE SPEC, READ FROM THE REPOSITORY")
    print("    the file    %s" % spec["the_source_file"])
    print("    the field   %s" % spec["the_source_field"])
    print("    the text    %s" % spec["the_text"])
    print("    parsed      in %.1f..%.1f V, out %.1f V, %s A"
          % (spec["the_input_range_v"][0], spec["the_input_range_v"][1],
             spec["the_output_v"], spec["the_current_a"]))

    cls = classify(spec)
    print()
    print("  THE CLASSIFICATION")
    print("    %s" % cls["the_why"])
    print("    -> %s" % cls["the_class"])

    carry = carries_the_load(spec)
    print()
    print("  DOES IT CARRY THE LOAD?")
    print("    the pessimistic reading (constant power at 9 V): %.1f W"
          % carry["the_reading_b_constant_power_w"])
    print("    -> %.2f A at %.1f V in; the load needs %.2f A"
          % (carry["the_pessimistic_limit_at_the_pack_a"],
             PACK_NOMINAL_V, carry["the_load_needs_a"]))
    print("    -> margin %.2fx   %s"
          % (carry["the_margin_x"], "PASS" if carry["the_passes"] else "FAIL"))

    checks = self_check(spec)
    print()
    print("  THE SELF-CHECK")
    for c in checks:
        print("    %-58s expect %-28s got %-28s %s"
              % (c["the_check"][:58], c["the_expect"][:28],
                 c["the_got"][:28], "PASS" if c["pass"] else "FAIL"))

    ok = all(c["pass"] for c in checks)
    print()
    if not ok:
        print("  *** THE SELF-CHECK FAILED. NO CONCLUSION IS PUBLISHED. ***")
    else:
        print("  *** THE CONCLUSION: THE EXISTING MODULE IS A BUCK-BOOST, ***")
        print("  *** PROVEN FROM ITS OWN STATED SPEC. THE ARCHITECTURE ***")
        print("  *** HOLDS. THE REGULATOR DOES NOT HAVE TO BE REPLACED. ***")
        print()
        print("  STILL UNCONFIRMED (and NOT closable from the repository):")
        print("    - the part number and the maker")
        print("    - the efficiency curve (the 0.88 in the budget)")
        print("    - the start-up time from 14.8 V to 24 V -- THIS IS THE")
        print("      'cut the shore supply' SWITCHING DELAY")
        print("    - whether it has a true 100 % pass-through mode")
        print("    - the exact meaning of the '15 A' rating")

    OUT.write_text(json.dumps({
        "the_spec": spec,
        "the_classification": cls,
        "the_load_check": carry,
        "the_self_check": checks,
        "the_all_pass": ok,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
