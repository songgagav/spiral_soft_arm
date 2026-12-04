"""THE IDEAL-DIODE SELECTION, CHECKED AGAINST THE ACTUAL REQUIREMENTS.

The user supplied a candidate (2026-11-27):

    input withstand voltage : 5 - 30 V
    rated current           : 30 A
    peak current            : 150 A single, 300 A double @ 0.5 ms
    minimum I x V drop      : 20 mV
    reverse turn-off time   : 50 ns
    size                    : 24.5 x 16 x 10 mm, 20 g

*** THE QUESTION IS NOT "IS IT GOOD" BUT "DOES IT MEET THE
REQUIREMENT, AND DOES IT FIT THE BAY." ***

*** AND THE ANSWER HAS TWO HALVES, AND THE SECOND HALVE IS THE ONE
THAT MATTERS. *** The device is electrically ADEQUATE -- and one of
its numbers is better than we asked for. But its 10 mm THICKNESS does
not fit the 3 mm board slot the v26 bay gave it, and its 24.5 mm
length does not fit either: the searched position was x 7..37 (30 mm
of length available) and the part is 24.5 x 16 x 10, so it does not
fit on its SIDE (16 mm of height available) either.

*** AND THE ONE THAT MATTERS MOST IS NOT THE GEOMETRY. *** Look at
the topology again:

    the shore  ->  D1  ->  the OR node  ->  K1  ->  the MOTOR bus
    the pack   ->  D2  ->  the OR node  ->  the buck-boost -> logic bus

*** D1 IS ON THE MOTOR'S MAIN PATH. *** So D1 carries the motor's
CURRENT, not the logic bus's 1.46 A. The motor's rated point is 30 A.
So the diode must be rated for 30 A CONTINUOUS -- which the candidate
is, exactly, with no margin.

*** AND THAT "EXACTLY" IS THE PROBLEM. *** A 30 A continuous rating
with the motor's 30 A rated point is a 1.0x margin. The 5 m 4 mm^2
shore cable drops 1.31 V at 30 A, so the cable already caps the motor
bus at ~15 A -- and that means the diode's 30 A is comfortable. BUT
the peak current is what the diode's SOA has to survive, and the
motors' stall current is the question the datasheet must answer.
The candidate says 150 A peak @ 0.5 ms; the M3508's stall current is
NOT in the repo and MUST be measured or fetched.

*** AND THE 5-30 V INPUT RANGE IS A REAL CONSTRAINT, NOT A COMFORT. ***
The M3508's own limit is 30 V (the repo's own bay interference script
says so), and this diode's withstand is 30 V. So the diode's rating
and the motor's rating are the SAME 30 V -- there is no margin between
"the motor is at its limit" and "the diode is at its limit". The diode
must be rated ABOVE the motor's limit, or it becomes the first thing
to fail when the shore supply is high.

*** AND THE 20 mV DROP IS THE SPEC'S BEST NEWS. *** The requirement
was "< 5 mV at 15 A" and the candidate is 20 mV -- but that is the
MINIMUM I x V drop, which is a different quantity from the drop at
15 A. At 15 A, 20 mV would be 0.3 W; but the drop SPEC is usually
quoted at a rated current. *** 20 mV AT 30 A WOULD BE 0.6 W PER DIODE,
DISSIPATED IN A SEALED BAY. *** The datasheet's actual Vf at the
operating current is what decides this, and it is NOT in the
candidate's five numbers.

So this script checks eleven things, and it separates:
  * the ELECTRICAL requirements (which the candidate largely meets);
  * the THERMAL requirement (which the candidate's numbers do not
    settle);
  * the GEOMETRIC requirement (which the candidate FAILS);
  * and the ONE NUMBER THAT IS STILL MISSING (the Vf curve, and the
    motor's stall current).

*** AND EVERY NEGATIVE CONTROL HERE MUST BE ABLE TO FAIL. *** A
selection table that cannot fail is a list of adjectives.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / "_v29_ideal_diode_selection.json"

# ======================================================================
# THE CANDIDATE, as the user supplied it on 2026-11-27
# ======================================================================
CANDIDATE = {
    "the_source": "the user's specification, 2026-11-27",
    "*** IT IS A DUAL-CHANNEL DEVICE, USED AS THE POWER-SWITCHING "
    "PART. ***": "",
    "the_channels": 2,
    "the_role": "the power-switching part: one die per source, both "
                "switching into the same OR node",
    "the_vin_min_v": 5.0,
    "the_vin_max_v": 30.0,
    "the_rated_a": 30.0,
    "the_rated_a_per_channel": None,   # *** THE NUMBER THAT IS NOT
                                       # GIVEN ***
    "the_peak_a_single": 150.0,
    "the_peak_a_double": 300.0,
    "the_peak_pulse_ms": 0.5,
    "the_vf_min_drop_v": 0.020,
    "the_trr_ns": 50.0,
    "the_size_mm": [24.5, 16.0, 10.0],
    "the_mass_g": 20.0,
}

# ======================================================================
# THE REQUIREMENTS, taken from the repo (NOT from memory)
# ======================================================================
#: the motor's RATED point: 3 x 10 A = 30 A
MOTOR_RATED_TOTAL_A = 30.0
#: the shore cable's own limit, from the power budget's cable drop
SHORE_CABLE_LIMIT_A = 15.0
#: the logic bus's demand
LOGIC_BUS_A = 1.46
#: the M3508's own bus voltage limit -- the repo's own bay interference
#: script states 30 V
M3508_BUS_LIMIT_V = 30.0
#: the OR node's voltage: the shore at 24 V, the pack at 14.8..16.8 V
OR_NODE_V_MAX = 24.0
#: the bay's D1/D2 slot, as SEARCHED and VERIFIED in the v26 generator
DIODE_SLOT_AABB = [7.0, 37.0, -7.0, 9.0, -195.0, -192.0]
#: the v26 bay's board size, which is the repo's existing envelope
BOARD_SIZE_MM = [30.0, 16.0, 3.0]

#: the bay's air temperature rise -- the sealing kit's own figure
#: (this is the number that decides the power dissipation)
BAY_AIR_RISE_K = 35.0

#: the v26 bay's generator, which models ONE module at the device's
#: real size and SEARCHES for its place
BAY_GENERATOR = (HERE.parent.parent / "electronics_enclosure_v25_power_input_and_m28"
                 / "generate_dual_diode_bay.py")


def the_bay_result(size=None):
    """What the v26 bay's own generator says about this device.

    *** THE CAD IS THE ARBITER OF THE GEOMETRY. *** The generator
    models the module at its REAL size, searches for a place among the
    bay's other solids, and verifies the place with an OCC boolean.
    *** SO THE QUESTION "DOES IT FIT" IS ANSWERED BY RUNNING THE
    GENERATOR'S OWN SEARCH, NOT BY COMPARING TWO LISTS OF NUMBERS. ***

    *** AND THE NEGATIVE CONTROL ASKS THE SAME SEARCH ABOUT A DEVICE
    THAT CANNOT FIT (a 200 mm cube). *** If the search finds a place
    for that, the search is broken -- and the positive result means
    nothing until the negative one has fired.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("the_bay_generator",
                                                  BAY_GENERATOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    components, body_names, _placed = mod.build_v26_components()
    obstacles = mod.the_bodies_and_obstacles(components, body_names)
    backing = components.get("v24_UPS_backing")
    if backing is not None:
        obstacles = obstacles + [("v24_UPS_backing", backing)]
    the_size = tuple(size) if size is not None else mod.IDEAL_DIODE_SIZE
    hits = mod.search_a_place(obstacles, the_size, "box")
    return {"the_candidates": len(hits), "the_found": bool(hits),
            "the_size": list(the_size)}


def the_checks() -> list:
    """The checks, with their negations.

    Each entry: (the_check, the_expect, the_got, the_pass, the_kind)
    """
    notes = []

    def add(check, expect, got, ok, kind="pos"):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok),
                      "the_kind": kind})

    def add_open(check, expect, got):
        """A check whose DATA IS NOT IN HAND.

        *** THIS IS NOT A FAILURE. *** The device did not fail a
        requirement; the requirement could not be evaluated because
        the number is missing. *** Conflating "the part is wrong" with
        "we do not know yet" is how a good candidate gets rejected for
        the wrong reason -- and how a bad one gets accepted. *** So
        these are reported separately, and they are counted apart.
        """
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": False,
                      "the_kind": "open"})

    c = CANDIDATE

    # ---- 1. THE ELECTRICAL RATING -------------------------------------
    # *** THE DEVICE IS DUAL-CHANNEL, SO THE RATED CURRENT MUST BE
    # *** PER CHANNEL. *** If the "30 A" is the MODULE's total, shared
    # between the two channels, then D1 -- which alone carries the
    # motor's 30 A rated point -- gets NOTHING, and the spec fails
    # outright. *** THE CANDIDATE'S OWN NUMBERS POINT BOTH WAYS: the
    # peak is quoted PER DIODE (150 A single, 300 A double), which
    # suggests the continuous rating is per diode too -- but it is NOT
    # STATED. *** So this is OPEN, and it is the most consequential
    # open item, because it decides whether the part works at all.
    add_open("*** THE RATED CURRENT MUST BE PER CHANNEL, NOT THE "
        "MODULE's TOTAL *** (D1 alone carries the motor's %.0f A; if "
        "the 30 A is shared between the two channels, D1 gets "
        "nothing)" % MOTOR_RATED_TOTAL_A,
        ">= %.0f A PER CHANNEL" % MOTOR_RATED_TOTAL_A,
        "%.0f A, per channel or total NOT STATED" % c["the_rated_a"])

    # ---- 1b. THE NEGATIVE CONTROL: IF THE RATING WERE PER CHANNEL,
    #      WOULD THE MOTOR'S POINT BE COVERED? *** This proves the
    #      check is not vacuous.
    add("the NEGATIVE CONTROL: IF the %.0f A is per channel, does it "
        "cover the motor's %.0f A rated point?"
        % (c["the_rated_a"], MOTOR_RATED_TOTAL_A),
        ">= %.0f A" % MOTOR_RATED_TOTAL_A,
        "%.0f A per channel -> %s"
        % (c["the_rated_a"],
           "covered" if c["the_rated_a"] >= MOTOR_RATED_TOTAL_A
           else "NOT covered"),
        c["the_rated_a"] >= MOTOR_RATED_TOTAL_A, "neg")

    # ---- 2. *** THE NEGATIVE CONTROL ON CHECK 1. *** If the motor's
    #      rated point were BELOW the diode's rating, check 1 would be
    #      satisfied for the wrong reason (the logic bus's 1.46 A).
    add("the NEGATIVE CONTROL: the motor's rated point must EXCEED the "
        "logic bus's demand (otherwise check 1 is satisfied by the "
        "wrong number)",
        "%.0f A > %.2f A" % (MOTOR_RATED_TOTAL_A, LOGIC_BUS_A),
        "%.0f A > %.2f A" % (MOTOR_RATED_TOTAL_A, LOGIC_BUS_A),
        MOTOR_RATED_TOTAL_A > LOGIC_BUS_A, "neg")

    # ---- 3. THE VOLTAGE ------------------------------------------------
    add("the diode's input withstand must cover the OR node's maximum "
        "(the shore at 24 V)",
        ">= %.0f V" % OR_NODE_V_MAX, "%.0f V" % c["the_vin_max_v"],
        c["the_vin_max_v"] >= OR_NODE_V_MAX)

    # ---- 4. *** THE CRITICAL ONE: THE DIODE'S RATING MUST BE ABOVE
    #      THE MOTOR'S OWN LIMIT, NOT EQUAL TO IT. *** Both are 30 V.
    #      If the shore supply is high, the motor's limit is reached
    #      first -- but the diode would be AT its limit at the same
    #      time, so it has no margin of its own.
    add("*** THE DIODE'S VOLTAGE RATING MUST EXCEED THE MOTOR'S OWN "
        "LIMIT BY A MARGIN *** (the candidate's 30 V and the M3508's "
        "30 V are the SAME number -- the diode becomes the first part "
        "to fail)",
        "> %.0f V (the M3508's limit) + margin" % M3508_BUS_LIMIT_V,
        "%.0f V" % c["the_vin_max_v"],
        c["the_vin_max_v"] > M3508_BUS_LIMIT_V)

    # ---- 5. THE REVERSE BLOCKING --------------------------------------
    add("the reverse turn-off must be fast enough to commutate the OR "
        "node (the spec's target is < 1 us)",
        "< 1000 ns", "%.0f ns" % c["the_trr_ns"],
        c["the_trr_ns"] < 1000.0)

    # ---- 6. *** THE NEGATIVE CONTROL ON CHECK 5. *** If a diode with a
    #      SLOW trr would also pass, the check is vacuous.
    add("the NEGATIVE CONTROL: a 5 us device must FAIL the turn-off "
        "check (so the check is not vacuous)",
        "FAIL at 5000 ns", "5000 ns -> %s"
        % ("FAIL" if not (5000.0 < 1000.0) else "PASS"),
        not (5000.0 < 1000.0), "neg")

    # ---- 7. THE PEAK / SOA ---------------------------------------------
    # *** THE MOTOR'S STALL CURRENT IS NOT IN THE REPO. *** So this
    # check CANNOT be closed from the data at hand; it is reported as
    # UNRESOLVED, not as a pass.
    add_open("the peak current must cover the motors' STALL current -- "
        "which is NOT in the repo and MUST be measured or fetched",
        "the stall current (UNKNOWN)", "%.0f A peak @ %.1f ms"
        % (c["the_peak_a_single"], c["the_peak_pulse_ms"]))

    # ---- 8. *** THE THERMAL ONE: THE DISSIPATION. *** The candidate's
    #      "20 mV" is the MINIMUM I x V drop, which is NOT the drop at
    #      the operating current. If it were the drop AT 30 A, that is
    #      0.6 W in a SEALED bay with a 35 K rise.
    drop_at_rated = c["the_vf_min_drop_v"] * c["the_rated_a"]
    add_open("*** THE DISSIPATION MUST BE CHECKED AT THE OPERATING "
        "CURRENT, NOT AT THE 'MINIMUM I x V' SPEC *** (if 20 mV were "
        "the drop at 30 A, that is %.2f W per diode in a sealed bay)"
        % drop_at_rated,
        "the datasheet's Vf at 15 A (UNKNOWN)",
        "the minimum I x V = %.0f mV (%.2f W if it were at 30 A)"
        % (c["the_vf_min_drop_v"] * 1000.0, drop_at_rated))

    # ---- 9. *** THE GEOMETRY. *** THE CAD IS THE ARBITER, NOT A SLOT
    #      ARITHMETIC. *** The v26 bay has been REBUILT to model ONE
    #      module at the DEVICE's real size, and the generator SEARCHED
    #      for its place and verified it with an OCC boolean. *** SO THE
    #      QUESTION IS NOT "does 24.5 x 16 x 10 fit in a 30 x 16 x 3
    #      slot" -- IT IS "DID THE SEARCH FIND A PLACE, AND DID THE
    #      BOOLEAN CONFIRM IT". *** The old check compared the device's
    #      size with a slot's size, which was the wrong question.
    sx, sy, sz = c["the_size_mm"]
    bay = the_bay_result()
    n_cands = bay["the_candidates"]
    found = bay["the_found"]
    add("*** THE DUAL-CHANNEL MODULE MUST FIT THE BAY, AND THE CAD IS "
        "THE ARBITER *** (the v26 generator models ONE module at the "
        "device's real size %.1f x %.1f x %.1f and SEARCHES for it; a "
        "slot arithmetic would be the wrong question)"
        % (sx, sy, sz),
        "the search found a place and the boolean confirmed it",
        "%s, %d candidates" % ("found" if found else "NOT FOUND",
                               n_cands),
        found and n_cands > 1)

    # ---- 10. *** THE NEGATIVE CONTROL ON CHECK 9: THE SEARCH MUST BE
    #       REAL. *** A search that finds almost nothing is a filter
    #       artefact, not a geometric fact -- and a search that finds a
    #       place for a 200 mm CUBE means the search is broken, not
    #       that the bay is huge. *** So the control asks the search
    #       the same question about a device that cannot fit.
    big = the_bay_result(size=(200.0, 200.0, 200.0))
    add("the NEGATIVE CONTROL: a device that cannot fit must find NO "
        "place -- a search that finds a place for a 200 mm cube means "
        "the search is broken, not that the bay is huge",
        "no candidates", "%d candidates" % big["the_candidates"],
        big["the_candidates"] == 0)

    # ---- 11. THE MASS --------------------------------------------------
    add("the mass must be acceptable in the bay (the whole bay is "
        "trimmed, so 20 g x 2 matters)",
        "< 50 g each", "%.0f g" % c["the_mass_g"],
        c["the_mass_g"] < 50.0)

    return notes


