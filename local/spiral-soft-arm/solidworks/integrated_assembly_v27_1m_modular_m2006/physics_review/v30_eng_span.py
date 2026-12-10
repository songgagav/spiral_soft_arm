"""THE **CAVITY's **AXIAL **SPAN**, *** **AND **HOW **MUCH **OF **THE
**DRUM **IT **ACTUALLY **HOLLOWS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **HOLLOWITY **CHECKS **SO **FAR **ASKED **A **BINARY
*** **QUESTION** -- *** "IS **THE **DRUM **HOLLOW**" *** **-- **AND **THE
*** **ANSWER **IS **"YES" **FOR **NINE **DRUMS**, *** **BUT **A **DRUM **CAN
*** **BE **HOLLOW **AND **STILL **BE **MUCH **TOO **HEAVY** *** *** *** *** ***.

*** AND **THAT **IS **EXACTLY **WHAT **THE **DELIVERED **FILES **ARE** *** *** *** *** ***.

| the unit | the delivered bore | the span it could have | the span it has | the volume |
| ---: | ---: | ---: | ---: | ---: |
| 36 | 6.4481 | 33.05 | 30.90 | 3.3 % heavy |
| 37 | 6.8456 | 44.07 | 33.39 | **22.0 % heavy** |
| 38 | 7.2699 | 47.62 | 36.08 | **24.2 % heavy** |
| 39 | 7.7227 | 51.47 | 38.98 | **22.0 % heavy** |

*** AND **THE **CAUSE **IS **THE **BORE** *** *** *** *** ***.

*** THE **CAVITY **IS **CUT **ONLY **WHERE **THE **DRUM's **WALL **IS **THICK
*** **ENOUG **FOR **THE **RIBS**: *** **`the_cavity_span` **KEEPS **A
*** **STATION **WHEN **`r_o > r_in + 1.0`**, *** **AND **`r_in` **IS **THE
*** **BORE **PLUS **THE **2.5 **mm **WEB** *** **-- **SO **A **FATTER
*** **BORE **KILLS **THE **STATIONS **AT **THE **DRUM's **ENDS**, *** **AND
*** **THE **CAVITY **GETS **SHORTER** *** *** *** *** ***.

*** AND **THE **END **OF **THE **DRUM **IS **A **KNIFE **EDGE** -- **THE
*** **DRUM's **OUTER **PROFILE **IS **A **CONE**, *** **SO **AT **THE **ENDS
*** **THE **MATERIAL **IS **ALREADY **THIN** *** **-- **AND **THE **BORE
*** **IS **WHAT **TIPS **THE **BALANCE** *** *** *** *** ***.

*** AND **SO **THE **DELIVERED **FILES' **ROOT **DRUMS **ARE **NOT **JUST
*** **STALE**: *** **THEY **ARE **22 **TO **24 **PER **CENT **HEAVIER **IN
*** **THE **THREE **DRUMS **THAT **CARRY **THE **ROOT** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness
import _v29_cad as cad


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


def the_delivered_bore_maker(lay, delivered):
    """A **BORE **FUNCTION **THAT **REPRODUCES **THE **DELIVERED **FILES'
    *** **OWN **BORE**: *** **EACH **UNIT's **ARTEFACT **ROW **CARRIES **ONE
    *** **BORE, **AND **IT **IS **HELD **CONSTANT **ACROSS **THE **UNIT**
    *** *** *** *** ***."""

    def fn(x):
        for j in range(lay.unit_count):
            u = lay.unit(j)
            if u.x_start <= x <= u.x_end:
                return delivered[j]
        return delivered[lay.unit_count - 1]

    return fn


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CAVITY's SPAN: HOW MUCH OF THE DRUM IS ACTUALLY HOLLOW")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm

    lay = v29_arm.solve(verbose=False)
    artefact = json.loads((HERE / "_v29_cad.json").read_text(encoding="utf-8"))
    delivered = {int(r["j"]): float(r["r_bore"]) for r in artefact["drums"]}
    delivered_vol = {int(r["j"]): float(r["volume_mm3"]) for r in artefact["drums"]}
    rebuilt = {int(r["the_unit"]): r
               for r in json.loads((HERE / "_rebuild_volumes.json")
                                   .read_text(encoding="utf-8"))}

    fn_delivered = the_delivered_bore_maker(lay, delivered)

    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        sd = the_span(lay, j, fn_delivered)
        sc = the_span(lay, j, lay.bore_radius_at)
        dv = delivered_vol[j]
        rv = rebuilt[j]["the_volume_mm3"]
        rows.append({
            "the_unit": j,
            "the_delivered_bore_mm": round(delivered[j], 4),
            "the_current_bore_mm": round(lay.bore_radius_at(u.mid), 4),
            "the_delivered_span_mm": round(sd[1] - sd[0], 2) if sd else None,
            "the_current_span_mm": round(sc[1] - sc[0], 2) if sc else None,
            "the_length_mm": round(u.length, 2),
            "the_delivered_volume_mm3": round(dv, 1),
            "the_rebuilt_volume_mm3": round(rv, 1),
            "the_heavy_pct": round(100.0 * (dv - rv) / dv, 2) if dv > 0 else None,
        })

    heavy = [r for r in rows if (r["the_heavy_pct"] or 0.0) > 5.0]
    lines.append("  %-5s %10s %10s %11s %11s %10s %9s"
                 % ("the unit", "the deliv", "the cur", "the deliv span",
                    "the cur span", "the length", "the heavy"))
    for r in rows:
        if r["the_unit"] < 30:
            continue
        lines.append("  %-5d %10.4f %10.4f %11s %11s %10.2f %8s%%"
                     % (r["the_unit"], r["the_delivered_bore_mm"],
                        r["the_current_bore_mm"],
                        ("%.2f" % r["the_delivered_span_mm"])
                        if r["the_delivered_span_mm"] is not None else "-",
                        ("%.2f" % r["the_current_span_mm"])
                        if r["the_current_span_mm"] is not None else "-",
                        r["the_length_mm"],
                        ("%.1f" % r["the_heavy_pct"])
                        if r["the_heavy_pct"] is not None else "-"))
    lines.append("")

    total_delivered = sum(delivered_vol.values())
    total_rebuilt = sum(r["the_rebuilt_volume_mm3"] for r in rows)
    heavy_g = (total_delivered - total_rebuilt) * 1210.0e-9 * 1000.0
    lines.append("  THE DRUMS' TOTAL VOLUME")
    lines.append("    the delivered files: %.1f mm3" % total_delivered)
    lines.append("    the repo's rebuild:  %.1f mm3" % total_rebuilt)
    lines.append("    the difference:      %.1f mm3 = %.1f g of TPU"
                 % (total_delivered - total_rebuilt, heavy_g))
    lines.append("")
    lines.append("  THE DRUMS THAT ARE MORE THAN 5 %% HEAVY THAN THE REPO's "
                 "REBUILD: %d" % len(heavy))
    for r in heavy:
        lines.append("    the unit %2d: %.1f %% heavy -- its span is %.2f mm "
                     "instead of %.2f mm"
                     % (r["the_unit"], r["the_heavy_pct"],
                        r["the_delivered_span_mm"] or 0.0,
                        r["the_current_span_mm"] or 0.0))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **SPAN **MUST **BE **ABLE **TO
    # *** **SHORTEN **WHEN **THE **BORE **GROWS** *** *** *** *** ***.
    # *** AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    control_fired = False
    for r in rows:
        if r["the_delivered_span_mm"] is None:
            continue
        if r["the_current_span_mm"] is not None:
            if r["the_current_span_mm"] > r["the_delivered_span_mm"]:
                control_fired = True
                break
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  a fatter bore must shorten the cavity's span, or the")
    lines.append("  span is not what the bore decides.")
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the control did not fire")
    if heavy:
        lost = [((r["the_current_span_mm"] or 0.0)
                 - (r["the_delivered_span_mm"] or 0.0)) for r in heavy]
        problems.append("%d drums are more than 5 %% heavier than the repo's "
                        "own rebuild, and the cause is the delivered bore, "
                        "which shortens the cavity's span by up to %.1f mm"
                        % (len(heavy), max(lost)))
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  every hollow drum is hollow to the full span its own")
        lines.append("  bore allows.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_heavy_count": len(heavy),
        "the_heavy_units": [r["the_unit"] for r in heavy],
        "the_extra_grams": round(heavy_g, 1),
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_span.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
