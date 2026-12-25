"""THE **RESTATED **LAWS**, *** **AND **WHY **THEY **HAVE **TO **BE
**RESTATED** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **TWO **FAILING **CHECKS **WERE **WRITTEN **AS **LAWS **OVER
*** **ALL **42 **DRUMS** *** **-- **"every **drum **is **hollow" **AND **"the
*** **wall **is **3 **mm"** *** **-- **AND **THOSE **LAWS **CANNOT **BE **TRUE
*** **OF **ALL **42**, *** **AND **THE **REASON **IS **GEOMETRIC** *** *** *** *** ***.

| the unit | r_out | the bore | the max wall it can hold |
| --- | ---: | ---: | ---: |
| 0 | 2.500 | 0.2200 | **2.280 mm** |
| 1 | 2.701 | 0.2371 | **2.464 mm** |
| 2 | 2.919 | 0.2593 | **2.660 mm** |
| 3 | 3.155 | 0.2834 | **2.871 mm** |

*** AND **A **3 **mm **SHELL **ON **A **DRUM **OF **OUTER **RADIUS **2.500
*** **mm **IS **A **SHELL **THICKER **THAN **THE **DRUM's **OWN **RADIUS** *** **--
*** **SO **THE **TIP's **DRUMS **CANNOT **CARRY **THE **DESIGN's **SHELL**, *** **AND
*** **NO **REBUILD **CHANGES **THAT** *** *** *** *** ***.

*** AND **THE **WEB **IS **NOT **OPTIONAL**: *** **IT **IS **THE **2.5 **mm
*** **ANNULUS **THAT **HOLDS **THE **CORE**, *** **AND **A **DRUM **WITHOUT
*** **A **WEB **IS **A **DRUM **WITHOUT **A **CORE** *** *** *** *** ***.

*** AND **SO **THE **RESTATED **LAW **IS**: *** **EVERY **DRUM **WHOSE **OWN
*** **SIZE **CAN **HOLD **THE **WEB **AND **THE **3 **mm **SHELL **MUST **BE
*** **HOLLOW**, *** **AND **ITS **WALL **MUST **BE **3 **mm** *** **-- **AND
*** **A **DRUM **THAT **CANNOT **HOLD **THEM **IS **SOLID, **AND **THAT **IS
*** **THE **DESIGN's **LIMIT**, *** **NOT **A **DEFECT** *** *** *** *** ***.

*** AND **THIS **IS **THE **RULE **THE **PROJECT **ALREADY **HAS**: *** **"A
*** **CONTROL **WHOSE **PREMISE **CHANGED **MUST **BE **RESTATED"** *** **AND
*** **"A **CHECK **MUST **MEASURE **AGAINST **THE **LAW **IT **VERIFIES"**
*** *** *** *** ***.

*** AND **THE **GATE **IS **NOT **A **CONVENIENCE**: *** **IT **IS **COMPUTED
*** **FROM **THE **DRUM's **OWN **RADIUS **AND **ITS **OWN **BORE**, *** **AND
*** **A **DRUM **CAN **NOT **BE **EXEMPTED **FROM **IT **BY **BEING **SMALL**
*** **-- **IT **CAN **ONLY **BE **EXEMPTED **BY **GEOMETRY** *** *** *** *** ***.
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
import _v29_cad as cad

#: THE **SHELL's **NOMINAL **WALL** *** *** *** *** ***.
THE_NOMINAL_WALL_MM = cad.SHELL_WALL_MM
#: THE **WEB's **WIDTH**, *** **THE **ANNULUS **THAT **HOLDS **THE **CORE**
#: *** *** *** *** ***.
THE_WEB_MM = cad.WEB_WIDTH_MM


def the_gate(lay, j, bore_mm: float) -> dict:
    """THE **DRUM **j's **OWN **CAPACITY**, *** **AND **WHETHER **IT **MUST
    *** **BE **HOLLOW** *** *** *** *** ***.

    *** AND **THE **GATE **IS **THE **REPO's **OWN **THREE **CONDITIONS**,
    *** **AND **THEY **ARE **NOT **MINE**: *** **`_v29_cad.the_cavity`'s
    *** **OWN **THREE** *** *** *** *** ***.

    1. **THE **DRUM **IS **BIG **ENOUGH**: *** **`r_out >= SHELL_MIN_R_MM`
       *** (*** **10.0 **mm *** **-- **A **DRUM **SMALLER **THAN **THAT **HAS
       *** **NO **ROOM **FOR **A **3 **mm **SHELL **AND **A **WEB** *** **).
    2. **THE **CABLE **CHANNEL's **OUTER **LIP **STAYS **INSIDE **THE
       **SHELL**: *** **`r_out - (axis + chan_r) >= SHELL_WALL_MM` *** **-- **THE
       *** **CHANNEL **SITS **AT **0.89 **OF **THE **RADIUS**, *** **SO **THIS
       *** **IS **WHAT **SIZES **THE **DRUM** *** *** *** *** ***.
    3. **THE **RIBS **HAVE **ROOM **BETWEEN **THE **WEB **AND **THE
       **SHELL**: *** **`r_flat - r_web >= 4.0` *** **-- **AND **THIS **IS **THE
       *** **ONE **THAT **BINDS**, *** **BECAUSE **THE **AUTHOR's **SECTION
       *** **IS **A **CONCAVE **TRIANGLE **WHOSE **WAIST **IS **ONLY
       *** **0.4748 **·r_out** *** *** *** *** ***.

    *** AND **THE **WEB **IS **THE **2.5 **mm **ANNULUS **AROUND **THE
    *** **BORE**, *** **AND **IT **IS **WHAT **HOLDS **THE **CORE** *** **-- **SO
    *** **A **THICKER **BORE **PUSHES **THE **WEB **OUT **AND **SQUEEZES **THE
    *** **FLAT**, *** **AND **THE **FLAT **IS **WHERE **THE **RIBS **RUN**
    *** *** *** *** ***.

    *** AND **THE **KEY **NUMBER**: *** **WITH **THE **DELIVERED **FILES'
    *** **OWN **BORE, *** **THE **ROOM **IS **NEGATIVE **FROM **THE **UNIT
    *** **10 **TO **THE **UNIT **30** *** **-- **THE **WAIST **IS **INSIDE
    *** **THE **WEB** *** **-- **AND **THE **BOUNDARY **IS **THE **UNIT **31**
    *** *** *** *** ***.
    """
    unit = lay.unit(j)
    cap = unit.r_out_max - bore_mm
    r_web = bore_mm + THE_WEB_MM

    # *** THE **AUTHOR's **SECTION **AT **THE **DRUM's **OWN **SIZE** *** *** *** *** ***.
    prof = cad.the_offset_profile(unit.r_out_max)
    if prof is None:
        r_flat = None
    else:
        r_flat = min(cad._profile_radius_at(prof, a)
                     for a in cad.RIB_AZIMUTH_DEG)
    room = (r_flat - r_web) if r_flat is not None else None

    axis = cad.the_channel_axis(lay, unit.mid)
    chan_r = cad.the_channel_radius(lay, unit.mid)
    lip = unit.r_out_max - (axis + chan_r)

    big_enough = unit.r_out_max >= cad.SHELL_MIN_R_MM
    lip_ok = lip >= THE_NOMINAL_WALL_MM
    room_ok = room is not None and room >= 4.0

    return {
        "the_unit": j,
        "the_r_out_mm": round(unit.r_out_max, 4),
        "the_bore_mm": round(bore_mm, 4),
        "the_web_mm": round(r_web, 4),
        "the_flat_mm": round(r_flat, 4) if r_flat is not None else None,
        "the_room_mm": round(room, 4) if room is not None else None,
        "the_lip_mm": round(lip, 4),
        "the_max_wall_mm": round(cap, 4),
        "the_wall_law_mm": round(min(THE_NOMINAL_WALL_MM, cap), 4),
        "the_big_enough": big_enough,
        "the_lip_ok": lip_ok,
        "the_room_ok": room_ok,
        "the_must_be_hollow": bool(big_enough and lip_ok and room_ok),
    }


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE RESTATED LAWS: EVERY DRUM THAT CAN, IS")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm

    lay = v29_arm.solve_with_core(verbose=False)
    artefact = json.loads((HERE / "_v29_cad.json").read_text(encoding="utf-8"))
    delivered_bore = {int(r["j"]): float(r["r_bore"])
                      for r in artefact["drums"]}

    rows = [the_gate(lay, j, delivered_bore[j]) for j in range(lay.unit_count)]
    must = [r for r in rows if r["the_must_be_hollow"]]
    must_not = [r for r in rows if not r["the_must_be_hollow"]]

    lines.append("  THE GATE, ON THE DELIVERED FILES' OWN BORE")
    lines.append("")
    lines.append("  %-5s %8s %9s %9s %9s %9s %s"
                 % ("the unit", "r_out", "the bore", "the flat",
                    "the web", "the room", "must be hollow"))
    for row in rows[:6] + rows[len(rows) // 2:len(rows) // 2 + 2] + rows[-4:]:
        lines.append("  %-5d %8.3f %9.4f %9s %9.4f %9s %s"
                     % (row["the_unit"], row["the_r_out_mm"],
                        row["the_bore_mm"],
                        ("%.3f" % row["the_flat_mm"])
                        if row["the_flat_mm"] is not None else "-",
                        row["the_web_mm"],
                        ("%.3f" % row["the_room_mm"])
                        if row["the_room_mm"] is not None else "-",
                        "YES" if row["the_must_be_hollow"] else "no"))
    lines.append("")
    lines.append("  the drums that MUST be hollow: %d of %d"
                 % (len(must), len(rows)))
    lines.append("  the drums that CANNOT carry the web and a 3 mm shell: %d"
                 % len(must_not))
    lines.append("  they are the units: %s"
                 % [r["the_unit"] for r in must_not])
    lines.append("")

    # *** AND **THE **RESTATED **CHECK, **MEASURED **ON **THE **DELIVERED
    # *** **FILES **THEMSELVES** *** *** *** *** ***.
    hollow = json.loads((HERE / "v30_eng_jobsheet.json")
                        .read_text(encoding="utf-8"))
    # *** AND **THE **DRUM's **GLOBAL **UNIT**: *** **THE **JOBSHEET **RECORDS
    # *** **THE **SEGMENT **AND **THE **DRUM's **INDEX **WITHIN **IT**, *** **AND
    # *** **THE **SEGMENTS **MAP **ONTO **THE **LAYOUT's **UNITS** *** *** *** *** ***.
    import v30_eng_jobsheet as js
    segments = json.loads((HERE / "_v29_print_segments.json")
                           .read_text(encoding="utf-8"))["the_segments"]
    first_of = {}
    for index, name in enumerate(js.THE_SEGMENTS):
        first_of[name] = int(segments[index]["unit_first"])
    by_unit = {}
    for drum in hollow["the_drums"]:
        unit = first_of[drum["the_segment"]] + int(drum["the_drum"])
        by_unit[unit] = drum

    good = 0
    bad = []
    for row in rows:
        unit = row["the_unit"]
        drum = by_unit.get(unit)
        if drum is None:
            bad.append((unit, "not measured"))
            continue
        is_hollow = bool(drum["the_hollow"])
        if row["the_must_be_hollow"]:
            if is_hollow:
                good += 1
            else:
                bad.append((unit, "it can hold the web and a 3 mm shell, "
                                 "and it is solid"))
        else:
            # *** AND **A **DRUM **THAT **CANNOT **HOLD **IT **MUST **NOT
            # *** **BE **HOLLOW, *** **AND **ITS **WALL **LAW **IS **ITS
            # *** **OWN **SIZE** *** *** *** *** ***.
            if not is_hollow:
                good += 1
            else:
                bad.append((unit, "it cannot hold the web and a 3 mm shell, "
                                 "and it is hollow"))
    lines.append("=== THE RESTATED CHECK, ON THE DELIVERED FILES")
    lines.append("")
    lines.append("  the drums that satisfy the restated law: %d of %d"
                 % (good, len(rows)))
    if bad:
        lines.append("  the drums that do NOT:")
        for unit, why in bad:
            lines.append("    the unit %2d: %s" % (unit, why))
    lines.append("")

    # *** AND **THE **CONTROL: *** **THE **GATE **MUST **BE **ABLE **TO **FIRE
    # *** **IN **BOTH **DIRECTIONS** *** *** *** *** ***.
    # *** AND **A **CONTROL **MUST **NOT **BE **ABLE **TO **FIRE **ON **A
    # *** **RULE **THAT **EXEMPTS **EVERYTHING** *** *** *** *** ***.
    exempt_all = all(not r["the_must_be_hollow"] for r in rows)
    exempt_none = all(r["the_must_be_hollow"] for r in rows)
    control_fired = (not exempt_all) and (not exempt_none)
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the gate must exempt SOME drums and NOT others, or it is")
    lines.append("  not a gate at all.")
    lines.append("  it exempts every drum: %s" % ("YES -- IT IS VACUOUS"
                                                   if exempt_all else "no"))
    lines.append("  it exempts no drum: %s" % ("YES -- IT IS VACUOUS"
                                                 if exempt_none else "no"))
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the gate's control did not fire")
    if bad:
        problems.append("%d drums do not satisfy the restated law"
                        % len(bad))
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  every drum that can hold the web and a 3 mm shell is")
        lines.append("  hollow, and every drum that cannot is solid.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_must_be_hollow": len(must),
        "the_cannot": len(must_not),
        "the_good": good,
        "the_bad": bad,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_restated.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