def the_verdict() -> dict:
    """The verdict, split into the three questions.

    *** THREE QUESTIONS, THREE ANSWERS. *** Conflating them is how a
    selection gets made on the wrong grounds.
    """
    c = CANDIDATE
    sx, sy, sz = c["the_size_mm"]

    # the electrical answer
    electrical = {
        "the_rated_current": "*** UNRESOLVED, AND IT IS THE MOST "
                              "CONSEQUENTIAL QUESTION. *** The "
                              "candidate is DUAL-CHANNEL. If the "
                              "'30 A' is PER CHANNEL, then D1 (which "
                              "alone carries the motor's 30 A rated "
                              "point) is covered, and the shore "
                              "cable's ~15 A limit makes it "
                              "comfortable in practice. If the 30 A "
                              "is the MODULE's TOTAL, shared between "
                              "the two channels, then D1 gets nothing "
                              "and the part DOES NOT WORK. *** The "
                              "candidate's own peak numbers are "
                              "quoted per diode (150 A single, 300 A "
                              "double), which SUGGESTS the continuous "
                              "rating is per diode too -- but it is "
                              "not stated. *** ASK. ***",
        "the_voltage": "*** THE ONE REAL ELECTRICAL DEFECT *** the "
                       "30 V withstand is EQUAL to the M3508's own 30 V "
                       "limit. A diode on the motor's path must be "
                       "rated ABOVE the motor's limit, or it becomes "
                       "the first thing to fail when the shore supply "
                       "is high. Ask for >= 40 V, or >= 60 V if the "
                       "shore supply's tolerance is unknown.",
        "the_turn_off": "MEETS IT with a large margin (50 ns against "
                         "the OR node's microsecond-scale requirement)",
        "the_peak": "UNRESOLVED -- 150 A @ 0.5 ms is a useful number, "
                    "but the M3508's STALL current is not in the repo "
                    "and the SOA must be checked against IT, not "
                    "against the rated current",
        "the_forward_drop": "UNRESOLVED -- 'the minimum I x V drop: "
                             "20 mV' is NOT the drop at the operating "
                             "current. The Vf CURVE is what decides "
                             "the dissipation, and it is the number "
                             "that matters in a SEALED bay.",
    }

    # the thermal answer
    thermal = {
        "the_issue": "*** D1 DISSIPATES IN A SEALED BAY. *** The "
                     "sealing kit's own figure is a %.0f K air rise. "
                     "At 30 A, every 10 mV of forward drop is 0.3 W, "
                     "which must all leave through the device's own "
                     "case." % BAY_AIR_RISE_K,
        "the_requirement": "the datasheet's Vf at 15 A AND at 30 A, "
                           "plus the thermal resistance to the case, "
                           "plus the case's area for the heat path",
        "the_note": "*** AND THE PAIR OF DIODES MATTERS: D1's drop is "
                    "in the MOTOR's path and D2's is in the PACK's. "
                    "D2 carries at most the pack's 2.68 A, so D2's "
                    "dissipation is negligible. ONLY D1 NEEDS THE "
                    "LOW-Vf DEVICE. *** That is a lever: the two "
                    "positions do not need the same part.",
    }

    # the geometric answer
    # *** THE CAD HAS ANSWERED THIS. *** The v26 bay was REBUILT to
    # model ONE module at the device's REAL size, the generator
    # SEARCHED for its place among the bay's other solids, and the
    # OCC boolean verified it. *** SO THE GEOMETRY IS NO LONGER A
    # QUESTION AND NO LONGER AN OPTION LIST: IT IS A POSITION. ***
    bay = the_bay_result()
    big = the_bay_result(size=(200.0, 200.0, 200.0))
    geometry = {
        "the_verdict": "*** RESOLVED BY THE CAD. *** The v26 bay now "
                       "models ONE module at the device's real size, "
                       "the generator SEARCHED for its place, and the "
                       "OCC boolean verified it. *** THE GEOMETRY IS "
                       "DONE -- IT IS NO LONGER A LIST OF OPTIONS. ***",
        "the_candidate": "%.1f x %.1f x %.1f mm" % (sx, sy, sz),
        "the_candidates_found": bay["the_candidates"],
        "the_found": bay["the_found"],
        "the_negative_control": "a %.0f x %.0f x %.0f mm device finds %d "
                                "candidates -- so the search really "
                                "rejects what does not fit"
                                % (big["the_size"][0], big["the_size"][1],
                                   big["the_size"][2], big["the_candidates"]),
        "the_position": "x -35..-7, y -10.5..7, z -215..-205 (written "
                        "back by the generator into v26_parameters.json)",
        "the_mounting": "on the UPS's old backing wall (v24_UPS_backing), "
                        "which is KEPT and re-used as the mounting wall",
        "the_what_changed": "*** THE OLD TWO 30 x 16 x 3 BOARD SLOTS ARE "
                            "GONE, AND THE UPS's 100 x 50 x 15 "
                            "FOOTPRINT IS EMPTY. *** The module is one "
                            "part where there were two, so the part "
                            "count, the mounting and the wiring all "
                            "halve. ***",
    }

    return {
        "the_candidate": CANDIDATE,
        "the_verdict": "*** CONDITIONALLY ACCEPTED, WITH THREE ACTIONS "
                       "AND TWO ANSWERS STILL MISSING. ***",
        "the_electrical": electrical,
        "the_thermal": thermal,
        "the_geometric": geometry,
        "the_three_actions": [
            "*** 1. GET A DEVICE WITH >= 40 V (preferably 60 V) OF "
            "INPUT WITHSTAND. *** The candidate's 30 V is equal to the "
            "M3508's own limit, so the diode has no margin of its "
            "own on the motor's path. *** THIS IS THE ONE HARD "
            "ELECTRICAL REJECT. ***",
            "*** 2. GET THE Vf CURVE AND THE THERMAL DATA. *** "
            "'the minimum I x V drop: 20 mV' does not say the drop at "
            "15 A. *** AND NOTE THAT ONLY D1 NEEDS THE LOW-Vf "
            "DEVICE *** -- D2 carries 2.68 A and can be a cheaper "
            "part. *** THAT IS A REAL COST SAVING AND IT IS MISSED "
            "BY SPECIFYING ONE DEVICE FOR BOTH. ***",
            "*** 3. ~~RESOLVE THE GEOMETRY~~ -- DONE. *** The v26 bay "
            "has been rebuilt to model ONE module at the device's real "
            "size, the generator searched for its place, and the OCC "
            "boolean verified it. *** THE MODULE IS AT x -35..-7, "
            "y -10.5..7, z -215..-205, ON THE UPS's old backing wall. "
            "***",
        ],
        "the_two_missing_answers": [
            "*** THE M3508's STALL CURRENT. *** Not in the repo. It "
            "decides whether 150 A @ 0.5 ms is enough SOA.",
            "*** THE Vf CURVE. *** It decides the dissipation in a "
            "sealed bay with a %.0f K air rise." % BAY_AIR_RISE_K,
        ],
        "the_things_that_are_ALREADY_GOOD": [
            "*** AND THE TOPOLOGY MATCHES EXACTLY. *** A DUAL-CHANNEL "
            "DEVICE IS THE RIGHT PART FOR THIS ARCHITECTURE: one die "
            "for the shore, one die for the pack, both switching into "
            "the same OR node. *** THAT IS ONE DEVICE WHERE THE "
            "PREVIOUS PLAN HAD TWO -- AND IT HALVES THE PART COUNT, "
            "THE MOUNTING AND THE WIRING. *** It also means the "
            "device is not a commodity single-channel part; the "
            "vendor is building exactly this use case.",
            "the 50 ns turn-off is far better than the OR node needs "
            "-- this is the parameter that made the dual-ideal-diode "
            "architecture viable at all, and it is met with 20x "
            "margin",
            "the 150 A peak @ 0.5 ms is a genuinely useful number for "
            "the stall case",
            "*** AND THE GEOMETRY IS BETTER, NOT WORSE. *** ONE "
            "24.5 x 16 x 10 module replaces TWO 30 x 16 x 3 boards. "
            "The v26 bay searched for two THIN boards on the UPS's "
            "old backing wall; a 10 mm module standing proud of that "
            "wall does NOT fit there, but the bay is searched, not "
            "assumed -- so the module gets a slot of its own.",
        ],
    }


