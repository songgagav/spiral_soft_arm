"""THE **DELIVERED **DRUMS**, *** **AGAINST **THE **CURRENT **CAD's **OWN
**DRUMS, **DRUM **BY **DRUM** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **SPAN **CHECK **THAT **CAME **BEFORE **THIS **ONE **ASKED **A
*** **BINARY **QUESTION** -- *** "IS **THE **DRUM **HOLLOW**" *** **-- **AND
*** **THE **ANSWER **IS **YES **FOR **NINE **DRUMS** *** *** *** *** ***.

*** BUT **A **DRUM **CAN **BE **HOLLOW **AND **STILL **BE **FAR **TOO
*** **HEAVY**, *** **AND **THE **QUESTION **THAT **ACTUALLY **MATTERS **IS
*** **NOT **"IS **IT **HOLLOW**" **BUT **"IS **IT **HOLLOW **TO **THE **DEPTH
*** **ITS **OWN **BORE **ALLOWS**" *** *** *** *** ***.

*** AND **THE **CAUSE **OF **THE **DEPTH **IS **THE **BORE** *** *** *** *** ***.

*** THE **CAVITY **IS **CUT **ONLY **WHERE **THE **DRUM's **WALL **IS **THICK
*** **ENOUG **FOR **THE **RIBS**: *** **`the_cavity_span` **KEEPS **A
*** **STATION **WHEN **`r_o > r_in + 1.0`**, *** **AND **`r_in` **IS **THE
*** **BORE **PLUS **THE **2.5 **mm **WEB** *** **-- **SO **A **FATTER
*** **BORE **KILLS **THE **STATIONS **AT **THE **DRUM's **ENDS**, *** **AND
*** **THE **CAVITY **GETS **SHORTER** *** *** *** *** ***.

*** AND **THE **DRUM's **OUTER **PROFILE **IS **A **CONE**, *** **SO **THE
*** **MATERIAL **AT **THE **ENDS **IS **ALREADY **THIN**, *** **AND **THE
*** **BORE **IS **WHAT **TIPS **THE **BALANCE** *** *** *** *** ***.

*** AND **THE **BASELINE **MUST **BE **THE **CURRENT **CAD**, *** **ON **THE
*** **LAYOUT **THE **CAD **USES** *** **-- **`v29_arm.solve_with_core()`**,
*** **NOT **THE **BARE **`solve()`**, *** **AND **THE **JOINT's **OWN
*** **GEOMETRY **MUST **BE **ON **IT** *** *** *** *** ***.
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

import cadquery as cq

import v29_arm
import v29_print_segments as segments_mod
import _v29_cad as cad
import v29_joint_design_a_final as joints_mod

#: THE **VOLUME **DIFFERENCE **THAT **IS **A **DEFECT**, *** **IN **PER
#: *** **CENT** *** *** *** *** ***.
THE_VOLUME_TOLERANCE_PCT = 1.0


def the_span(lay, j, bore_fn):
    """THE **CAVITY **j's **AXIAL **SPAN **UNDER **A **GIVEN **BORE**,
    *** **OR **NONE **IF **THE **DRUM **CANNOT **BE **HOLLOWED** *** *** *** *** ***."""
    u = lay.unit(j)
    r_max = u.r_out_max
    if r_max < cad.SHELL_MIN_R_MM:
        return None
    prof = cad.the_offset_profile(r_max)
    if prof is None:
        return None
    axis = cad.the_channel_axis(lay, u.mid)
    chan_r = cad.the_channel_radius(lay, u.mid)
    if r_max - (axis + chan_r) < cad.SHELL_WALL_MM:
        return None
    r_web = bore_fn(u.mid) + cad.WEB_WIDTH_MM
    r_flat = min(cad._profile_radius_at(prof, a) for a in cad.RIB_AZIMUTH_DEG)
    if r_flat - r_web < 4.0:
        return None
    inner = []
    for xl in u.stations():
        x = u.x_start + xl
        r_out = u.outer_radius(xl)
        p = cad.the_offset_profile(r_out)
        if p is None:
            continue
        r_in = bore_fn(x) + cad.WEB_WIDTH_MM
        ok = True
        for a in cad.RIB_AZIMUTH_DEG:
            r_o = cad._profile_radius_at(p, a)
            if r_o is None or r_o <= r_in + 1.0:
                ok = False
                break
        if ok:
            inner.append(x)
    if len(inner) < 2:
        return None
    return (inner[0], inner[-1])


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE DELIVERED DRUMS AGAINST THE CURRENT CAD's OWN DRUMS")
    lines.append("=" * 78)
    lines.append("")

    import v30_eng_jobsheet as js

    lay = v29_arm.solve_with_core(verbose=False)
    plan, bed_x, bed_y = segments_mod.the_segments(lay)
    joints = segments_mod.the_joints(lay, plan)

    the_boundary_units = {}
    the_tip_units = {}
    the_joint_by_unit = {}
    for jt in joints:
        seg = [e for e in plan
               if abs(e.x_end - jt["the_x_mm"]) < 1e-6][0]
        the_boundary_units[seg.unit_last] = jt
        the_joint_by_unit[seg.unit_last] = jt
        nxt = [e for e in plan if e.index == seg.index + 1][0]
        the_tip_units[nxt.unit_first] = jt
        the_joint_by_unit[nxt.unit_first] = jt

    print("  rebuilding every drum of the current CAD ...")
    rebuilt = {}
    for j in range(lay.unit_count):
        if j in the_boundary_units:
            jt = the_joint_by_unit[j]
            drum, spigot = joints_mod.Joint(lay, jt, plan).the_solids()
            solid = drum
        elif j in the_tip_units:
            jt = the_joint_by_unit[j]
            drum, spigot = joints_mod.Joint(lay, jt, plan).the_solids()
            solid = spigot
        else:
            solid = cad.build_drum(lay, j, use_cache=False)
        solids = solid.solids() if hasattr(solid, "solids") else [solid]
        rebuilt[j] = sum(s.Volume() for s in solids)
    print("    done")
    print("")

    # *** AND **THE **DELIVERED **FILES' **OWN **MESHED **VOLUMES** *** *** *** *** ***.
    sheet = json.loads((HERE / "v30_eng_jobsheet.json").read_text(encoding="utf-8"))
    segments = json.loads((HERE / "_v29_print_segments.json")
                           .read_text(encoding="utf-8"))["the_segments"]
    first_of = {}
    for index, name in enumerate(js.THE_SEGMENTS):
        first_of[name] = int(segments[index]["unit_first"])
    delivered = {}
    for drum in sheet["the_drums"]:
        unit = first_of[drum["the_segment"]] + int(drum["the_drum"])
        delivered[unit] = float(drum["the_mesh_volume_mm3"])

    rows = []
    for j in range(lay.unit_count):
        d = delivered.get(j)
        if d is None:
            continue
        r = rebuilt[j]
        gap = 100.0 * (d - r) / r if r > 0 else 0.0
        span = the_span(lay, j, lay.bore_radius_at)
        rows.append({
            "the_unit": j,
            "the_delivered_mm3": round(d, 1),
            "the_rebuilt_mm3": round(r, 1),
            "the_gap_pct": round(gap, 2),
            "the_span_mm": round(span[1] - span[0], 2) if span else None,
            "the_kind": ("joint" if (j in the_boundary_units
                                     or j in the_tip_units) else "plain"),
        })

    off = [r for r in rows if abs(r["the_gap_pct"]) > THE_VOLUME_TOLERANCE_PCT]
    plain = [r for r in rows if r["the_kind"] == "plain"]

    lines.append("  %-5s %14s %14s %9s %10s %8s"
                 % ("the unit", "the delivered", "the rebuilt", "the gap",
                    "the span", "the kind"))
    for r in rows:
        if r["the_unit"] in (0, 23, 24, 31, 32, 36, 37, 38, 39, 40, 41) \
                or abs(r["the_gap_pct"]) > THE_VOLUME_TOLERANCE_PCT:
            lines.append("  %-5d %14.1f %14.1f %8.2f%% %10s %8s"
                         % (r["the_unit"], r["the_delivered_mm3"],
                            r["the_rebuilt_mm3"], r["the_gap_pct"],
                            ("%.2f" % r["the_span_mm"])
                            if r["the_span_mm"] is not None else "-",
                            r["the_kind"]))
    lines.append("")
    lines.append("  the drums that differ from the current CAD by more than "
                 "%d %%: %d of %d"
                 % (THE_VOLUME_TOLERANCE_PCT, len(off), len(rows)))
    for r in off:
        lines.append("    the unit %2d: %+7.2f %% (%s)"
                     % (r["the_unit"], r["the_gap_pct"], r["the_kind"]))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **PLAIN **DRUMS **MUST **MATCH
    # *** **EXACTLY**, *** **OR **THE **COMPARISON **IS **NOT **MEASURING
    # *** **WHAT **IT **CLAIMS** *** *** *** *** ***.
    plain_ok = sum(1 for r in plain
                   if abs(r["the_gap_pct"]) <= THE_VOLUME_TOLERANCE_PCT)
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the plain drums -- the ones with no joint on them -- must")
    lines.append("  match the current CAD, or the comparison is measuring the")
    lines.append("  wrong thing.")
    lines.append("    the plain drums that match: %d of %d"
                 % (plain_ok, len(plain)))
    lines.append("    the joint drums: %d"
                 % len([r for r in rows if r["the_kind"] == "joint"]))
    control_fired = plain_ok == len(plain)
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the plain drums do not match the current CAD")
    if off:
        problems.append("%d drums differ from the current CAD by more than "
                        "%d %%, so the delivered files are not what the repo "
                        "builds" % (len(off), THE_VOLUME_TOLERANCE_PCT))
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  EVERY DRUM IN THE DELIVERED FILES IS THE CURRENT CAD's")
        lines.append("  OWN DRUM, HOLLOW TO THE DEPTH ITS OWN BORE ALLOWS.")
    lines.append("")

    out = {
        "the_rows": rows,
        "the_off": [{"the_unit": r["the_unit"],
                     "the_gap_pct": r["the_gap_pct"],
                     "the_kind": r["the_kind"]} for r in off],
        "the_plain_ok": plain_ok,
        "the_plain_total": len(plain),
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    (HERE / "v30_eng_span.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(lines))
    print("WROTE v30_eng_span.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
