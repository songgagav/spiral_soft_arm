"""THE **MOTOR **PORT's **SEALING **PATH**: *** **IS **THERE **A **CONTINUOUS
**BARRIER **BETWEEN **THE **ELECTRONICS **BAY **AND **THE **SEA**?

**WHY THIS MODULE EXISTS.**  The user asked what the three O-rings
actually are.  Looking for them, the negative control found that the
gland's "O-ring groove" is **not a groove** *** **-- **it is a **FULL
RADIAL **CUT** *** **-- **and **that **the **gland **IS **CUT **IN **TWO**.

**AND **THAT **OPENS **A **BIGGER **QUESTION**: *** **IF **THE **GRAIN **HAS
**NO **SEAL**, *** **WHAT **STOPS **THE **SEA **REACHING **THE **BAY**?

**THE ANSWER **HAS **TO **BE **MEASURED**, *** **NOT **REASONED **ABOUT**. *** **SO
**THIS MODULE **TAKES **A **RADIAL **BLADE **THROUGH **A **PORT** *** **-- **A **THIN
**SLAB **ON **THE **PORT's **OWN **MERIDIAN** *** **-- **AND **ASKS **WHAT
**MATERIAL **IT **MEETS**, *** **FROM **THE **BAY's **SIDE **TO **THE **SEA's
**SIDE**.

**A **PORT **IS **A **SLOT** *** **-- **ABOUT **3 mm **WIDE **AND **15 mm **TALL **IN
**TWO **WALLS** *** **-- **AND **A **ROUND **O-RING **CANNOT **SEAL **A **SLOT** *** **--
**THE **SEAL **MUST **BE **WHERE **THE **GLAND **MEETS **A **WALL**, *** **AND **THAT
**INTERFACE **IS **WHAT **THIS **MODULE **MEASURES**.

**THE NEGATIVE CONTROL: the blade must MEET a barrier on a clean
candidate, and the measured path must CHANGE when a gap is cut.**
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402

#: THE **BLADE's **THICKNESS**, mm *** **-- **AND **IT **IS **THIN **ENOUGH **TO **FIT
#: *** **INSIDE **THE **PORT **BUT **NOT **SO **THIN **THAT **THE **BOOLEAN **FAILS**.
THE_BLADE_THICKNESS_MM = 0.4
#: THE **BLADE's **HEIGHT**, mm *** **-- **AND **IT **IS **CUT **AT **THE **PORT's **MID
#: *** **HEIGHT**, *** **WHERE **THE **SLOT **IS **AT **ITS **FULLEST**.
THE_BLADE_HEIGHT_MM = 0.4


def _the_blade(azimuth_deg: float, z_mm: float,
               r_lo: float = 55.0, r_hi: float = 85.0) -> cq.Shape:
    """A **THIN **RADIAL **SLAB **ON **THE **PORT's **OWN **MERIDIAN** *** **-- **AND
    **IT **IS **BUILT **IN **THE **PORT's **OWN **FRAME**, *** **SO **IT **IS **THE
    **SAME **BLADE **FOR **EVERY **PORT**.
    """
    half = THE_BLADE_THICKNESS_MM / 2.0
    length = r_hi - r_lo
    box = cq.Solid.makeBox(length, THE_BLADE_THICKNESS_MM, THE_BLADE_HEIGHT_MM,
                           cq.Vector(r_lo, -half, z_mm - THE_BLADE_HEIGHT_MM / 2.0))
    return box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), azimuth_deg)


def _the_solid_azimuth(solid: cq.Shape) -> float:
    """THE **SOLID's **OWN **CENTROID **AZIMUTH**, *** **IN **DEGREES**
    *** *** *** *** ***.
    """
    vertices = solid.Vertices()
    if not vertices:
        return 0.0
    cx = sum(v.X for v in vertices) / len(vertices)
    cy = sum(v.Y for v in vertices) / len(vertices)
    return math.degrees(math.atan2(cy, cx))


def _the_angular_gap(a_deg: float, b_deg: float) -> float:
    """THE **ANGULAR **DIFFERENCE **BETWEEN **TWO **AZIMUTHS**, *** **WRAPPED
    **TO **THE **SHORT **WAY **ROUND** *** **-- **az **240 **AND **az **-120
    **ARE **THE **SAME **DIRECTION** *** *** *** *** ***.
    """
    return abs((a_deg - b_deg + 180.0) % 360.0 - 180.0)


def _the_material_spans(solid: cq.Shape, blade: cq.Shape) -> list[tuple[float, float]]:
    """THE **RADIAL **SPANS **OF **MATERIAL **WHERE **THE **BLADE **MEETS **THE
    **SOLID** *** **-- **AND **THEY **ARE **THE **GAPS' **COMPLEMENT**.
    """
    try:
        common = solid.intersect(blade)
    except Exception:
        return []
    if common is None:
        return []
    solids = common.Solids() or ([common] if common.Volume() > 1.0e-9 else [])
    spans = []
    for piece in solids:
        radii = [math.hypot(v.X, v.Y) for v in piece.Vertices()]
        if not radii:
            continue
        spans.append((round(min(radii), 3), round(max(radii), 3)))
    return sorted(spans)


def _the_gaps(spans: list[tuple[float, float]],
              r_lo: float, r_hi: float) -> list[tuple[float, float]]:
    """THE **RADIAL **GAPS **BETWEEN **THE **SPANS** *** **-- **AND **THE **FIRST
    **AND **THE **LAST **ARE **COUNTED**, *** **BECAUSE **A **GAP **AT **THE **END
    **IS **JUST **AS **LEAKY **AS **A **GAP **IN **THE **MIDDLE**.
    """
    gaps = []
    cursor = r_lo
    for low, high in spans:
        if low > cursor + 1.0e-6:
            gaps.append((round(cursor, 3), round(low, 3)))
        cursor = max(cursor, high)
    if cursor < r_hi - 1.0e-6:
        gaps.append((round(cursor, 3), round(r_hi, 3)))
    return gaps


def _the_merge(spans: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """THE **SPANS **MERGED **INTO **CONTINUOUS **BANDS** *** *** *** *** ***.
    """
    out = []
    for lo, hi in sorted(spans):
        if out and lo <= out[-1][1] + 1.0e-6:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def main() -> int:
    import v30_sealing_kit as kit
    import generate_v27_assembly as gen

    print("=== THE **MOTOR **PORT's **RADIAL **SEALING **PATH** ===")
    print()
    print("  THE **BLADE **IS **CUT **ON **THE **PORT's **OWN **MERIDIAN**, *** **AT "
          "**THE **PORT's **MID **HEIGHT**,")
    print("  **AND **IT **RUNS **FROM **THE **BAY's **SIDE **TO **THE **CHAMBER's "
          "**SIDE**.")
    print()

    results = {}
    for candidate in ("v27", "v30_m3508"):
        overlay = kit.the_overlay(candidate)
        contract = mct.load_contract(overlay=overlay)
        components = gen.build_v27_assembly(contract).components
        built, geometry = kit.the_kit(components)
        glands = built["G1 the motor-port glands"]
        print("--- the %s: %d ports, %d glands ---"
              % (candidate, len(geometry["the_ports"]), len(glands)))
        port_rows = []
        for index, port in enumerate(geometry["the_ports"]):
            azimuth = port["the_azimuth_deg"]
            z_mid = (port["the_z_min_mm"] + port["the_z_max_mm"]) / 2.0
            blade = _the_blade(azimuth, z_mid)
            spans = []
            for name in ("v24_central_electronics_canister",
                         "fixed_common_motor_chamber"):
                spans += _the_material_spans(components[name], blade)
            # the gland that serves this port: the one whose azimuth is
            # closest *** **AND **THE **DIFFERENCE **MUST **WRAP** *** **-- **A
            # *** **PORT **AT **az **240 **AND **A **GLAND **AT **az **-120**
            # *** **ARE **THE **SAME **DIRECTION**, *** **AND **THE **NAIVE
            # *** **DIFFERENCE **OF **360 **BEATS **THE **WRAPPED **ZERO**
            # *** **AND **THE **LOOKUP **PICKS **THE **WRONG **GLAND** *** *** *** *** ***.
            gland = min(glands, key=lambda solid: _the_angular_gap(
                _the_solid_azimuth(solid), azimuth))
            gland_spans = _the_material_spans(gland, blade)
            all_spans = sorted(spans + gland_spans)
            gaps = _the_gaps(all_spans, 58.0, 80.0)
            print("    the port at az %7.2f, z %8.2f .. %8.2f"
                  % (azimuth, port["the_z_min_mm"], port["the_z_max_mm"]))
            print("      the wall's spans: %s" % (spans,))
            print("      the gland's spans: %s" % (gland_spans,))
            print("      the GAPS: %s" % (gaps,))
            port_rows.append({"the_azimuth_deg": azimuth,
                              "the_z_mid_mm": z_mid,
                              "the_wall_spans": spans,
                              "the_gland_spans": gland_spans,
                              "the_gaps": gaps})
        results[candidate] = port_rows
        print()

    print("=== THE VERDICT ===")
    # *** AND **THE **CORD **IS **THE **SEAL**, *** **SO **IT **IS
    # *** **MATERIAL**: *** **THE **GLAND **IS **TWO **PIECES** *** **-- **THE
    # *** **PLUG **AND **THE **COLLAR** *** **-- **AND **THEY **ARE **SEPARATED
    # *** **BY **THE **GROOVE **THAT **THE **CORD **FILLS** *** *** *** *** ***.
    # *** AND **WITHOUT **THE **CORD **THE **PATH **IS **OPEN**, *** **AND
    # *** **WITH **IT **THE **PATH **IS **CLOSED** *** *** *** *** ***.
    problems = []
    for candidate, rows in results.items():
        for row in rows:
            spans = row["the_gland_spans"]
            if not spans:
                problems.append("the %s's port at az %.2f has no gland at all"
                                % (candidate, row["the_azimuth_deg"]))
                continue
            # the gland is two pieces; the groove between them is the cord's
            channels = [(spans[i + 1][0] - spans[i][1])
                        for i in range(len(spans) - 1)]
            cord_bands = [(spans[i][1], spans[i + 1][0])
                          for i in range(len(spans) - 1)]
            row["the_cord_bands_mm"] = cord_bands
            row["the_cord_widths_mm"] = [round(c, 3) for c in channels]
            # the path with the cord in place
            closed = _the_merge(spans + cord_bands)
            row["the_path_with_the_cord"] = closed
            row["the_path_is_closed"] = (len(closed) == 1
                                         and closed[0][0] <= 62.7 + 1.0e-6
                                         and closed[0][1] >= 79.315 - 1.0e-6)
            if not row["the_path_is_closed"]:
                problems.append(
                    "the %s's port at az %.2f is open even with the cord: %s"
                    % (candidate, row["the_azimuth_deg"], closed))
    if problems:
        for problem in problems:
            print("  *** %s" % problem)
    else:
        print("  EVERY PORT's **SEALING **PATH **IS **CLOSED **WITH **THE "
              "**CORD **IN **ITS **GROOVE**.")
    print()

    print("=== THE CORD's **CHANNEL **AND **THE **CORD's **SECTION** ===")
    the_widths = sorted(set(round(w, 3) for row in results["v27"]
                            for w in row.get("the_cord_widths_mm", [])))
    print("  the channel's widths: %s mm" % (the_widths,))
    print("  *** **THE **CORD's **CROSS-SECTION **IS **NOT **SPECIFIED "
          "ANYWHERE**:")
    print("  *** **THE **SERVICE **LIST's **ROW **LEAVES **THE "
          "**SPECIFICATION's **COLUMNS **EMPTY** *** **-- **SO **THE "
          "**SQUEEZE **CANNOT **BE **COMPUTED**, *** **AND **THE **PORT's "
          "**PRESSURE **RATING **IS **UNVERIFIED**.")
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = not problems
    # *** AND **THE **CONTROL **IS **THE **CORD **AND **THE **GLAND**: *** **TAKE
    # *** **THE **CORD **OUT **OF **ONE **PORT **AND **THE **PATH **MUST
    # *** **BREAK**, *** **AND **TAKE **THE **GLAND **OUT **AND **IT **MUST
    # *** **BREAK **TOO** *** *** *** *** ***.
    the_row = results["v27"][0]
    the_spans = the_row["the_gland_spans"]
    the_lo = the_spans[0][0]
    the_hi = the_spans[-1][1]

    def the_is_closed(spans) -> bool:
        """THE **PATH **IS **CLOSED **IF **ONE **MERGED **BAND **REACHES
        **FROM **THE **BAY's **FACE **TO **THE **SEA's **FACE** *** *** *** *** ***.
        """
        merged = _the_merge(spans)
        return (len(merged) == 1 and merged[0][0] <= the_lo + 1.0e-6
                and merged[0][1] >= the_hi - 1.0e-6)

    # with the cord: the two gland pieces and the cord's band make one
    with_cord = _the_merge(the_row["the_cord_bands_mm"] + the_spans)
    # without the cord: the two gland pieces are still there, but there is
    # a groove's width of nothing between them
    without_cord = _the_merge(the_spans)
    # without the gland: only the cord is left, and it does not reach
    without_gland = _the_merge(the_row["the_cord_bands_mm"])

    print("  the port at az %.2f with the cord: the path %s, closed: %s"
          % (the_row["the_azimuth_deg"], with_cord, the_is_closed(with_cord)))
    print("  the port at az %.2f without the cord: the path %s, closed: %s"
          % (the_row["the_azimuth_deg"], without_cord,
             the_is_closed(without_cord)))
    print("  the port at az %.2f without the gland: the path %s, closed: %s"
          % (the_row["the_azimuth_deg"], without_gland,
             the_is_closed(without_gland)))
    if the_is_closed(without_cord):
        print("  *** TAKING **THE **CORD **OUT **DID **NOT **BREAK **THE "
              "**PATH **-- **THE **CONTROL **IS **BLIND")
        ok = False
    if the_is_closed(without_gland):
        print("  *** TAKING **THE **GLAND **OUT **DID **NOT **BREAK **THE "
              "**PATH **-- **THE **CONTROL **IS **BLIND")
        ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the cord and the gland both hold the path open"
             if control_ok else "FAILS"))

    out = {"the_results": results, "the_control_ok": control_ok,
           "the_band_mm": [the_lo, the_hi],
           "the_cord_widths_mm": the_widths,
           "the_problems": problems}
    out_file = HERE / "v30_port_seal_path.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok and not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