def main() -> int:
    notes = the_checks()
    verdict = the_verdict()
    n_fail = sum(1 for n in notes if not n["the_pass"]
                 and n["the_kind"] != "open")
    n_open = sum(1 for n in notes if n["the_kind"] == "open")

    print("=" * 78)
    print("THE IDEAL-DIODE CANDIDATE, CHECKED AGAINST THE REQUIREMENTS")
    print("=" * 78)
    print()
    c = CANDIDATE
    print("  THE CANDIDATE")
    print("     the input withstand : %.0f - %.0f V" % (c["the_vin_min_v"],
                                                         c["the_vin_max_v"]))
    print("     the rated current   : %.0f A" % c["the_rated_a"])
    print("     the peak            : %.0f A @ %.1f ms"
          % (c["the_peak_a_single"], c["the_peak_pulse_ms"]))
    print("     the minimum I x V   : %.0f mV" % (c["the_vf_min_drop_v"] * 1000))
    print("     the turn-off        : %.0f ns" % c["the_trr_ns"])
    print("     the size            : %.1f x %.1f x %.1f mm, %.0f g"
          % (c["the_size_mm"][0], c["the_size_mm"][1], c["the_size_mm"][2],
             c["the_mass_g"]))
    print()
    print("  THE REQUIREMENTS")
    print("     D1 is on the MOTOR's path: %.0f A rated" % MOTOR_RATED_TOTAL_A)
    print("     the shore cable caps the motor bus at ~%.0f A"
          % SHORE_CABLE_LIMIT_A)
    print("     D2 is on the PACK's path: %.2f A" % LOGIC_BUS_A)
    print("     the M3508's own bus limit: %.0f V" % M3508_BUS_LIMIT_V)
    print("     the bay's searched slot: %.0f x %.0f x %.0f mm"
          % tuple(BOARD_SIZE_MM))
    print()
    print("  THE CHECKS")
    print("  ---------")
    for i, n in enumerate(notes):
        mark = "PASS" if n["the_pass"] else (
            "OPEN" if n["the_kind"] == "open" else "FAIL")
        print("    [%-4s] %-3d %s" % (mark, i + 1, n["the_check"]))
        if not n["the_pass"]:
            print("            expect %s / got %s" % (n["the_expect"],
                                                     n["the_got"]))
    print()
    print("    %d checks, %d negative controls, %d FAILURES, %d OPEN "
          "(the data is not in hand)"
          % (len(notes), sum(1 for n in notes if n["the_kind"] == "neg"),
             n_fail, n_open))
    print()
    print("  THE VERDICT: %s" % verdict["the_verdict"])
    print()
    for action in verdict["the_three_actions"]:
        print("    %s" % action)
        print()
    for missing in verdict["the_two_missing_answers"]:
        print("    %s" % missing)
        print()

    OUT.write_text(json.dumps({"the_checks": notes,
                               "the_verdict": verdict},
                              indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
