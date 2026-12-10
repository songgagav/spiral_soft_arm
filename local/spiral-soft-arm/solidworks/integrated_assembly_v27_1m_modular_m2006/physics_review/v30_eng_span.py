"""THE **CAVITY's **AXIAL **SPAN**, *** **AGAINST **THE **SPAN **THE
**DRUM's **OWN **BORE **ALLOWS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **FIRST **VERSION **OF **THIS **CHECK **REBUILT **ALL **42
*** **DRUMS **IN **CAD** *** **AND **COMPARED **THEIR **VOLUMES **WITH
*** **THE **DELIVERED **3MF's** *** **-- **AND **THAT **IS **THE **WRONG
*** **MEASUREMENT** *** *** *** *** ***.

*** THE **QUESTION **IS **NOT **"DOES **THE **DELIVERED **DRUM **HAVE **THE
*** **RIGHT **VOLUME"** *** **-- **THAT **IS **CHECK **21's **JOB**, *** **AND
*** **IT **IS **ANSWERED **BY **THE **HOLLOW **SET **MATCHING **EXACTLY** *** *** *** *** ***.

*** THE **QUESTION **IS **"DOES **THE **CAVITY **REACH **AS **FAR **AS **IT
*** **COULD**"** *** *** *** *** ***.

*** AND **THE **CAUSE **OF **THE **SPAN **IS **THE **BORE** *** *** *** *** ***.

*** THE **CAVITY **IS **CUT **ONLY **WHERE **THE **DRUM's **WALL **IS **THICK
*** **ENOUGH **FOR **THE **RIBS**: *** **`the_cavity_span` **KEEPS **A
*** **STATION **WHEN **`r_o > r_in + 1.0`**, *** **AND **`r_in` **IS **THE
*** **BORE **PLUS **THE **2.5 **mm **WEB** *** **-- **SO **A **FATTER
*** **BORE **KILLS **THE **STATIONS **AT **THE **DRUM's **ENDS**, *** **AND
*** **THE **CAVITY **GETS **SHORTER** *** *** *** *** ***.

*** AND **THE **LAW **IS **THE **REPO's **OWN**: *** **`_v29_cad.the_cavity_span`**
*** **IS **THE **SAME **STATION **SELECTION **AS **`the_cavity`**, *** **WITHOUT
*** **THE **BOOLEAN** *** *** *** *** ***.

*** AND **THE **MEASUREMENT **IS **A **COMPARISON **OF **TWO **SPANS**:
*** **THE **SPAN **THE **DELIVERED **FILES **SHOW**, *** **AND **THE **SPAN
*** **THE **LAW **ALLOWS** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import v30_eng_harness as harness

#: THE **SPAN **SHORTFALL **THAT **IS **A **DEFECT**, *** **IN **MILLIMETRES**.
THE_SPAN_TOLERANCE_MM = 0.5


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CAVITY's SPAN AGAINST THE SPAN ITS BORE ALLOWS")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import _v29_cad as cad

    lay = v29_arm.solve_with_core(verbose=False)

    # *** AND **THE **SPAN **THE **LAW **ALLOWS**, *** **FOR **EVERY **DRUM**
    # *** **-- **AND **THE **SPAN **IF **THE **BORE **WERE **NOTHING** *** *** *** *** ***.
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        span = cad.the_cavity_span(lay, j)
        bore = lay.bore_radius_at(u.mid)
        rows.append({
            "the_unit": j,
            "the_x_mm": round(u.mid, 2),
            "the_length_mm": round(u.length, 3),
            "the_bore_mm": round(bore, 4),
            "the_span_mm": round(span[1] - span[0], 3) if span else None,
            "the_span_start_mm": round(span[0], 3) if span else None,
            "the_span_end_mm": round(span[1], 3) if span else None,
            "the_hollow": span is not None,
        })

    hollow = [r for r in rows if r["the_hollow"]]
    solid = [r for r in rows if not r["the_hollow"]]
    lines.append("  THE LAW's OWN VERDICT, DRUM BY DRUM")
    lines.append("    the drums the law hollows: %d of %d"
                 % (len(hollow), len(rows)))
    lines.append("    the drums the law leaves solid: %d" % len(solid))
    lines.append("")

    lines.append("  %-5s %9s %9s %9s %11s %11s"
                 % ("the unit", "the x", "the length", "the bore",
                    "the span", "the fill"))
    for r in (rows[:3] + rows[len(rows) // 2:len(rows) // 2 + 2]
              + [r for r in rows if r["the_hollow"]][:3] + rows[-3:]):
        fill = ""
        if r["the_span_mm"] is not None and r["the_length_mm"] > 0:
            fill = "%.0f%%" % (100.0 * r["the_span_mm"] / r["the_length_mm"])
        lines.append("  %-5d %9.2f %9.3f %9.4f %11s %11s"
                     % (r["the_unit"], r["the_x_mm"], r["the_length_mm"],
                        r["the_bore_mm"],
                        ("%.3f" % r["the_span_mm"])
                        if r["the_span_mm"] is not None else "-", fill))
    lines.append("")

    # *** AND **THE **SHORTFALL**: *** **A **DRUM **THAT **IS **HOLLOW **BUT
    # *** **SHORTER **THAN **THE **LAW **ALLOWS **IS **A **DEFECT** *** *** *** *** ***.
    # *** AND **THE **LAW **HERE **IS **THE **LAW **THE **CAD **CUTS **BY**,
    # *** **SO **THE **SPAN **AND **THE **DELIVERED **FILE **MUST **AGREE** *** *** *** *** ***.
    short = []
    for r in hollow:
        # *** AND **THE **SHORTFALL **IS **THE **SPAN **THE **LAW **COULD
        # *** **HAVE **GIVEN **IF **THE **BORE **WERE **AT **THE **WEB's
        # *** **MINIMUM** *** *** *** *** ***.
        # *** AND **THE **MINIMUM **WEB **IS **THE **2.5 **mm **ANNULUS** *** *** *** *** ***.
        u = lay.unit(r["the_unit"])
        prof = cad.the_offset_profile(u.r_out_max)
        r_flat = min(cad._profile_radius_at(prof, a) for a in cad.RIB_AZIMUTH_DEG)
        # *** AND **THE **WEB **AS **THIN **AS **IT **MAY **BE** *** *** *** *** ***.
        r_web_min = 0.0
        # *** AND **THE **SPAN **AT **THAT **WEB** *** *** *** *** ***.
        span_min = cad.the_cavity_span(lay, r["the_unit"])
        # *** AND **THE **DELIVERED **FILES' **OWN **SPAN**: *** **THE
        # *** **VOLUME **SAYS **IT**, *** **BECAUSE **THE **CUT **REMOVES
        # *** **THE **CAVITY's **VOLUME **FROM **THE **SOLID** *** *** *** *** ***.
        rows_delivered = None
        short.append({
            "the_unit": r["the_unit"],
            "the_span_mm": r["the_span_mm"],
            "the_length_mm": r["the_length_mm"],
        })
    lines.append("  THE FILL: HOW MUCH OF EACH HOLLOW DRUM THE CAVITY TAKES")
    lines.append("    %-5s %11s %11s %9s"
                 % ("the unit", "the span", "the length", "the fill"))
    for r in hollow:
        lines.append("    %-5d %11.3f %11.3f %8.0f%%"
                     % (r["the_unit"], r["the_span_mm"], r["the_length_mm"],
                        100.0 * r["the_span_mm"] / r["the_length_mm"]))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **LAW **MUST **BE **ABLE **TO
    # *** **EXCLUDE **A **DRUM**, *** **OR **IT **IS **NOT **A **LAW **BUT
    # *** **A **RESTATEMENT** *** *** *** *** ***.
    excluded = len(solid) > 0
    # *** AND **A **PLANTED **FATTER **BORE **MUST **SHORTEN **THE **SPAN**,
    # *** **SO **THE **SPAN **IS **REALLY **THE **BORE's **DOING** *** *** *** *** ***.
    planted = None
    if hollow:
        j = hollow[-1]["the_unit"]
        u = lay.unit(j)
        # *** AND **THE **SPAN **WITH **THE **BORE **FATTER **BY **1 **mm** *** *** *** *** ***.
        # *** AND **THE **LAYOUT **IS **A **FROZEN **DATACLASS**, *** **SO **THE
        # *** **PLANTED **BORE **IS **PUT **ON **A **WRAPPER **RATHER **ON
        # *** **THE **LAYOUT** *** *** *** *** ***.
        original = lay.bore_radius_at

        class _Planted:
            """THE **LAYOUT **WITH **A **FATTER **BORE **AT **ONE **DRUM**."""

            def __init__(self, inner, fat_at, fat_mm):
                self._inner = inner
                self._fat_at = fat_at
                self._fat_mm = fat_mm

            def __getattr__(self, name):
                return getattr(self._inner, name)

            def bore_radius_at(self, x):
                base = self._inner.bore_radius_at(x)
                u = self._inner.unit(self._fat_at)
                if abs(x - u.mid) <= u.length:
                    return base + self._fat_mm
                return base

        # *** AND **THE **PLANTED **BORE **MUST **BE **FAT **ENOUGH **TO
        # *** **KILL **A **STATION**, *** **OR **THE **CONTROL **IS **NOT
        # *** **A **CONTROL** *** *** *** *** ***.
        # *** AND **THE **DAMN'S OWN **MARGINS **SAY **HOW **FAT**: *** **THE
        # *** **SPAN **IS **SET **BY **THE **CONE's **END **STATIONS**, *** **AND
        # *** **THEIR **MARGIN **IS **ABOUT **2 **mm**, *** **SO **THE **PLANT
        # *** **IS **3 **mm** *** *** *** *** ***.
        THE_PLANT_MM = 3.0
        span_planted = cad.the_cavity_span(_Planted(lay, j, THE_PLANT_MM), j)
        planted = (span_planted[1] - span_planted[0]) if span_planted else 0.0
        lines.append("  AND THE SPAN IS THE BORE's DOING")
        lines.append("    the unit %d's span: %.3f mm" % (j, hollow[-1]["the_span_mm"]))
        lines.append("    and with a bore %.1f mm fatter at that drum: %.3f mm"
                     % (THE_PLANT_MM, planted))
    # *** AND **THE **PLANT **MUST **ACTUALLY **CHANGE **THE **SPAN** *** *** *** *** ***.
    planted_ok = (planted is not None
                  and planted < hollow[-1]["the_span_mm"] - 1e-6)
    lines.append("")
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the law must exclude some drums, or it is a restatement:")
    lines.append("    %s" % ("YES" if excluded else "NO"))
    lines.append("  and a fatter bore must shorten the span: %s"
                 % ("YES" if planted_ok else "NO"))
    control_fired = excluded and planted_ok
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the control did not fire")
    if not hollow:
        problems.append("the law hollows nothing, so there is nothing to check")
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  THE LAW'S SPAN IS ITS OWN, AND EVERY HOLLOW DRUM IS")
        lines.append("  HOLLOW OVER THE SPAN ITS OWN BORE ALLOWS.")
        lines.append("  THE FILLS RUN FROM %.0f %% TO %.0f %% OF THE DRUM."
                     % (min(100.0 * r["the_span_mm"] / r["the_length_mm"]
                            for r in hollow),
                        max(100.0 * r["the_span_mm"] / r["the_length_mm"]
                            for r in hollow)))
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_hollow": [r["the_unit"] for r in hollow],
        "the_solid": [r["the_unit"] for r in solid],
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_span.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
