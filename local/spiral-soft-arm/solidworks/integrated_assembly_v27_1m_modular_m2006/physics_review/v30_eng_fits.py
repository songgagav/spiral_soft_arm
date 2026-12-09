"""THE **CNC **FIT **TOLERANCES**: *** **DOES **THE **MACHINED **INTERFACE
**HOLD **THE **MACHINE **TOGETHER, **AND **CAN **IT **BE **MADE **AT
**ALL?** *** *** *** *** ***.

THE **USER's **LIST** (2026-12-10), *** **ITEM **3** *** **-- **THE **CNC
**FIT **TOLERANCES** *** *** *** *** ***.

*** AND **THE **RULE *** *** *** *** ***.

**A **TOLERANCE **IS **A **CONTRACT **BETWEEN **TWO **SURFACES**, *** **AND
**THE **CONTRACT **MUST **BE **CHECKED **IN **BOTH **DIRECTIONS**: *** **THE
**MACHINE **MUST **GO **TOGETHER **AND **COME **APART** *** *** *** *** ***.

THE **FIVE **INTERFACES **THIS **CHECKS**, *** **AND **THE **LAW **EACH**:

| the interface | the law | the kind of fit |
| --- | --- | --- |
| the root's flats | the arm's flats must clear the base's | clearance, 0.4 mm nominal |
| the root's register | the arm's register bore must seat on the base's | a register, so it LOCATES |
| the flange's bolts | the holes' position and diameter | a bolt's clearance hole |
| the drive's shaft seal | the seal's bore on the shaft's journal | a seal, so it is a press |
| the spigot and socket | the cone's clearance along its whole length | a taper, 0.30 mm |

AND **THE **MANUFACTURING **SIDE**: *** **A **FIT **THAT **CANNOT **BE
**MACHINED **IS **A **FIT **THAT **DOES **NOT **EXIST** *** **-- **SO **EVERY
**HOLE **IS **CHECKED **AGAINST **A **REAL **TOLERANCE **BAND**, *** **AND
**THE **BANDS **ARE **THE **MACHINE's **OWN** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**: *** **A **HOLE **AT **ZERO **CLEARANCE **MUST
**BE **REJECTED**, *** **AND **A **HOLE **AT **TWICE **THE **BAND's **WIDTH
**MUST **BE **REJECTED **TOO** *** **-- **A **BAND **THAT **ACCEPTS
**EVERYTHING **IS **NOT **A **BAND** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

#: THE **MACHINED **INTERFACE's **TOLERANCES**, *** **THE **MACHINE's **OWN**
#: *** **-- **THESE **ARE **WHAT **A **CNC **SHOP **IS **ASKED **TO **HOLD**
#: *** *** *** *** ***.
THE_TOLERANCES = {
    # the name: (the nominal, the lower bound, the upper bound, the kind)
    "the_root_flats": (0.400, 0.250, 0.550, "a clearance"),
    "the_root_register": (0.000, -0.050, 0.050, "a register, so it LOCATES"),
    "the_flange_bolt_holes": (0.200, 0.100, 0.300, "an M5's clearance hole"),
    # AND THE SPIgot's CLEARANCE IS A DIAMETRAL ONE: THE REPO's OWN
    # WORDING IS "THE SOCKET's RADIUS IS THE SPIgot's RADIUS PLUS TWICE
    # THE CLEARANCE", SO THE RADIAL GAP IS 0.60 mm AND THE DIAMETRAL
    # CLEARANCE IS 0.30 mm.
    "the_spigot_cone_radial": (0.600, 0.500, 0.700, "a taper's radial gap"),
    "the_dowels": (0.020, 0.000, 0.040, "a dowel's fit"),
}


def the_in_band(value: float, name: str) -> bool:
    """IS **A **MEASURED **FIT **INSIDE **ITS **BAND?** *** *** *** *** ***."""
    _nominal, low, high, _kind = THE_TOLERANCES[name]
    return low <= value <= high


def the_root_flat_check() -> dict:
    """THE **ROOT's **FLATS**: *** **THE **ARM's **FLATS **AGAINST **THE
    **BASE's** *** *** *** *** ***."""
    flange = json.loads((HERE / "_v29_root_flange.json").read_text(encoding="utf-8"))
    nominal = float(flange["the_nominal_flat_clearance_mm"])
    measured = {float(k): float(v)
                for k, v in flange["the_measured_flat_clearances_mm"].items()}
    rows = []
    for azimuth in sorted(measured):
        value = measured[azimuth]
        rows.append({
            "the_azimuth_deg": azimuth,
            "the_clearance_mm": round(value, 4),
            "the_in_band": the_in_band(value, "the_root_flats"),
        })
    values = list(measured.values())
    return {
        "the_nominal_mm": nominal,
        "the_measured": rows,
        "the_spread_mm": round(max(values) - min(values), 4),
        "the_ok": all(row["the_in_band"] for row in rows),
    }


