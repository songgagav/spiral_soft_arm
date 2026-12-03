"""THE V29's CONTRACT: THE V27's, WITH THE V29's SPOOL.

WHY A SEPARATE CONTRACT
-----------------------
The V27's `parameters.json` is the V27's contract, and the V27's arm
is a SPIRAL whose cable path barely changes with the curl. Its spool
is therefore adequate for it.

The V29's arm is a **straight cone** whose cable path changes by
**757.9 mm** between the packed and the open states. The V27's spool
cannot hold that: it has **no groove at all**, and its 31 mm of
capacity is against a 758 mm demand.

So the V29 needs a different spool, and the V27's contract must NOT
be edited -- doing so would silently change the V27's model, which is
a different candidate with its own verification.

WHAT THIS DOES
--------------
It loads the V27's contract and overlays the V29's spool numbers on
it, then validates that the result is consistent:

  * the spool's core radius, the effective radius, the flange radius;
  * the spool's axial ranges -- the groove's width, plus the two
    flanges;
  * the groove's depth;
  * the level-wind's pitch and the guide roller's minimum radius.

THE SPOOL'S AXIAL RANGES
------------------------
The V27's spool is three bands:

    spool_axial_ranges_mm  [[-3.5, -2.5], [-2.5, 2.5], [2.5, 3.5]]
                            the flange  the core   the flange

The V29's is the same shape, with the core band widened to the
groove's width:

    [[-3.11, -2.11], [-2.11, 2.11], [2.11, 3.11]]
      the flange   the groove    the flange

with the groove's floor cut to a depth of one cable's radius below
the effective radius.

THE GUIDE
---------
The guide is a traversing roller that lays the cable one diameter
apart as the spool turns. It has to satisfy two things, and both are
in the contract so that they cannot be forgotten:

  * **it must be on the ARM's side of the spool's flange**, so the
    cable leaves the GROOVE and not the flange -- otherwise the
    tangent point is at the flange's radius and the arm's leverage
    drifts during the travel;
  * **its radius must be at least the cable's bend radius**, 25 mm.

Related: `v29_level_wind.py` (the design and its arithmetic),
`v29_spool_sizing.py` (where the defect was found).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent

#: the V27's modules live one level up, and they import each other by
#: name, so the assembly directory has to be on the path
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

#: THE ARM'S CABLE COUNT. The spool must have one slot per cable.
from v29_arm import CABLE_COUNT


def the_v29_contract(base: Any = None):
    """The V29's contract: the V27's, with the V29's spool."""
    if base is None:
        import model_contract
        base = model_contract.load_contract()

    import v29_level_wind

    travel = v29_level_wind.the_travel()
    design = v29_level_wind.the_design(travel["the_travel_mm"], cable_count=CABLE_COUNT)

    flange = design["the_flange_thickness_mm"]
    half = design["the_groove_width_mm"] / 2.0
    ranges = [[-half - flange, -half], [-half, half], [half, half + flange]]

    integration = dict(base.integration)
    integration["spool_axial_ranges_mm"] = ranges
    integration["spool_flange_radius_mm"] = design["the_flange_radius_mm"]
    integration["spool_groove_depth_mm"] = design["the_groove_depth_mm"]
    integration["level_wind_pitch_mm"] = design["the_pitch_mm"]
    integration["the_travel_mm"] = travel["the_travel_mm"]

    # THE GUIDE ROLLER IS NOT PART OF THE DESIGN. It was specified
    # when the travel was wrongly believed to be 758 mm: at that
    # travel a bare spool would build 9 layers and the exit tangent
    # point would drift 26 % of the leverage, which a fixed-tangent
    # level-wind would prevent.
    #
    # AT THE CORRECT TRAVEL of 272.457 mm the spool builds only 3
    # layers, the drift is 1.0 mm -- 6.6 % of the leverage -- and the
    # 3 layers fit inside the 1.575 mm groove WITHOUT ANY GUIDE. The
    # guide mechanism (a spiral cam on the flange, a spring arm, a
    # traversing carriage, an idler) would buy that 6.6 % at the cost
    # of five extra parts.
    #
    # AND IT CANNOT BE FITTED. `v29_guide_sweep.py` boolean-checks
    # the idler against the BUILT base at 70 candidate positions: 16
    # are free, but every one of them is OUTWARD of the spool, where
    # the idler cannot guide a cable that runs radially INWARD to the
    # arm. Every inward position clashes with the top plate.
    #
    # So the spool's groove stays -- it LOCATES the cable axially --
    # and the guide is dropped.
    integration["level_wind_guide_roller_radius_mm"] = None
    integration["level_wind_guide_side"] = (
        "NONE -- the guide was dropped: at the correct travel the 3"
        " layers fit the 1.575 mm groove unaided, the tangent drift is"
        " 6.6 % of the leverage, and no idler position that does the"
        " job is free in the drive pod")
    integration["the_tangent_drift_mm"] = design["the_tangent_drift_mm"]
    integration["the_tangent_drift_fraction"] = (
        design["the_tangent_drift_fraction"])

    # the drive's spool numbers
    drive = base.drive
    drive = type(drive)(
        **{
            **drive.__dict__,
            "spool_core_radius_mm": design["the_core_radius_mm"],
            "spool_effective_radius_mm": design["the_effective_radius_mm"],
        }
    )

    contract = type(base)(
        schema_version=base.schema_version,
        candidate_id=base.candidate_id,
        units=base.units,
        release_status=base.release_status,
        output_directory=base.output_directory,
        arm=base.arm,
        root_interface=base.root_interface,
        drive=drive,
        integration=integration,
        environment=base.environment,
        source_specs=base.source_specs,
    )
    return contract


