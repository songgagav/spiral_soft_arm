"""V29: THE SPOOL, RESIZED FOR THE TRAVEL.

THE DEFECT
----------
The contract's wet spool is:

    the core radius        10.00 mm
    the effective radius   10.25 mm
    the flange radius      12.00 mm
    the axial extent        7.00 mm  (three 1 mm bands and a 5 mm band)

and the spool is built in `drive_and_base.py` as a plain CYLINDER with
two flanges -- there is NO groove at all. The cable is wound onto
the bare r = 10 mm cylinder.

Two things follow, and both are wrong:

  1. THERE IS NO SINGLE-LAYER GROOVE. The cable is 0.5 mm in
     diameter and the "groove" is 0.25 mm deep, so the second wrap
     falls into the groove beside the first. The cable's tangent
     point then moves off the effective radius, and the arm's
     leverage changes with the cable's length -- silently, and
     differently at the start and the end of the travel.

  2. THE SPOOL CANNOT HOLD THE TRAVEL. The travel is 757.9 mm (the
     change in the cable's path length between the packed and the
     open states). On an r = 10 mm core the circumference is 62.8 mm,
     so the travel needs **12.1 wraps**, laid side by side, which
     needs a groove **6.0 mm wide**. The whole spool is 7.0 mm long
     and both ends have flanges.

The contract inherited this from the V27, where the arm was a SPIRAL
whose path barely changed with the curl -- so the travel was small
and the spool was adequate. The V29's arm is a straight cone whose
cable path changes by 757.9 mm, so the V27's spool does not work.

WHAT THIS DOES
--------------
It sizes the spool for the travel and lays out the groove, so the
contract can be corrected with numbers rather than a complaint.

THE DESIGN
----------
The spool's total length is set by the drive pod's cavity, which the
contract fixes. So the design has to fit the travel into the space
that exists. The options, and what the arithmetic says:

  (a) A WIDER SPOOL, on a larger core. The travel needs
      wraps = travel / (2*pi*r) and a width of wraps * the cable's
      diameter.

  (b) A DRUM WITH TWO FLANGES AND A DEEP GROOVE, keeping the core
      small so the torque arm is not wasted. This is the usual
      solution: the groove is deep (multi-layer), and the cable is
      laid in a single layer by a level-wind, not by the groove.

  (c) A LEVEL-WIND (a traversing guide), so the cable is laid in
      ONE layer over a narrow groove, and the groove's width only
      has to be the cable's diameter.

(c) is the right answer for a 757.9 mm travel on a 7 mm spool, and
it is also what the paper's own machine does. The groove stays one
cable wide; the WIDTH does the work, not the groove's depth.

THIS SCRIPT
-----------
It reports the travel, the wraps, the widths needed, and the
options with their arithmetic, so the decision is made on numbers.

WHAT IS NOT HERE
----------------
The level-wind's mechanism, the guide's own friction, and the
cable's minimum bend radius (which decides the guide's smallest
radius). Those are hardware design, and they follow from the numbers
printed here.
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
OUT = HERE / "_v29_spool_sizing.json"

#: the contract's spool
CONTRACT_CORE_RADIUS_MM = 10.00
CONTRACT_EFFECTIVE_RADIUS_MM = 10.25
CONTRACT_FLANGE_RADIUS_MM = 12.00
CONTRACT_LENGTH_MM = 7.00

#: the cable
CABLE_DIA_MM = 0.50
#: the cable's minimum bend radius: the diameter of the drum it
#: wraps is 20 mm, so a 5x rule gives 25 mm
CABLE_MIN_BEND_RADIUS_MM = 25.0

#: the level-wind's pitch: the cable is laid one diameter apart
LEVEL_WIND_PITCH_MM = CABLE_DIA_MM * 1.05

#: the drive pod's cavity, which fixes the spool's available length
POD_TANGENTIAL_BOUNDS_MM = (-63.0, -4.7)


def the_travel():
    import _v29_drive as drive
    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)
    open_len = drive.open_path(lay)
    packed_plus, _ = drive.packed_path(lay, lay.dtheta_deg, 1)
    packed_minus, _ = drive.packed_path(lay, lay.dtheta_deg, -1)
    return {
        "the_open_path_mm": open_len,
        "the_packed_plus_mm": packed_plus,
        "the_packed_minus_mm": packed_minus,
        "the_travel_mm": abs(packed_plus - packed_minus),
    }


def the_options(travel_mm: float):
    """The spool's options, with their arithmetic."""
    options = []

    # (a) the contract's spool, unchanged
    circumference = 2 * math.pi * CONTRACT_CORE_RADIUS_MM
    options.append({
        "the_option": "the contract's spool, unchanged",
        "the_core_radius_mm": CONTRACT_CORE_RADIUS_MM,
        "the_wraps": travel_mm / circumference,
        "the_width_needed_mm": travel_mm / circumference * CABLE_DIA_MM,
        "the_spool_length_mm": CONTRACT_LENGTH_MM,
        "the_fits": (travel_mm / circumference * CABLE_DIA_MM
                     <= CONTRACT_LENGTH_MM - 2 * 1.0),
        "the_note": "the cable falls into a second layer and the "
                    "tangent point moves",
    })

    # (b) a deep-groove drum, multi-layer
    # the cable is laid in layers of the floor's circumference
    for core in (10.0, 12.0, 15.0):
        circumference = 2 * math.pi * core
        wraps = travel_mm / circumference
        # the layers: the groove's depth holds floor-to-cable
        depth = 6.0
        layers = int(depth / CABLE_DIA_MM)
        width = layers * CABLE_DIA_MM
        options.append({
            "the_option": "a deep-groove drum, %d layers, r %.0f"
                          % (layers, core),
            "the_core_radius_mm": core,
            "the_wraps": wraps,
            "the_width_needed_mm": width,
            "the_spool_length_mm": width + 2 * 1.0,
            "the_fits": (width + 2 * 1.0
                         <= POD_TANGENTIAL_BOUNDS_MM[1]
                         - POD_TANGENTIAL_BOUNDS_MM[0]),
            "the_note": "multi-layer: the effective radius grows as the "
                        "cable is wound, so the tangent point MOVES "
                        "during the travel -- this is the defect",
        })

    # (c) a level-wind: one layer, narrow groove, the width does it
    for core in (10.0, 12.0, 15.0):
        circumference = 2 * math.pi * core
        wraps = travel_mm / circumference
        width = wraps * LEVEL_WIND_PITCH_MM
        options.append({
            "the_option": "a level-wind, one layer, r %.0f" % core,
            "the_core_radius_mm": core,
            "the_wraps": wraps,
            "the_width_needed_mm": width,
            "the_spool_length_mm": width + 2 * 1.0,
            "the_fits": (width + 2 * 1.0
                         <= POD_TANGENTIAL_BOUNDS_MM[1]
                         - POD_TANGENTIAL_BOUNDS_MM[0]),
            "the_note": "the cable is laid one diameter apart by a "
                        "traversing guide, so the effective radius "
                        "STAYS CONSTANT and the tangent point does "
                        "not move",
        })

    return options