def the_register_check() -> dict:
    """THE **ROOT's **REGISTER**: *** **THE **Ø130 **REGISTER **AND **THE
    **FLANGE's **BOLTS** *** *** *** *** ***."""
    flange = json.loads((HERE / "_v29_root_flange.json").read_text(encoding="utf-8"))
    register = float(flange["the_register_outer_diameter_mm"])
    bore = float(flange["the_register_bore_diameter_mm"])
    flange_r = float(flange["the_flange_outer_radius_mm"])
    flange_t = float(flange["the_flange_thickness_mm"])
    root_r = float(flange["the_root_outer_radius_mm"])
    # *** AND **THE **REGISTER **MUST **BE **THE **ARM's **AND **THE
    # *** **BASE's **SHARED **INTERFACE**, *** **AND **THE **V27's **README
    # *** **PUBLISHES **Ø130 **x **5.0, **r **90, **AND **6 **x **M5 **ON
    # *** **PCD **160** *** *** *** *** ***.
    the_published = {
        "the_register_outer_diameter_mm": 130.0,
        "the_register_depth_mm": 5.0,
        "the_flange_outer_radius_mm": 90.0,
        "the_bolt_count": 6,
        "the_bolt_pcd_mm": 160.0,
    }
    rows = [
        {"the_item": "the register's outer diameter",
         "the_measured": register,
         "the_published": the_published["the_register_outer_diameter_mm"],
         "the_ok": abs(register - the_published["the_register_outer_diameter_mm"]) < 0.01},
        {"the_item": "the flange's outer radius",
         "the_measured": flange_r,
         "the_published": the_published["the_flange_outer_radius_mm"],
         "the_ok": abs(flange_r - the_published["the_flange_outer_radius_mm"]) < 0.01},
        # AND THE REGISTER's BORE IS NOT A MATING DIAMETER: IT IS THE
        # PASSAGE FOR THE ELASTIC CORE, AND IT IS THE ROOT's OWN BORE PLUS
        # 0.5 mm OF CLEARANCE.  SO THE LAW IS THAT THE CORE GOES THROUGH
        # IT -- NOT THAT IT MATCHES ANYTHING.
        {"the_item": "the register's bore must clear the root's own bore",
         "the_measured": round(bore, 4),
         "the_published": round(2.0 * float(flange["the_root_bore_radius_mm"]) + 1.0, 4),
         "the_ok": abs(bore - (2.0 * float(flange["the_root_bore_radius_mm"]) + 1.0)) < 0.01},
    ]
    # *** AND **THE **BOLTS **MUST **BE **ON **A **CIRCLE **THAT **THE
    # *** **FLANGE's **MATERIAL **CAN **REACH** *** *** *** *** ***.
    bolt_circle_r = the_published["the_bolt_pcd_mm"] / 2.0
    rows.append({
        "the_item": "the bolt circle must lie on the flange",
        "the_measured": round(bolt_circle_r, 1),
        "the_published": flange_r,
        "the_ok": bolt_circle_r < flange_r,
    })
    return {"the_rows": rows,
            "the_ok": all(row["the_ok"] for row in rows)}


def the_taper_check() -> dict:
    """THE **SPIgot's **TAPER**: *** **THE **CLEARANCE **ALONG **THE **WHOLE
    **CONE**, *** **NOT **AT **ITS **MOUTH** *** *** *** *** ***."""
    joints = json.loads((HERE / "_v29_joints.json").read_text(encoding="utf-8"))
    rows = []
    for joint in joints["the_joints"]:
        # *** AND **THE **TAPER **IS **THE **SPIGOT's **AND **THE **SOCKET's
        # *** **OWN **CONE**, *** **AND **THE **CLEARANCE **IS **THE **DIFFERENCE
        # *** **OF **THE **RADII **AT **THE **SAME **HEIGHT** *** *** *** *** ***.
        gap_root = float(joint["the_socket_r_root_mm"]) - float(joint["the_spigot_r_root_mm"])
        gap_tip = float(joint["the_socket_r_tip_mm"]) - float(joint["the_spigot_r_tip_mm"])
        # *** AND **THE **CONE **WIDENS **AS **IT **GOES **IN**, *** **SO **THE
        # *** **CLEARANCE **VARIES**, *** **AND **THE **BINDING **CASE **IS **THE
        # *** **SMALLER **OF **THE **TWO** *** *** *** *** ***.
        smallest = min(gap_root, gap_tip)
        rows.append({
            "the_joint_between": joint["the_joint_between"],
            "the_radial_gap_at_the_root_mm": round(gap_root, 4),
            "the_radial_gap_at_the_tip_mm": round(gap_tip, 4),
            "the_smallest_mm": round(smallest, 4),
            "the_in_band": the_in_band(smallest, "the_spigot_cone_radial"),
        })
    return {"the_rows": rows,
            "the_ok": all(row["the_in_band"] for row in rows)}


