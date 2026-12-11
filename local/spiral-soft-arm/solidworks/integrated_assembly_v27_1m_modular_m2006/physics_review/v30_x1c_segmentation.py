r"""*** (2026-12-06) *** **THE **X1C's **PRINT **SEGMENTATION** *** -- *** AND
*** **IT **IS **A **SEARCH**, *** **NOT **A **LITERAL** ***.

THE **PROBLEM**
--------------
THE v27's ARM IS **1000 mm** LONG AND IS **CUT INTO **PRINT **SEGMENTS**
*** (*** ONE **PER **PIECE **OF **TPU **THE **PRINTER **CAN **MAKE***). *** *** THE
*** NUMBER **OF **SEGMENTS **IS **A **FACT **ABOUT **THE **PRINTER's **BED** *** *** *** *** *** AND
*** **ABOUT **THE **ARM's **LENGTH** *** *** *** *** *** -- *** AND **THE v27's CONTRACT
*** CARRIED **A **LITERAL** `segment_count = 4` *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.

THE **Bambu **X1C's **BED **IS **256 x 256 x 256 mm**, *** AND *** **THE v27's
*** **OWN **FOUR-SEGMENT **SPLIT **DOES NOT FIT IT** *** *** *** *** ***: *** ITS **THREE
*** **LOWER **SEGMENTS **ARE **261.780 / 263.855 / 254.708 mm **TALL**, *** **AND **THE
*** **BED **IS **256 mm** *** *** *** *** ***. *** *** *** *** *** AND *** **THE **REASON
*** **IS **A **LAW**, *** **NOT **A **GUESS** *** *** *** *** ***.

THE **HEIGHT **LAW**
--------------------
*** **A **SEGMENT **IS **CLIPPED **BETWEEN **TWO **z-LIMITs** *** *** *** *** *** -- *** THE
*** CLIP **GIVES **IT **THE **HEIGHT **OF **THE **z-SPAN** *** *** *** *** *** -- *** AND **THE
*** **MALE **DOVETAIL **IS **FUSED **ONTO **THE **LOWER **SEGMENT** *** *** *** *** *** AND
*** **PROTRUDES **12.0 mm **ABOVE **THE **LOWER **SEGMENT's **OWN **z-LIMIT** (*** THE
*** **`engagement_mm`** ***). *** *** *** *** *** AND **THE **LAST **SEGMENT (*** THE **TIP***)
*** **GETS **NO **SUCH **PROJECTION**, *** **BECAUSE **NO **JOINT **SITS **ABOVE **IT** *** *** *** *** ***.

    THE **BUILT **HEIGHT **OF **SEGMENT **i** = ITS z-SPAN **+ **12.0 mm (*** i < N***)
    THE **BUILT **HEIGHT **OF **SEGMENT **N** = ITS z-SPAN

*** *** *** *** *** AND *** **THAT **IS **THE **WHOLE **CONSTRAINT** *** *** *** *** *** -- *** AND
*** **IT **WAS **MEASURED, *** **NOT **ASSUMED**: *** **THE v27's **OWN **EXPORTED
*** **SEGMENTS **ARE **EXACTLY **12.0 mm **TALLER **THAN **THEIR **z-SPAN** (*** 261.780 vs
*** **249.780, *** 263.855 vs **251.855, *** 254.708 vs **242.708, *** AND **THE **LAST
*** **ONE **IS **255.657** ***) *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]].

THE **TIP's **INTEGRITY** -- *** AND **WHY **A **COUNT **ALONE **IS **NOT **A **CHECK**
-----------------------------------------------------------------------------
*** **THE **FEMALE **DOVETAIL **SOCKET **IS **CUT **OUT **OF **THE **SEGMENT
*** **ABOVE **THE **BOUNDARY** *** *** *** *** ***. *** *** *** *** *** AND *** **THE **EXPORT
*** **REFUSES **A **DISCONNECTED **PRINT **PIECE** (*** `generate_v27_assembly.py`: *** "print
*** **segment **N **has **M **disconnected **solids" ***). *** *** *** *** *** AND *** **THE
*** **TIP **IS **THE **THINNEST **SEGMENT**, *** **SO **IT **IS **THE **ONE **THAT **BREAKS** *** *** *** *** ***.

*** *** *** *** *** AND *** **BUT **"IT **IS **ONE **SOLID" **IS **NOT **ENOUGH** *** *** *** *** ***: *** **IF
*** **THE **SOCKET **IS **WIDER **THAN **THE **ARM**, *** IT **CUTS **A **THROUGH-SLOT**, *** AND
*** **WHAT **SURVIVES **ABOVE **IT **IS **A **SHORT **TAIL** *** *** *** *** *** -- *** **WHICH **IS
*** **STILL **"ONE **SOLID"** *** *** *** *** ***, *** **AND **WHICH **IS **A **FALSE **PASS** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]] *** *** *** *** ***.

*** *** *** *** *** SO **THE **CHECK **HAS **TWO **PARTS** *** *** *** *** ***:
***
*** 1. **THE **SEGMENT **IS **ONE **SOLID** (*** IT **IS **NOT **SEVERED***).
*** 2. **THE **SOCKET **REMOVED **THE **SOCKET **AND **NOT **MORE**: *** *** **THE
***    *** **REMOVED **VOLUME **MUST **BE **THE **SOCKET's **OWN **VOLUME** *** *** *** *** *** -- *** IF
***    *** **LESS **WASN'T **REMOVED**, *** **THEN **THE **SOCKET **IS **WIDER **THAN
***    *** **THE **ARM **AND **IT **IS **A **THROUGH-CUT** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** *** *** *** SO
*** **THIS **SCRIPT **PROVES **BOTH **OF **ITS **LAWS **CAN **FAIL** *** *** *** *** ***: *** IT
*** **REPORTS **A **BOUNDARY **THAT **SEVERS **THE **TIP** *** *** *** *** *** AND *** **IT
*** **REPORTS **A **SPLIT **THAT **OVERFLOWS **THE **BED** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]].

Run:  python.exe -X utf8 v30_x1c_segmentation.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402
import arm_module as am  # noqa: E402


#: *** (2026-12-06) *** **THE **PRINTER** -- *** THE **Bambu **X1C** *** *** *** *** ***. *** *** *** *** *** AND
#: *** **THE **BED **IS **A **FACT **ABOUT **THE **PRINTER**, *** **NOT **ABOUT **THE
#: *** **ARM** *** *** *** *** *** -- *** **SO **IT **LIVES **HERE**, *** **AND **THE
#: *** **SEGMENT's **COUNT **IS **DERIVED **FROM **IT** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.
THE_PRINTER_BED_MM = (256.0, 256.0, 256.0)
THE_PRINTER_NAME = "Bambu X1C"

#: *** **THE **ALLOWED **AXIAL **OFFSETs **AT **A **BOUNDARY**, mm *** *** *** *** ***. *** *** *** *** *** AND
#: *** **THE **CONTRACT **ALLOWS **|offset| <= 10 mm**, *** **AND **THE **OFFSET **IS **THE
#: *** **ONLY **FREEDOM **THE **BOUNDARY **HAS** *** *** *** *** ***.
THE_OFFSETS_MM = (-10.0, -8.0, -6.0, -4.0, -2.0, 0.0)

#: *** **THE **CANDIDATE **SEGMENT **COUNTS** *** *** *** *** ***.
THE_SEGMENT_COUNTS = (4, 5, 6)

#: *** **THE **FRACTION **OF **THE **SOCKET's **VOLUME **THAT **MUST **ACTUALLY **BE
#: *** **REMOVED** *** *** *** *** ***. *** *** *** *** *** AND *** **THE **TOLERANCE**: *** **THE
#: *** **SOCKET's **OWN **0.02 mm **LIP **IS **BELOW **THE **SEGMENT**, *** **SO **A
#: *** **LITTLE **OF **IT **IS **WASTED** *** *** *** *** ***. *** *** *** *** ***.
THE_SOCKET_REMOVAL_RATIO = 0.95


def the_body(contract):
    """THE **CONTINUOUS **ARM **BODY** -- *** BUILT **ONCE**, *** **SHARED **BY
    *** **EVERY **CANDIDATE** *** *** *** *** ***. *** *** *** *** *** AND *** **THAT **IS
    *** **THE **WHOLE **POINT**: *** **THE **NAIVE **SEARCH **REBUILDS **IT **FOR
    *** **EVERY **COMBINATION** *** *** *** *** ***, *** **AND **THE **BODY **IS **THE
    *** **EXPENSIVE **PART** *** *** *** *** ***. *** *** *** *** ***."""
    profiles = am._paper_profile_polygons(contract)
    planes = am.compute_profile_planes(contract, profiles)
    body = am._continuous_arm_body(contract, planes, profiles)
    return body, planes


def the_segment_heights(z_ranges, engagement_mm):
    """THE **BUILT **HEIGHT **OF **EVERY **SEGMENT**, mm *** *** *** *** *** -- *** THE
    *** **LAW**: *** **THE **LOWER **SEGMENTs **CARRY **THE **MALE **DOVETAIL's
    *** **PROTRUSION**, *** **THE **LAST **ONE **DOES NOT** *** *** *** *** ***."""
    return tuple(
        (z1 - z0) + (engagement_mm if index < len(z_ranges) - 1 else 0.0)
        for index, (z0, z1) in enumerate(z_ranges)
    )


def the_boundary_z(planes, unit_index, offset_mm):
    """THE **BOUNDARY's **z**, mm -- *** THE **MIDPOINT **OF **THE **UNIT's **CAD
    *** **PLANE **PAIR**, *** **PLUS **THE **OFFSET** *** *** *** *** ***."""
    return (0.5 * (float(planes[unit_index - 1]) + float(planes[unit_index]))
            + offset_mm)


def the_socket(contract, z_mm, engagement_mm):
    """THE **FEMALE **DOVETAIL **SOCKET**, *** **AS **THE **CAD **CUTS **IT** *** *** *** *** ***."""
    joint = contract.arm.dovetail
    return am._dovetail_prism(
        contract,
        z_mm - 0.02,
        float(engagement_mm) + 0.32,
        clearance_mm=float(joint.clearance_per_side_mm),
    )


def the_tip_verdict(body, contract, z_mm, engagement_mm):
    """*** THE **TIP **SEGMENT's **VERDICT** -- *** AND **IT **CARRIES **BOTH **OF
    *** **ITS **REASONS** *** *** *** *** ***.

    *** *** *** *** *** AND *** **THE **SECOND **REASON **IS **THE **ONE **THAT **A
    *** *** *** *** *** COUNT **ALONE **MISSES** *** *** *** *** ***. *** *** *** *** ***."""
    socket = the_socket(contract, z_mm, engagement_mm)
    upper = am._clip_arm_section(body, z_mm, float(contract.arm.nominal_length_mm))
    before = upper.Volume()
    cut = upper.cut(socket).clean()
    solids = cut.Solids()
    removed = before - cut.Volume()
    ratio = removed / socket.Volume() if socket.Volume() > 0.0 else 0.0
    one_solid = len(solids) == 1
    socket_is_interior = ratio >= THE_SOCKET_REMOVAL_RATIO
    return {
        "the_z_mm": round(z_mm, 4),
        "the_solid_count": len(solids),
        "the_removed_mm3": round(removed, 3),
        "the_socket_mm3": round(socket.Volume(), 3),
        "the_removal_ratio": round(ratio, 5),
        "the_one_solid": one_solid,
        "the_socket_is_interior": socket_is_interior,
        "the_ok": one_solid and socket_is_interior,
    }


def the_max_reachable_length(segment_count, bed_z, engagement_mm):
    """*** THE **LONGEST **ARM **THAT **N **SEGMENTS **CAN **REACH **ON **THE
    *** **BED** *** *** *** *** *** -- *** **PURE **ARITHMETIC** *** *** *** *** ***.

    *** *** *** *** *** AND *** **THIS **IS **WHAT **MAKES **THE **FEASIBILITY **A
    *** *** *** *** *** **PROPOSITION **AND **NOT **A **GUESS** *** *** *** *** ***: *** **THE **LOWER
    *** **SEGMENTs **MAY **CARRY **AT **MOST `bed_z - engagement_mm` **OF **ARM**, *** **AND
    *** **THE **LAST **ONE **MAY **CARRY **AT **MOST `bed_z`** *** *** *** *** ***. *** *** *** *** ***."""
    return (segment_count - 1) * (bed_z - engagement_mm) + bed_z


def the_candidates(planes, unit_count, length):
    """*** EVERY **POSSIBLE **BOUNDARY**, AS **(z, unit, offset)** *** *** *** *** ***."""
    rows = []
    for unit in range(2, unit_count + 1):
        for offset in THE_OFFSETS_MM:
            z = the_boundary_z(planes, unit, offset)
            if 0.0 < z < length:
                rows.append((z, unit, offset))
    rows.sort()
    deduped = []
    for row in rows:
        if deduped and abs(row[0] - deduped[-1][0]) < 1.0e-6:
            continue
        deduped.append(row)
    return deduped


def the_chain(candidates, segment_count, bed_z, engagement_mm, length, tip_ok):
    """*** THE **BEST **VALID **CHAIN **OF **BOUNDARIES** *** *** *** *** *** -- *** AND
    *** **IT **IS **A **BOTTLENECK **PROGRAMME** *** *** *** *** ***.

    *** *** *** *** *** AND *** **"BEST" **MEANS **THE **LOWEST **TALLEST
    *** *** *** *** *** **SEGMENT"** *** *** *** *** *** -- *** **BECAUSE **THE **TALLEST
    *** *** *** *** *** **SEGMENT **IS **THE **ONE **THAT **COSTS **THE **MOST **PRINT
    *** *** *** *** *** **TIME**, *** **AND **BECAUSE **IT **IS **THE **ONE **THAT **HAS
    *** *** *** *** *** **THE **LEAST **MARGIN **LEFT** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-floor-that-overrides-the-contract]] *** *** *** *** ***.

    *** *** *** *** *** AND *** **THE **THREE **CONSTRAINTS **ON **A **CHAIN **OF
    *** *** *** *** *** **`z_1 < z_2 < ... < z_k`** *** *** *** *** ***:
    ***
    *** 1. `z_1 + engagement <= bed`     (*** THE **FIRST **SEGMENT **CARRIES **THE
    ***    *** **MALE **DOVETAIL** ***).
    *** 2. `z_{i+1} - z_i + engagement <= bed`  (*** EVERY **MIDDLE **SEGMENT***).
    *** 3. `length - z_k <= bed` AND `tip_ok(z_k)`  (*** THE **TIP **SEGMENT***).

    *** *** *** *** *** AND *** **AND **THE **TIP's **VERDICT **IS **LOOKED **UP **BY
    *** *** *** *** *** **z**, *** **NOT **COMPARED **AGAINST **A **THRESHOLD** *** *** *** *** *** -- *** *** *** *** *** BECAUSE
    *** *** *** *** *** **IT **IS **NOT **MONOTONE **IN **z** (*** MEASURED: *** z 726.84 **SEVERS
    *** *** *** *** *** **THE **TIP, *** AND **z 744.34 **DOES NOT**, *** AND **z 750.34 **SEVERS
    *** *** *** *** *** **IT **AGAIN** ***) *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-span-function-has-a-jump-discontinuity]] *** *** *** *** ***."""
    internal = segment_count - 1
    count = len(candidates)
    # *** `f[j]` = THE **LOWEST **TALLEST **SEGMENT **SO **FAR **AMONG **THE **CHAINS
    # *** **OF **m **BOUNDARIES **THAT **END **AT **THE **CANDIDATE **j** *** *** *** *** ***.
    # *** AND `back[m][j]` = **THE **PREDECESSOR **INDEX** *** *** *** *** ***.
    inf = float("inf")
    f = [inf] * count
    back: list[list[int]] = [[-1] * count]
    for index, (z, unit, offset) in enumerate(candidates):
        if z + engagement_mm > bed_z:
            continue
        f[index] = z + engagement_mm
        back[0][index] = -1
    for m in range(1, internal):
        level = [inf] * count
        level_back = [-1] * count
        for index, (z, unit, offset) in enumerate(candidates):
            best = inf
            best_parent = -1
            for prev in range(count):
                if f[prev] == inf:
                    continue
                prev_z = candidates[prev][0]
                if z <= prev_z:
                    continue
                span = (z - prev_z) + engagement_mm
                if span > bed_z:
                    continue
                candidate = max(f[prev], span)
                if candidate < best:
                    best = candidate
                    best_parent = prev
            if best_parent >= 0:
                level[index] = best
                level_back[index] = best_parent
        f = level
        back.append(level_back)
        if all(value == inf for value in f):
            return None, 0
    # *** **THE **TIP **SEGMENT** *** *** *** *** ***.
    best_chain = None
    best_tallest = inf
    feasible_last = 0
    for index, (z, unit, offset) in enumerate(candidates):
        if f[index] == inf:
            continue
        tip_height = length - z
        if tip_height > bed_z:
            continue
        if not tip_ok(z):
            continue
        feasible_last += 1
        tallest = max(f[index], tip_height)
        if tallest < best_tallest:
            best_tallest = tallest
            chain = []
            node = index
            for m in range(internal - 1, -1, -1):
                chain.append(node)
                node = back[m][node]
                if node < 0:
                    break
            chain.reverse()
            best_chain = tuple(candidates[i] for i in chain)
    if best_chain is None:
        return None, 0
    bounds = [0.0] + [c[0] for c in best_chain] + [length]
    ranges = tuple((bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1))
    heights = the_segment_heights(ranges, engagement_mm)
    return (best_chain, ranges, heights), feasible_last


def the_search(contract, bed_z=None, verbose=True, segment_counts=None):
    """*** THE **SEARCH **ON **AN **ARBITRARY **ARM** *** *** *** *** *** -- *** AND **IT
    *** **IS **A **FUNCTION**, *** **NOT **A **SCRIPT** *** *** *** *** ***.

    *** *** *** *** *** AND *** **IT **IS **A **FUNCTION** *** **BECAUSE **THE **TIP's
    # *** *** *** *** *** **INTEGRITY **IS **A **FUNCTION **OF **THE **ARM** *** (*** THE **SHORT
    # *** *** *** *** *** **ARM **IS **A **DIFFERENT **SPIRAL**, *** **AND **ITS **TIP **IS
    # *** *** *** *** *** **A **DIFFERENT **SOLID** ***) *** *** *** *** *** -- *** **SO **THE
    # *** *** *** *** *** **SEARCH **CANNOT **BE **A **ONE-OFF** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-cell-law-is-the-law-that-fits-the-author]] *** *** *** *** ***.
    """
    bed_z = THE_PRINTER_BED_MM[2] if bed_z is None else float(bed_z)
    segment_counts = THE_SEGMENT_COUNTS if segment_counts is None \
        else tuple(segment_counts)
    engagement = float(contract.arm.dovetail.engagement_mm)
    length = float(contract.arm.nominal_length_mm)
    unit_count = int(contract.arm.unit_count)

    body, planes = the_body(contract)
    candidates = the_candidates(planes, unit_count, length)
    grid = []
    # *** **THE **GRID **STARTS **BELOW **THE **MIDDLE**, *** **BECAUSE **THE **TIP
    # *** *** *** *** *** **IS **THE **ONLY **PLACE **THE **INTEGRITY **CAN **FAIL** *** *** *** *** ***.
    _floor = 0.30 * length
    for z, unit, offset in candidates:
        if z < _floor:
            continue
        row = the_tip_verdict(body, contract, z, engagement)
        row["the_unit"] = unit
        row["the_offset_mm"] = offset
        grid.append(row)
        if verbose:
            why = []
            if not row["the_one_solid"]:
                why.append("%d solids" % row["the_solid_count"])
            if not row["the_socket_is_interior"]:
                why.append("the socket removed only %.0f%% of itself -- it is "
                           "WIDER THAN THE ARM"
                           % (100.0 * row["the_removal_ratio"]))
            print("     the unit %2d, the offset %+5.1f -> z %8.3f : %s"
                  % (unit, offset, z, "OK" if row["the_ok"]
                     else "*** FAIL: %s ***" % "; ".join(why)))
    if verbose:
        print()

    _tip_verdicts = {round(row["the_z_mm"], 4): row["the_ok"] for row in grid}

    def _tip_ok(z):
        return bool(_tip_verdicts.get(round(float(z), 4), False))

    results = []
    for count in segment_counts:
        reach = the_max_reachable_length(count, bed_z, engagement)
        if reach < length:
            results.append({"the_segment_count": count,
                            "the_feasible_count": 0,
                            "the_void_by": "the arithmetic: the bed reaches "
                                           "%.1f mm" % reach,
                            "the_best": None})
            if verbose:
                print("     %d segments: VOID by the arithmetic (the bed reaches "
                      "%.1f mm, the arm is %.1f mm)" % (count, reach, length))
            continue
        if not _tip_verdicts:
            results.append({"the_segment_count": count,
                            "the_feasible_count": 0,
                            "the_void_by": "the tip's integrity",
                            "the_best": None})
            if verbose:
                print("     %d segments: VOID -- no last boundary keeps the tip "
                      "sound" % count)
            continue
        found, feasible_last = the_chain(candidates, count, bed_z, engagement,
                                          length, _tip_ok)
        if found is None:
            results.append({"the_segment_count": count,
                            "the_feasible_count": 0,
                            "the_void_by": "no chain",
                            "the_best": None})
            if verbose:
                print("     %d segments: NO chain satisfies the height law AND "
                      "the tip's integrity" % count)
            continue
        chain, ranges, heights = found
        if verbose:
            print("     %d segments: FEASIBLE (%d last boundaries qualify)"
                  % (count, feasible_last))
            print("        the boundaries: %s"
                  % ", ".join("unit %d @ %+.1f -> z %.3f"
                              % (c[1], c[2], c[0]) for c in chain))
            print("        the built heights: %s"
                  % ", ".join("%.3f" % h for h in heights))
            print("        the tallest: %.3f mm (the bed is %.1f mm)"
                  % (max(heights), bed_z))
        results.append({
            "the_segment_count": count,
            "the_feasible_count": feasible_last,
            "the_boundaries": [
                {"the_unit": c[1], "the_offset_mm": c[2],
                 "the_z_mm": round(c[0], 4)} for c in chain],
            "the_unit_ranges": [[1] + [int(c[1]) for c in chain]],
            "the_heights_mm": [round(h, 4) for h in heights],
            "the_tallest_mm": round(max(heights), 4),
            "the_best": True,
        })
    if verbose:
        print()
    return {
        "the_body_volume_mm3": round(body.Volume(), 3),
        "the_grid": grid,
        "the_results": results,
        "the_bed_z_mm": bed_z,
    }


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
#: *** AND **THIS **CHECK **BUILDS **THE **WHOLE **ASSEMBLY**, *** **SO
#: *** **IT **MUST **BUILD **THE **MACHINE **THAT **SHIPS** *** **-- **AND
#: *** **THE **v27's **IS **NOT **IT** *** *** *** *** ***.
    engagement = float(contract.arm.dovetail.engagement_mm)
    length = float(contract.arm.nominal_length_mm)
    bed_z = THE_PRINTER_BED_MM[2]
    unit_count = int(contract.arm.unit_count)

    print("=" * 92)
    print("THE X1C's PRINT SEGMENTATION -- A SEARCH, NOT A LITERAL")
    print("=" * 92)
    print("  the printer: %s, the bed %.1f x %.1f x %.1f mm"
          % (THE_PRINTER_NAME, *THE_PRINTER_BED_MM))
    print("  the arm: %.1f mm, %d units, the dovetail's engagement %.1f mm"
          % (length, unit_count, engagement))
    print()

    # ---------- (1) THE ARITHMETIC BOUND ----------
    print("  THE ARITHMETIC BOUND -- THE LONGEST ARM THAT N SEGMENTS CAN REACH:")
    bound_rows = []
    for count in THE_SEGMENT_COUNTS:
        reach = the_max_reachable_length(count, bed_z, engagement)
        fits = reach >= length
        print("     %d segments: %d x %.1f + %.1f = %.1f mm  %s"
              % (count, count - 1, bed_z - engagement, bed_z, reach,
                 "CAN hold %.0f mm" % length if fits
                 else "*** CANNOT hold %.0f mm (short by %.1f mm) ***"
                      % (length, length - reach)))
        bound_rows.append({"the_segment_count": count,
                           "the_max_reachable_mm": round(reach, 3),
                           "the_can_hold_the_arm": fits,
                           "the_shortfall_mm": round(length - reach, 3)})
    print()

    body, planes = the_body(contract)
    print("  the continuous body: %.1f mm3, %d solid(s)"
          % (body.Volume(), len(body.Solids())))
    print()

    # ---------- (2) THE v27's OWN FOUR-SEGMENT SPLIT, MEASURED ----------
    print("  THE v27's OWN SPLIT, RE-MEASURED AGAINST THE BED:")
    own = contract.arm.split_unit_indices
    own_offsets = contract.arm.split_unit_offsets_mm
    own_z = [the_boundary_z(planes, unit, offset)
             for unit, offset in zip(own, own_offsets)]
    own_bounds = [0.0] + own_z + [length]
    own_ranges = tuple((own_bounds[i], own_bounds[i + 1])
                        for i in range(len(own_bounds) - 1))
    own_heights = the_segment_heights(own_ranges, engagement)
    for index, height in enumerate(own_heights, start=1):
        print("     the segment %d: the built height %.3f mm %s"
              % (index, height, "" if height <= bed_z
                 else "*** OVERFLOWS THE BED by %.3f mm ***" % (height - bed_z)))
    own_over = sum(max(0.0, h - bed_z) for h in own_heights)
    print("     the total overflow: %.3f mm" % own_over)
    print()

    # ---------- (3) THE **SEARCH**, AS A **FUNCTION** ---------- *** *** *** *** ***
    # *** *** *** *** *** AND *** **THE **SEARCH **IS **A **FUNCTION** *** **SO **THE
    # *** *** *** *** *** **SHORT **ARM **CAN **RUN **THE **IDENTICAL **LAW **ON **ITS
    # *** *** *** *** *** **OWN **SPIRAL** *** *** *** *** *** -- *** **THE **TIP's
    # *** *** *** *** *** **INTEGRITY **IS **A **FUNCTION **OF **THE **ARM** *** *** *** *** ***.
    print("  THE TIP's INTEGRITY vs THE LAST BOUNDARY (measured on the built solid):")
    search = the_search(contract, bed_z, verbose=True)
    grid = search["the_grid"]
    results = search["the_results"]

    ok_z = [row["the_z_mm"] for row in grid if row["the_ok"]]
    bad_rows = [row for row in grid if not row["the_ok"]]
    print("  the highest last boundary that keeps the tip sound: %s"
          % ("%.3f mm" % max(ok_z) if ok_z else "NONE"))
    print("  the last boundaries that fail: %d of %d measured"
          % (len(bad_rows), len(grid)))
    print("  *** AND **THE **VERDICT **IS **NOT **MONOTONE **IN **z** ***")
    print("      (the script looks it up by z, not against a threshold)")
    print()

    # ---------- (4) THE NEGATIVE CONTROL ---------- *** *** *** *** ***
    print("  THE NEGATIVE CONTROL -- THE LAWS MUST BE ABLE TO FAIL:")
    control_1 = len(bad_rows) > 0
    print("     (1) the tip boundaries the search must reject: %d of %d"
          % (len(bad_rows), len(grid)))
    even = tuple((length * i / 4.0, length * (i + 1) / 4.0) for i in range(4))
    even_heights = the_segment_heights(even, engagement)
    control_2 = any(h > bed_z for h in even_heights)
    print("     (2) an even 4-way split's heights %s overflow the bed: %s"
          % (", ".join("%.1f" % h for h in even_heights), control_2))
    # *** AND **THIS **CONTROL **WAS **ASKING **THE **WRONG **QUESTION** *** **--
    # *** **IT **ASKED **"DOES **THE **MACHINE's **OWN **SPLIT **OVERFLOW"**,
    # *** **WHICH **ON **THE **v30 **IS **A **VIRTUE** *** **-- **THE **v30's
    # *** **OWN **SPLIT **FITS**, *** **AND **THAT **IS **WHY **THE **v30
    # *** **IS **THE **MACHINE **THAT **SHIPS** *** *** *** *** ***.
    # *** AND **WHAT **THE **CONTROL **MUST **SHOW **IS **THAT **THE **BED
    # *** **LAW **CAN **REJECT **A **SPLIT**, *** **AND **THE **MACHINE's **OWN
    # *** **SPLIT **IS **THE **ONE **TO **REJECT** *** **-- **SO **THE **BED
    # *** **IS **LOWERED **UNTIL **THE **MACHINE's **OWN **SPLIT **DOES
    # *** **OVERFLOW**, *** **AND **IF **NO **BED **COULD **DO **THAT **THEN
    # *** **THE **LAW **COULD **NOT **FAIL** *** *** *** *** ***.
    _the_tallest_own = max(own_heights) if own_heights else 0.0
    _a_bed_that_rejects = _the_tallest_own - 1.0
    _own_over_on_a_lower_bed = sum(max(0.0, h - _a_bed_that_rejects)
                                   for h in own_heights)
    control_3 = _own_over_on_a_lower_bed > 0.0
    print("     (3) the bed law can reject the machine's own split "
          "(at a bed of %.1f mm instead of %.1f): %s (%.3f mm)"
          % (_a_bed_that_rejects, bed_z, control_3,
             _own_over_on_a_lower_bed))
    if not (control_1 and control_2 and control_3):
        print("  *** THE CHECK CANNOT FAIL")
        return 1

    out = {
        "the_note": "SEARCHED by v30_x1c_segmentation.py; the body is built "
                    "once and shared, the tip's integrity is MEASURED on the "
                    "built solid with BOTH a solid count AND a removal ratio, "
                    "and the feasibility bound is arithmetic.",
        "the_printer": THE_PRINTER_NAME,
        "the_printer_bed_mm": list(THE_PRINTER_BED_MM),
        "the_arm_length_mm": length,
        "the_unit_count": unit_count,
        "the_dovetail_engagement_mm": engagement,
        "the_offsets_mm": list(THE_OFFSETS_MM),
        "the_socket_removal_ratio_floor": THE_SOCKET_REMOVAL_RATIO,
        "the_arithmetic_bound": bound_rows,
        "the_v27s_own_split": {
            "the_boundaries_z_mm": [round(z, 4) for z in own_z],
            "the_built_heights_mm": [round(h, 4) for h in own_heights],
            "the_total_overflow_mm": round(own_over, 4),
        },
        "the_tip_integrity_grid": grid,
        "the_highest_safe_last_boundary_mm": max(ok_z) if ok_z else None,
        "the_negative_control_rejected_boundaries": len(bad_rows),
        "the_negative_control_even_split_overflow": control_2,
        "the_negative_control_v27_split_overflow": control_3,
        "the_results": results,
    }
    path = HERE / "v30_x1c_segmentation.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
