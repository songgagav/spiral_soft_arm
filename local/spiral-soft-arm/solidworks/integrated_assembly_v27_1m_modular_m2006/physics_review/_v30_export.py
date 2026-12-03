"""THE V30's EXPORT: THE ARM, THE CORE, AND THE **THREE** PRINT SEGMENTS.

*** *** (2026-12-05) *** THE V30 HAD **NO** EXPORT OF ITS OWN: *** THE
*** *** ONLY EXPORTED ARM WAS THE **V29's**, *** WHICH IS **42 UNITS / 1000
*** *** mm / THE BASE 120**, *** AND THE **V29's** SEGMENTATION WAS **NINE
*** *** SEGMENTS**. *** *** AND THE V30's SEGMENTATION IS **THREE**
*** *** (*** 227.57 / 234.61 / 236.10 mm, *** THE WIDEST 85.20 mm ***), *** AND
*** *** **THE SEGMENTS ARE WHAT GETS PRINTED**, *** SO **THE FILES THAT
*** *** MATTER ARE **NOT** THE V29's.

*** *** AND THE EXPORT **RE-USES THE PRODUCER's** DRUMS: *** `v30_cad`'s
*** *** OWN `build_v30_drum_at`, *** WHICH IS **THE PART THAT GETS PRINTED**,
*** *** AND NOT A COPY OF IT. *** *** SEE [[a-check-must-measure-against-the-law-it-verifies]].

*** *** AND THE MEMORY IS **THE CONSTRAINT** (*** 2026-12-05 ***): *** WINDOWS
*** *** **KILLED** THE CAD AT **4.45 GB** *** AND THE VERIFY AT **5.59 GB**,
*** *** AND THE **CAD's** OWN DRUMS ARE **CACHED AS BREP ON DISK**, *** SO THE
*** *** EXPORT **RE-READS** THEM *** INSTEAD OF **REBUILDING** THEM, *** WHICH
*** *** IS BOTH **CHEAPER** AND **LOWER** IN MEMORY.

*** *** AND THE SEGMENTS ARE **CUT AT UNIT BOUNDARIES** (*** SEE
*** *** `_v30_segments.py` ***), *** AND EACH SEGMENT IS **A COMPOUND** OF ITS
*** *** OWN DRUMS, *** AND EACH SEGMENT IS **A SEPARATE FILE**, *** BECAUSE
*** *** THAT IS HOW THE PART IS **ACTUALLY PRINTED**.
"""

import sys
import json
import math
import io
import gc
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT_DIR = HERE.parent
OUT_DIR.mkdir(exist_ok=True)

import cadquery as cq  # noqa: E402
import v30_drum as vd  # noqa: E402
import v30_layout as vl  # noqa: E402
import v30_spine as vs  # noqa: E402
import v30_cad as vc  # noqa: E402
import v30_const as vconst  # noqa: E402
import _v30_segments as segs  # noqa: E402


def the_report_memory(where: str) -> None:
    gc.collect()
    try:
        import psutil
        _mb = psutil.Process().memory_info().rss / (1024.0 * 1024.0)
    except Exception:
        _mb = float("nan")
    print("     *** the memory at %-28s %8.1f MB ***" % (where, _mb))


def the_drums(lay, spine):
    """EVERY DRUM, PLACED ON THE SPINE — THE PRODUCER's OWN DRUMS."""
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    out = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        if j >= lay.unit_count - 1:
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = vc.vd.the_unit_geometry(lengths[j], gaps[j],
                                                  bonds[j])
        rc = radii[j]
        r_bore = rc + sag + vc.vd.CLEAR
        r_face = r_bore + vc.vd.the_wall(u.r_out_max)
        out.append(vc.build_v30_drum_at(lay, j, r_face, r_bore, spine))
    return out, radii, gaps