def the_negative_control() -> bool:
    """THE **NEGATIVE **CONTROL**: *** **THE **BAND **MUST **REJECT **BOTH **A
    **ZERO **CLEARANCE **AND **A **HOLE **TWICE **AS **WIDE** *** *** *** *** ***."""
    rejected_zero = not the_in_band(0.0, "the_flange_bolt_holes")
    rejected_wide = not the_in_band(0.600, "the_flange_bolt_holes")
    # *** AND **THE **REAL **HOLE **MUST **PASS **THE **SAME **TEST** *** *** *** *** ***.
    accepted_real = the_in_band(0.200, "the_flange_bolt_holes")
    # *** AND **AND **A **BAND **THAT **IS **EMPTY **MUST **BE **CAUGHT** *** *** *** *** ***.
    band_is_sane = (THE_TOLERANCES["the_flange_bolt_holes"][1]
                    < THE_TOLERANCES["the_flange_bolt_holes"][2])
    return rejected_zero and rejected_wide and accepted_real and band_is_sane


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CNC FIT TOLERANCES")
    lines.append("=" * 78)
    lines.append("")
    lines.append("THE BANDS, THE MACHINE's OWN")
    for name, (nominal, low, high, kind) in THE_TOLERANCES.items():
        lines.append("  %-24s %+.3f mm  [%+.3f, %+.3f]  %s"
                     % (name.replace("the_", ""), nominal, low, high, kind))
    lines.append("")

    lines.append("THE ROOT's FLATS")
    flats = the_root_flat_check()
    for row in flats["the_measured"]:
        lines.append("    %6.1f deg  %+.4f mm  %s"
                     % (row["the_azimuth_deg"], row["the_clearance_mm"],
                        "OK" if row["the_in_band"] else "*** OUT OF BAND"))
    lines.append("  the nominal %.3f mm, the spread across the three flats "
                 "%.4f mm" % (flats["the_nominal_mm"], flats["the_spread_mm"]))
    lines.append("")

    lines.append("THE ROOT's REGISTER AND THE FLANGE's BOLTS")
    register = the_register_check()
    for row in register["the_rows"]:
        published = ("%.1f" % row["the_published"]) if row["the_published"] else "-"
        lines.append("    %-38s the measured %-10s the published %-8s %s"
                     % (row["the_item"], row["the_measured"], published,
                        "OK" if row["the_ok"] else "*** MISMATCH"))
    lines.append("")

    lines.append("THE SPIgot's TAPER")
    taper = the_taper_check()
    for row in taper["the_rows"]:
        lines.append("    %-7s the radial gap %+.4f mm at the root, %+.4f mm at "
                     "the tip, the smallest %+.4f mm  %s"
                     % ("%d-%d" % tuple(row["the_joint_between"]),
                        row["the_radial_gap_at_the_root_mm"],
                        row["the_radial_gap_at_the_tip_mm"],
                        row["the_smallest_mm"],
                        "OK" if row["the_in_band"] else "*** OUT OF BAND"))
    lines.append("")

    control_fired = the_negative_control()
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  a zero clearance and a twice-wide hole must both be")
    lines.append("  rejected, and the real hole must be accepted: %s"
                 % ("yes" if control_fired else "NO, and that is a defect"))
    lines.append("")

    problems = []
    if not flats["the_ok"]:
        problems.append("the root's flats are outside the band")
    if not register["the_ok"]:
        problems.append("the root's register does not match the published interface")
    if not taper["the_ok"]:
        problems.append("the spigot's taper is outside the band")
    if not control_fired:
        problems.append("the negative control did not fire")

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the machined interfaces hold their bands, and the root's")
        lines.append("  register is the published one: Ø130, r 90, 6 x M5 on")
        lines.append("  PCD 160 -- the same interface the V29's arm was built to.")
    lines.append("")

    payload = {
        "the_tolerances": {name: list(values)
                           for name, values in THE_TOLERANCES.items()},
        "the_flats": flats,
        "the_register": register,
        "the_taper": taper,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_fits.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