def main() -> int:
    print("=" * 78)
    print("V29: THE SPOOL, RESIZED FOR THE TRAVEL")
    print("=" * 78)
    print()

    travel = the_travel()
    print("  THE TRAVEL")
    print("     the cable's open path: %.1f mm" % travel["the_open_path_mm"])
    print("     the packed path: %.1f mm (closed) / %.1f mm (open)"
          % (travel["the_packed_plus_mm"], travel["the_packed_minus_mm"]))
    print("     the travel: %.1f mm" % travel["the_travel_mm"])
    print("     (the cable's LENGTH is fixed; the spool takes up the")
    print("      CHANGE in the path length)")
    print()

    print("  THE CONTRACT'S SPOOL")
    print("     the core radius %.2f mm, the effective %.2f mm"
          % (CONTRACT_CORE_RADIUS_MM, CONTRACT_EFFECTIVE_RADIUS_MM))
    print("     the flange radius %.2f mm, the length %.2f mm"
          % (CONTRACT_FLANGE_RADIUS_MM, CONTRACT_LENGTH_MM))
    circumference = 2 * math.pi * CONTRACT_CORE_RADIUS_MM
    wraps = travel["the_travel_mm"] / circumference
    print("     the travel needs %.1f wraps on the r %.0f core"
          % (wraps, CONTRACT_CORE_RADIUS_MM))
    print("     laid side by side they need %.1f mm of width, and the"
          % (wraps * CABLE_DIA_MM))
    print("     whole spool is only %.1f mm long" % CONTRACT_LENGTH_MM)
    print("     -> THE CONTRACT'S SPOOL CANNOT HOLD THE TRAVEL.")
    print("     -> AND THERE IS NO GROOVE: the spool is a plain cylinder.")
    print()

    options = the_options(travel["the_travel_mm"])
    print("  THE OPTIONS")
    print()
    for option in options:
        print("     %s" % option["the_option"])
        print("        the core r %.1f, the wraps %.1f, the width %.1f mm"
              % (option["the_core_radius_mm"], option["the_wraps"],
                 option["the_width_needed_mm"]))
        print("        the spool's length: %.1f mm -- %s"
              % (option["the_spool_length_mm"],
                 "FITS" if option["the_fits"] else "DOES NOT FIT"))
        print("        %s" % option["the_note"])
        print()

    print("  THE POD'S CAVITY")
    print("     the tangential bounds: %.1f .. %.1f mm (%.1f mm long)"
          % (POD_TANGENTIAL_BOUNDS_MM[0], POD_TANGENTIAL_BOUNDS_MM[1],
             POD_TANGENTIAL_BOUNDS_MM[1] - POD_TANGENTIAL_BOUNDS_MM[0]))
    print()

    # the recommendation
    best = None
    for option in options:
        if option["the_option"].startswith("a level-wind") and option["the_fits"]:
            if best is None or (option["the_width_needed_mm"]
                                < best["the_width_needed_mm"]):
                best = option
    print("  THE RECOMMENDATION")
    if best:
        print("     %s" % best["the_option"])
        print("     the core r %.1f mm, the groove %.1f mm wide,"
              % (best["the_core_radius_mm"], best["the_width_needed_mm"]))
        print("     the spool's total length %.1f mm"
              % best["the_spool_length_mm"])
        print("     the guide must traverse the cable's width as the")
        print("     spool turns, and it must be on the arm's side of")
        print("     the spool's flange, so the cable's tangent point")
        print("     stays on the effective radius.")
    print()
    print("     the cable's minimum bend radius: %.0f mm, so the guide"
          % CABLE_MIN_BEND_RADIUS_MM)
    print("     roller cannot be smaller than that.")
    print()

    data = {
        "the_travel": travel,
        "the_contract_spool": {
            "the_core_radius_mm": CONTRACT_CORE_RADIUS_MM,
            "the_effective_radius_mm": CONTRACT_EFFECTIVE_RADIUS_MM,
            "the_flange_radius_mm": CONTRACT_FLANGE_RADIUS_MM,
            "the_length_mm": CONTRACT_LENGTH_MM,
            "the_wraps_needed": wraps,
            "the_width_needed_mm": wraps * CABLE_DIA_MM,
            "the_fits": False,
        },
        "the_options": options,
        "the_recommended": best,
        "the_cable_dia_mm": CABLE_DIA_MM,
        "the_cable_min_bend_radius_mm": CABLE_MIN_BEND_RADIUS_MM,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