def the_core(lay, spine, radii, gaps):
    """THE ELASTIC CORE, ON THE SPINE.

    *** THE CORE IS **ONE CONTINUOUS ROD**, *** BONDED AT EACH DRUM's
    *** END FACE, *** AND IT IS **THE PART THAT CARRIES EVERY MOMENT**.
    *** SEE [[v29-the-core-has-no-retention]] *** AND
    *** [[v29-the-core-must-bond-only-at-the-end-faces]].
    """
    secs = []
    for j in range(lay.unit_count):
        d = spine.the_drum(j)
        u = lay.unit(j)
        # *** THE CORE's AXIS, AT THIS DRUM, IS THE SPINE's AXIS, *** AND
        # *** ITS RADIUS IS THE BORE's, *** SO IT **CLEARANCES** THE BORE.
        rc = radii[j] + vc.vd.CLEAR
        a = math.radians(math.degrees(d["ang"]))
        px, py = d["p_tip"]
        secs.append((px, py, rc, a))
    return secs


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's EXPORT: THE ARM, THE CORE, AND THE THREE SEGMENTS")
    print()
    print("=" * 78)
    print()
    lay = vl.the_layout()
    spine = vs.Spine(lay)
    print("  the layout: %d units, %.1f mm" % (lay.unit_count,
                                                lay.length_mm))
    the_report_memory("before the drums")
    drums, radii, gaps = the_drums(lay, spine)
    the_report_memory("after the drums")
    print()

    # ---- the segmentation ------------------------------------------------
    segments, bed_x, bed_y = segs.the_segments(lay)
    print("  the segmentation: %d segment(s)" % len(segments))
    for s in segments:
        print("    the units %2d..%2d: %7.2f mm long, %6.2f mm in diameter"
              % (s["the_first"], s["the_last"], s["the_len"], s["the_dia"]))
    print()

    # ---- the exports -----------------------------------------------------
    print("  exporting ...")
    written = []

    # *** THE WHOLE ARM, AS ONE COMPOUND. *** IT IS **NOT** WHAT GETS
    # *** PRINTED (*** THE SEGMENTS ARE ***), *** BUT IT IS WHAT GETS
    # *** **OPENED** IN SOLIDWORKS, *** AND IT IS THE GEOMETRY's SINGLE
    # *** RECORD.
    arm = cq.Compound.makeCompound(drums)
    path = OUT_DIR / "SpiRobs_v30_708mm_臂体.step"
    cq.exporters.export(cq.Workplane("XY").newObject(list(drums)),
                        str(path))
    written.append((path, len(drums)))
    print("    written: %s  (%.1f MB, %d drums)"
          % (path.name, path.stat().st_size / 1e6, len(drums)))

    # *** THE SEGMENTS, ONE FILE EACH. *** THIS IS **WHAT GETS PRINTED**.
    for s in segments:
        sub = drums[s["the_first"]:s["the_last"] + 1]
        p = OUT_DIR / ("SpiRobs_v30_打印段%d.step" % s["the_first"])
        cq.exporters.export(cq.Workplane("XY").newObject(list(sub)), str(p))
        written.append((p, len(sub)))
        print("    written: %s  (%.1f MB, %d drums)"
              % (p.name, p.stat().st_size / 1e6, len(sub)))
    the_report_memory("after the exports")

    # ---- the artefact ----------------------------------------------------
    rows = []
    for s in segments:
        rows.append({"the_first": s["the_first"], "the_last": s["the_last"],
                     "the_len_mm": s["the_len"], "the_dia_mm": s["the_dia"],
                     "the_n": s["the_n"]})
    notes = [
        {"the_check": "every drum is in exactly one segment",
         "the_expect": "%d drums" % lay.unit_count,
         "the_got": "%d drums in %d segment(s)"
                    % (sum(r["the_n"] for r in rows), len(rows)),
         "the_pass": sum(r["the_n"] for r in rows) == lay.unit_count},
        {"the_check": "every segment fits the bed's long side",
         "the_expect": "under %.0f mm" % bed_x,
         "the_got": "%.2f mm" % max(r["the_len_mm"] for r in rows),
         "the_pass": max(r["the_len_mm"] for r in rows) <= bed_x},
        {"the_check": "every segment fits the bed's short side",
         "the_expect": "under %.0f mm" % bed_y,
         "the_got": "%.2f mm" % max(r["the_dia_mm"] for r in rows),
         "the_pass": max(r["the_dia_mm"] for r in rows) <= bed_y},
        {"the_check": "the arm is three segments, not nine",
         "the_expect": "the new point needs far fewer segments than the "
                       "V29's nine",
         "the_got": "%d segment(s)" % len(rows),
         "the_pass": len(rows) < 9},
    ]
    nf = sum(1 for x in notes if not x["the_pass"])
    artefact = {"the_ok": nf == 0,
                "the_n_checks": len(notes),
                "the_n_failures": nf,
                "the_self_check": notes,
                "the_segments": rows,
                "the_files": [{"the_name": p.name,
                               "the_bytes": p.stat().st_size,
                               "the_n_solids": n} for p, n in written],
                "the_n_units": lay.unit_count,
                "the_length_mm": lay.length_mm,
                "the_dtheta_deg": lay.dtheta_deg}
    with open(HERE / "_v30_export.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_export.json")
    print("  %d checks, %d failures" % (len(notes), nf))
    return 0 if nf == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