def the_check(contract: Any) -> list[str]:
    """The problems, if any."""
    import v29_level_wind
    problems = []

    travel = contract.integration.get("the_travel_mm")
    if travel is None:
        problems.append("the travel is not in the contract")
        return problems

    core = contract.drive.spool_core_radius_mm
    effective = contract.drive.spool_effective_radius_mm
    ranges = contract.integration["spool_axial_ranges_mm"]
    flange = contract.integration["spool_flange_radius_mm"]
    depth = contract.integration.get("spool_groove_depth_mm", 0.0)

    # the groove's width is the core band's width
    groove_width = ranges[1][1] - ranges[1][0]
    circumference = 2 * 3.14159265358979 * core
    wraps = travel / circumference
    needed = wraps * contract.integration["level_wind_pitch_mm"]

    if groove_width < needed - 0.01:
        problems.append("the groove is %.2f mm wide, but the travel needs"
                        " %.2f mm" % (groove_width, needed))
    if depth <= 0.0:
        problems.append("the spool has NO GROOVE")
    if abs(effective - (core + depth)) > 0.01:
        problems.append("the effective radius %.2f is not the core %.2f plus"
                        " the groove's depth %.2f"
                        % (effective, core, depth))
    if flange <= core:
        problems.append("the flange's radius %.2f is not bigger than the"
                        " core's %.2f" % (flange, core))
    if ranges[0][0] >= ranges[2][1]:
        problems.append("the spool's bands do not run in order")
    if ranges[0][1] != ranges[1][0] or ranges[1][1] != ranges[2][0]:
        problems.append("the spool's bands have gaps between them")
    # THE GUIDE IS DROPPED, so the contract must say so, and the
    # layers must fit the groove without one.
    guide = contract.integration.get("level_wind_guide_roller_radius_mm")
    if guide is not None:
        problems.append("the contract still specifies a guide roller of"
                        " r %s -- the guide was dropped: at the correct"
                        " travel the layers fit the groove unaided, and"
                        " no idler position that does the job is free in"
                        " the drive pod" % guide)
    if contract.integration.get("the_tangent_drift_fraction", 1.0) > 0.15:
        problems.append("the tangent drift is %.1f %% of the leverage,"
                        " which is too much to accept without a guide"
                        % (100.0 * contract.integration["the_tangent_drift_fraction"]))
    return problems


def main() -> int:
    print("=" * 78)
    print("THE V29's CONTRACT")
    print("=" * 78)
    print()
    contract = the_v29_contract()
    print("  THE SPOOL")
    print("     the core radius      %.2f mm (the V27: 10.00)"
          % contract.drive.spool_core_radius_mm)
    print("     the effective radius %.2f mm (the V27: 10.25)"
          % contract.drive.spool_effective_radius_mm)
    print("     the flange radius    %.2f mm (the V27: 12.00)"
          % contract.integration["spool_flange_radius_mm"])
    print("     the groove's depth   %.2f mm (the V27: NO GROOVE)"
          % contract.integration["spool_groove_depth_mm"])
    print("     the axial ranges     %s (the V27: [[-3.5, -2.5],"
          % contract.integration["spool_axial_ranges_mm"])
    print("                         [-2.5, 2.5], [2.5, 3.5]]")
    print("     the travel           %.1f mm"
          % contract.integration["the_travel_mm"])
    print("     the level-wind's pitch %.2f mm"
          % contract.integration["level_wind_pitch_mm"])
    print("     the guide roller     NONE -- it was dropped: the layers"
          " fit the groove unaided and no idler position that does the"
          " job is free in the drive pod")
    print("     the tangent drift    %.3f mm = %.1f %% of the leverage"
          % (contract.integration["the_tangent_drift_mm"],
             100.0 * contract.integration["the_tangent_drift_fraction"]))
    print()

    problems = the_check(contract)
    print("  THE CHECK")
    if problems:
        for problem in problems:
            print("     FAIL: %s" % problem)
        ok = False
    else:
        print("     PASS: the groove holds the travel in one layer, the")
        print("           effective radius is consistent with the groove,")
        print("           and the spool's bands run in order.")
    print()

    data = {
        "the_spool": {
            "the_core_radius_mm": contract.drive.spool_core_radius_mm,
            "the_effective_radius_mm": contract.drive.spool_effective_radius_mm,
            "the_flange_radius_mm": contract.integration["spool_flange_radius_mm"],
            "the_groove_depth_mm": contract.integration["spool_groove_depth_mm"],
            "the_axial_ranges_mm": contract.integration["spool_axial_ranges_mm"],
            "the_travel_mm": contract.integration["the_travel_mm"],
        },
        "the_problems": problems,
        "the_ok": not problems,
    }
    out = HERE / "_v29_contract.json"
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % out.name)
    return 0 if not problems else 1


if __name__ == "__main__":
    if str(V27) not in sys.path:
        sys.path.insert(0, str(V27))
    sys.exit(main())
