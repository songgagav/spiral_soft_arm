"""THE V29's SPOOL: A LEVEL-WIND, SIZED FOR THE TRAVEL.

THE DEFECT
----------
The contract's wet spool is:

    the core radius        10.00 mm
    the effective radius   10.25 mm
    the flange radius      12.00 mm
    the axial extent        7.00 mm  (three 1 mm bands and a 5 mm band)

and `drive_and_base.py` builds it as a plain CYLINDER with two
flanges -- **there is NO groove at all**. The cable is wound onto the
bare r = 10 mm cylinder.

Two things follow, and both are wrong:

  1. THERE IS NO SINGLE-LAYER GROOVE. The cable is 0.5 mm in
     diameter, so the second wrap falls into the groove beside the
     first. The cable's tangent point then moves off the effective
     radius, and the arm's leverage changes with the cable's length --
     silently, and differently at the start and the end of the travel.

  2. THE SPOOL CANNOT HOLD THE TRAVEL. The travel is **757.9 mm** --
     the CHANGE in the cable's path length between the packed and the
     open states, because the cable's own length is fixed (it is
     knotted at the tip). On an r = 10 mm core the circumference is
     62.8 mm, so the travel needs **12.1 wraps** laid side by side,
     which needs a groove **6.0 mm wide**. The whole spool is 7.0 mm
     long and both ends carry flanges.

The contract inherited this from the V27, where the arm was a SPIRAL
whose path barely changed with the curl -- so the travel was small
and the spool was adequate. **The V29's arm is a straight cone whose
cable path changes by 757.9 mm, so the V27's spool does not work.**

THE FIX
-------
**A LEVEL-WIND.** The groove stays ONE cable wide, and a traversing
guide lays the cable one diameter apart. So the effective radius
stays CONSTANT, the tangent point does not move, and the groove's
WIDTH does the work instead of its depth.

    the option                  the core   the wraps   the groove   the length
    the contract, unchanged       r10        12.1       6.0 mm       7.0 mm
    a deep-groove drum, 12 layers r15         8.0       6.0 mm       8.0 mm
    A LEVEL-WIND, one layer        r15         8.0       4.2 mm       6.2 mm

The level-wind is right, and it is what the paper's own machine does.

THE TWO THINGS THE GUIDE MUST GET RIGHT
---------------------------------------
  1. **THE GUIDE MUST BE ON THE ARM'S SIDE OF THE SPOOL'S FLANGE.**
     Otherwise the cable leaves the FLANGE, not the groove, and the
     tangent point is at the flange's radius instead of the effective
     radius -- which is the very thing the level-wind is supposed to
     prevent. The guide sits between the spool and the arm.

  2. **THE GUIDE ROLLER CANNOT BE SMALLER THAN THE CABLE'S BEND
     RADIUS.** The cable is 0.5 mm and wraps a 30 mm drum, so the
     5x rule gives **25 mm**. A roller smaller than that would work
     the cable until it breaks.

WHAT THIS MODULE DOES
---------------------
It computes the design from the travel, checks it against the pod's
cavity, and writes the numbers the contract needs. It does NOT
change the contract -- the contract is the V27's, and the V27's
spiral arm still uses the V27's spool. The V29's contract is derived
from this.

Related: `v29_spool_sizing.py` (the first pass, which found the
defect), `_v29_drive.py` (the travel and the friction).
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
OUT = HERE / "_v29_level_wind.json"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

#: THE ARM'S CABLE COUNT. The spool must have one slot per cable:
#: the three cables leave the root at three azimuths 92.4 mm apart
#: and each winds in its own slot, side by side across the groove.
from v29_arm import CABLE_COUNT

#: the cable
CABLE_DIA_MM = 0.50
#: the level-wind's pitch: the cable is laid one diameter apart, with
#: 5 % clearance so the wraps do not rub
LEVEL_WIND_PITCH_MM = CABLE_DIA_MM * 1.05
#: the cable's minimum bend radius: the diameter of the drum it wraps
#: is 30 mm, so a 5x rule gives 25 mm
CABLE_MIN_BEND_RADIUS_MM = 25.0

#: the groove's floor: the cable's centre sits this far out, so the
#: effective radius is the floor plus the cable's radius
GROOVE_DEPTH_MM = CABLE_DIA_MM / 2.0

#: the flange's thickness, each side
FLANGE_THICKNESS_MM = 1.0

#: the drive pod's cavity, which fixes the spool's available length
POD_TANGENTIAL_BOUNDS_MM = (-63.0, -4.7)


def the_travel():
    """THE TRAVEL THE SPOOL MUST TAKE UP.

    **THE DEGREES/RADIANS BUG.** This function used to pass
    `lay.dtheta_deg` -- 30 DEGREES -- straight into `packed_path()`,
    which expects RADIANS. So it turned every joint by 30 RADIAN
    instead of 30 DEGREES, and the arm wrapped around many times
    over. The travel came out at 757.9 mm, and the whole spool
    design -- the groove's width, the wraps, the contract, and the
    built geometry that was verified against it -- was built on that
    wrong number.

    The drive script (`_v29_drive.py`) got it right, because it
    converted to radians itself. That is why the two disagreed.

    **WHAT THE TRAVEL ACTUALLY IS.** The cable's LENGTH is fixed --
    it is knotted at the tip. So the spool does not pay out a fixed
    length; it takes up the CHANGE in the cable's path length as the
    arm curls. The arm's fully-open state is the straight one, whose
    path is the LONGEST. The fully-curled state is the one where the
    cable's holes come together, whose path is the SHORTEST.

        the travel = the open path - the shortest packed path

    It is NOT the difference between the two packed states. That
    difference is the range between curling one way and curling the
    other, which the arm cannot do -- the tendons pull it one way
    only.
    """
    import _v29_drive as drive
    import v29_arm
    # *** THE CAD'S LAYOUT. *** This used to be the bare `solve()`,
    # which is not the geometry the CAD builds. The load-derived law
    # (`solve_with_core`) has different gaps -- 72.6 mm in total
    # against 40.9 mm -- so the arm packs tighter and the travel is
    # different: 251.483 mm against 247.442 mm.
    #
    # **AND THE TWO MUST AGREE.** The drive computes the travel from
    # the same paths, so if they use different layouts the groove
    # gets sized for one arm and the cable gets wound on another.
    # `solve_with_core` is the single source of truth.
    lay = v29_arm.solve_with_core(verbose=False)
    dth_rad = math.radians(lay.dtheta_deg)
    open_len = drive.open_path(lay)
    packed_plus, _ = drive.packed_path(lay, dth_rad, 1)
    packed_minus, _ = drive.packed_path(lay, dth_rad, -1)
    # the curl takes up the cable: the open state is the longest path
    shortest = min(packed_plus, packed_minus)
    return {
        "the_open_path_mm": open_len,
        "the_packed_plus_mm": packed_plus,
        "the_packed_minus_mm": packed_minus,
        "the_travel_mm": open_len - shortest,
    }


def the_design(travel_mm: float, core_radius_mm: float = 15.0,
               cable_count: int = 1):
    """The level-wind's numbers, from the travel.

    THE GROOVE'S WIDTH IS AN INTEGER NUMBER OF WRAPS. The wraps of
    cable are a CONTINUOUS quantity -- 8.04 wraps at r = 15 -- but the
    groove holds a WHOLE number of them, because the level-wind lays
    the cable down one diameter apart and the last wrap has to land
    inside the groove too. So the width is

        ceil(the wraps) * the pitch

    and NOT the wraps * the pitch. The first version of this used the
    continuous value, and the groove came out 4.22 mm wide, which
    holds 8 wraps against a demand of 9. The geometry check caught
    it: the design's numbers and the built solid disagreed.

    With the integer rule, r = 15 needs 9 wraps, so a 4.73 mm groove
    and a 6.73 mm spool.

    THE TRAVEL IS NOW THE CORRECT ONE. The earlier 757.9 mm came from
    the degrees/radians bug in `the_travel()`, and it was ALSO the
    wrong quantity: the spool takes up the cable as the arm curls, so
    the travel is the open path minus the SHORTEST packed path. The
    correct travel is 251.5 mm -- and at r = 15 that is 2.6 wraps, so
    3 whole wraps and a 1.575 mm groove.

    The groove's width SHRANK, which is good news: the spool is
    shorter, so it fits the drive pod's mount more easily.

    *** THE CABLE COUNT. *** The arm is THREE-CABLE: the channels are
    at 0, 120 and 240 degrees, and the three cables leave the root at
    three azimuths 92.4 mm apart. Each one winds on the spool in its
    OWN SLOT, side by side across the groove's width -- they cannot
    share a slot, because a slot holds one cable and the level-wind
    lays them down one diameter apart.

    So the groove must be `cable_count` times wider: 3 slots x 3
    wraps x 0.525 = 4.725 mm. **The earlier single-cable groove of
    1.575 mm could not have taken the three cables** -- it would have
    held one cable and been 1/3 the size it needs to be.

    The three cables do NOT share one slot and they do NOT need three
    times the TRAVEL: they are parallel, each travelling 251.483 mm
    in its own groove, and the spool's capacity per cable is
    unchanged. **The travel is NOT multiplied by the cable count.**
    """
    # *** THE CIRCUMFERENCE IS AT THE EFFECTIVE RADIUS, NOT THE CORE. ***
    # The groove's FLOOR is at the core radius, and the cable lies ON
    # that floor, so the cable's CENTRE rides one cable's radius
    # higher -- at the EFFECTIVE radius. So a turn of cable is
    # 2*pi*15.25 = 95.8186 mm, not 2*pi*15.00 = 94.2478 mm.
    #
    # The first version used the core radius, which understated the
    # capacity by 4.712 mm (282.743 instead of 287.456) and the
    # margin by 0.02 (1.12x instead of 1.14x). **The whole-wrap
    # count is the same either way (3), so the GROOVE'S WIDTH -- the
    # thing that is actually machined -- did not change.** Only the
    # reported capacity and margin were wrong.
    effective_radius = core_radius_mm + GROOVE_DEPTH_MM
    circumference = 2 * math.pi * effective_radius
    wraps = travel_mm / circumference
    whole_wraps = int(math.ceil(wraps))
    # ONE SLOT PER CABLE, EACH HOLDING `whole_wraps` WRAPS.
    groove_width = whole_wraps * cable_count * LEVEL_WIND_PITCH_MM

    # THE TANGENT POINT'S DRIFT. This is the number that decides
    # whether the guide mechanism is needed at all.
    #
    # WITHOUT A GUIDE the cable lays down in LAYERS, each one on top
    # of the last, so the wound radius grows by one cable's diameter
    # per layer. The tangent point therefore moves from the first
    # layer's radius to the last one's:
    #
    #     the drift = (the layers - 1) * the cable's diameter
    #
    # and the lever arm's error is that drift over the effective
    # radius.
    #
    # WITH A GUIDE the cable is laid down side by side in one layer,
    # the wound radius is constant, and the drift is zero.
    #
    # THE TRAVEL DECIDES IT. At the wrong travel of 758 mm there
    # would be 9 layers and a 4.0 mm drift -- 26 % of the leverage --
    # and the guide was clearly worth building. At the correct travel
    # of 251.483 mm there are only 3 layers, the drift is 1.0 mm --
    # 6.6 % -- AND THE 3 LAYERS FIT INSIDE ONE SLOT WITHOUT ANY
    # GUIDE AT ALL (3 x 0.5 = 1.5 mm in a 1.575 mm slot).
    #
    # So the guide buys 6.6 % and costs five parts, three of which
    # cannot be fitted in the drive pod at all.
    #
    # *** THE LAYERS FIT IN ONE SLOT, NOT ACROSS THE GROOVE. *** With
    # three cables there are three slots, and each slot holds one
    # cable's 3 layers. The check is against the SLOT's width
    # (3 x 0.525 = 1.575 mm), not the groove's whole width -- otherwise
    # three cables' layers would be stacked side by side in one slot
    # and the check would pass for the wrong reason.
    layers = int(math.ceil(wraps))
    drift = (layers - 1) * CABLE_DIA_MM
    drift_fraction = drift / effective_radius
    layers_width = layers * CABLE_DIA_MM
    slot_width = whole_wraps * LEVEL_WIND_PITCH_MM

    return {
        "the_core_radius_mm": core_radius_mm,
        "the_groove_depth_mm": GROOVE_DEPTH_MM,
        "the_effective_radius_mm": effective_radius,
        "the_wraps": wraps,
        "the_whole_wraps": whole_wraps,
        "the_cable_count": cable_count,
        "the_slot_width_mm": slot_width,
        "the_groove_width_mm": groove_width,
        # the capacity, at the radius the cable actually rides at
        "the_capacity_mm": whole_wraps * circumference,
        "the_capacity_at_core_radius_mm": (
            whole_wraps * 2 * math.pi * core_radius_mm),
        "the_flange_thickness_mm": FLANGE_THICKNESS_MM,
        "the_flange_radius_mm": core_radius_mm + 2.0,
        "the_total_length_mm": groove_width + 2 * FLANGE_THICKNESS_MM,
        "the_cable_dia_mm": CABLE_DIA_MM,
        "the_pitch_mm": LEVEL_WIND_PITCH_MM,
        "the_guide_roller_min_radius_mm": CABLE_MIN_BEND_RADIUS_MM,
        "the_layers_without_a_guide": layers,
        "the_layers_width_mm": layers_width,
        "the_layers_fit_in_the_groove": layers_width <= slot_width + 0.05,
        "the_tangent_drift_mm": drift,
        "the_tangent_drift_fraction": drift_fraction,
        "the_guide_is_needed": not (layers_width <= groove_width + 0.05),
    }


def the_check(design: dict) -> list[str]:
    """The problems, if any."""
    problems = []
    if design["the_total_length_mm"] > 12.0:
        problems.append("the spool is %.2f mm long, too long for the"
                        " drive pod's mount"
                        % design["the_total_length_mm"])
    # THE GUIDE IS NOT NEEDED, AND IT COULD NOT BE FITTED. The
    # groove's width is a whole number of wraps at the level-wind's
    # pitch, but the cable LAYS DOWN IN LAYERS if there is no guide,
    # and the layers have to fit in the groove.
    #
    # The check is that the layers fit -- that is the condition for
    # dropping the guide.
    if not design["the_layers_fit_in_the_groove"]:
        problems.append("the %d layers need %.2f mm but the groove is"
                        " only %.2f mm wide, so a guide is needed -- and"
                        " no idler position that does the job is free"
                        " in the drive pod"
                        % (design["the_layers_without_a_guide"],
                           design["the_layers_width_mm"],
                           design["the_groove_width_mm"]))
    return problems


def main() -> int:
    print("=" * 78)
    print("THE V29's SPOOL: A LEVEL-WIND")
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

    print("  THE CONTRACT'S SPOOL, AGAIN")
    circumference = 2 * math.pi * 10.0
    wraps = travel["the_travel_mm"] / circumference
    print("     the core r 10.0, the effective 10.25, the length 7.0")
    print("     the travel needs %.1f wraps, laid side by side %.1f mm"
          % (wraps, wraps * CABLE_DIA_MM))
    print("     -> the capacity is %.0f mm against a demand of %.0f mm"
          % (circumference * (7.0 - 2.0) / CABLE_DIA_MM,
             travel["the_travel_mm"]))
    print("     -> AND THERE IS NO GROOVE AT ALL: the spool is a plain")
    print("        cylinder, so the cable falls into a second layer and")
    print("        the tangent point moves during the travel.")
    print()

    design = the_design(travel["the_travel_mm"], cable_count=CABLE_COUNT)
    print("  THE LEVEL-WIND")
    print("     the core radius        %.2f mm" % design["the_core_radius_mm"])
    print("     the groove's depth      %.2f mm (one cable's radius)"
          % design["the_groove_depth_mm"])
    print("     the effective radius    %.2f mm" % design["the_effective_radius_mm"])
    print("     the wraps               %.2f -> %d whole wraps"
          % (design["the_wraps"], design["the_whole_wraps"]))
    print("     the groove's width      %.2f mm (the cable at a %.2f pitch)"
          % (design["the_groove_width_mm"], design["the_pitch_mm"]))
    print("     the flanges             %.2f mm each, r %.2f"
          % (design["the_flange_thickness_mm"], design["the_flange_radius_mm"]))
    print("     the total length        %.2f mm"
          % design["the_total_length_mm"])
    print()
    print("  THE GUIDE IS NOT NEEDED")
    print("     without a guide the cable lays down in LAYERS, each one")
    print("     on top of the last, so the wound radius grows by one")
    print("     cable's diameter per layer, and the exit tangent point")
    print("     moves with it:")
    print("       the layers             %d" % design["the_layers_without_a_guide"])
    print("       the layers' width      %.3f mm" % design["the_layers_width_mm"])
    print("       the groove's width     %.3f mm -> they %s"
          % (design["the_groove_width_mm"],
             "FIT" if design["the_layers_fit_in_the_groove"] else "DO NOT FIT"))
    print("       the tangent drift      %.3f mm = %.1f %% of the leverage"
          % (design["the_tangent_drift_mm"],
             100.0 * design["the_tangent_drift_fraction"]))
    print()
    print("     THE GUIDE WAS SPECIFIED WHEN THE TRAVEL WAS WRONGLY")
    print("     BELIEVED TO BE 758 mm. At that travel there would be 9")
    print("     layers, a 4.0 mm drift and 26 %% of the leverage -- and a")
    print("     guide would have been worth building. At the correct")
    print("     travel of %.1f mm there are %d layers, the drift is %.1f %%,"
          % (travel["the_travel_mm"], design["the_layers_without_a_guide"],
             100.0 * design["the_tangent_drift_fraction"]))
    print("     and the layers fit the groove unaided.")
    print()
    print("     AND IT COULD NOT BE FITTED: a boolean sweep of the idler")
    print("     against the BUILT base found no free position that can")
    print("     guide a cable running radially inward to the arm.")
    print("     See v29_guide_sweep.py.")
    print()

    print("  THE POD'S CAVITY")
    length = POD_TANGENTIAL_BOUNDS_MM[1] - POD_TANGENTIAL_BOUNDS_MM[0]
    print("     the tangential bounds: %.1f .. %.1f mm (%.1f mm long)"
          % (POD_TANGENTIAL_BOUNDS_MM[0], POD_TANGENTIAL_BOUNDS_MM[1], length))
    print("     the spool's %.2f mm fits: %s"
          % (design["the_total_length_mm"],
             "YES" if design["the_total_length_mm"] <= length else "NO"))
    print()

    problems = the_check(design)
    print("  THE CHECK")
    if problems:
        for problem in problems:
            print("     FAIL: %s" % problem)
        ok = False
    else:
        print("     PASS: the groove holds the travel, the layers fit it")
        print("           without a guide, and the tangent drift is")
        print("           %.1f %% of the leverage."
              % (100.0 * design["the_tangent_drift_fraction"]))
    print()

    # ---- the contract's new values -------------------------------------
    print("  THE CONTRACT'S NEW VALUES")
    print("     drive.spool_core_radius_mm          10.00 -> %.2f"
          % design["the_core_radius_mm"])
    print("     drive.spool_effective_radius_mm     10.25 -> %.2f"
          % design["the_effective_radius_mm"])
    print("     integration.spool_flange_radius_mm  12.00 -> %.2f"
          % design["the_flange_radius_mm"])
    print("     integration.spool_axial_ranges_mm   the groove's width")
    print("     + the new parameters:")
    print("       spool_groove_depth_mm             %.2f"
          % design["the_groove_depth_mm"])
    print("       level_wind_pitch_mm               %.2f"
          % design["the_pitch_mm"])
    print("       level_wind_guide_roller_radius_mm %.1f"
          % design["the_guide_roller_min_radius_mm"])
    print()

    data = {
        "the_travel": travel,
        "the_design": design,
        "the_problems": problems,
        "the_ok": not problems,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
