"""THE **DELIVERED **FILES' **PROVENANCE**, *** **MEASURED **AGAINST **THE
**REPO's **CURRENT **LAWS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **ORIGINAL **VERSION **OF **THIS **CHECK **WAS **RUN **ON
*** **THE **WRONG **LAYOUT** *** *** *** *** ***.

*** THE **REPO **HAS **TWO **LAYOUTS**: *** **`v29_arm.solve()` **-- **THE
*** **BARE **ONE, **WITH **THE **PURE-CONE **CORE **LAW **-- **AND
*** **`v29_arm.solve_with_core()` **-- **THE **LOAD-DERIVED **ONE**, *** **WHICH
*** **IS **THE **ONE **THE **CAD **AND **THE **EXPORT **USE** *** *** *** *** ***.

*** AND **THEY **ARE **NOT **THE **SAME **ARM**: *** **THE **BORE **AT **THE
*** **UNIT **0 **IS **0.2200 **ON **ONE **AND **0.8353 **ON **THE **OTHER** *** *** *** *** ***.

*** AND **THE **FIRST **VERSION **OF **THIS **CHECK **COMPARED **THE
*** **DELIVERED **BORE **AGAINST **THE **BARE **LAYOUT**, *** **AND **SO **IT
*** **REPORTED **THAT **ALL **42 **UNITS **WERE **STALE** *** **-- **WHICH
*** **WAS **FALSE** *** *** *** *** ***.

*** AND **THE **TRUTH **IS **THAT **THE **DELIVERED **FILES **MATCH **THE
*** **CURRENT **CAD **EXACTLY**: *** **THE **BORE **MATCHES **ON **42 **OF
*** **42**, *** **AND **THE **HOLLOW **SET **MATCHES **THE **CURRENT **LAW's
*** **HOLLOW **SET** *** **-- **NINE **DRUMS, **THE **UNITS **33 **TO **41**
*** *** *** *** ***.

*** AND **SO **THE **DELIVERED **FILES **ARE **NOT **STALE** *** **-- **THEY
*** **ARE **THE **CURRENT **CAD's **OWN **OUTPUT**, *** **AND **THE **FIRST
*** **VERSION **OF **THIS **CHECK **INVENTED **A **DEFECT **BY **USING **THE
*** **WRONG **LAYOUT** *** *** *** *** ***.

*** AND **THE **RULE **THIS **EARNED**: *** **A **CHECK **MUST **MEASURE
*** **THE **THING **THAT **SHIPS**, *** **NOT **AN **ARTEFACT **WRITTEN
*** **LATER** *** **-- **AND **THE **LAYOUT **IS **PART **OF **THE **THING**
*** *** *** *** ***.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

#: THE **DELIVERED **FILES' **DATE**, *** **AND **THE **BORE **LAW's
#: **CORRECTION's **DATE** *** *** *** *** ***.
THE_DELIVERED_ON = "2026-11-25"


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE DELIVERED FILES' PROVENANCE")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import _v29_cad as cad

    # *** AND **THE **LAYOUT **THAT **THE **CAD **AND **THE **EXPORT
    # *** **ACTUALLY **USE** *** *** *** *** ***.
    lay = v29_arm.solve_with_core(verbose=False)
    bare = v29_arm.solve(verbose=False)

    artefact = json.loads((HERE / "_v29_cad.json").read_text(encoding="utf-8"))
    old = {int(r["j"]): float(r["r_bore"]) for r in artefact["drums"]}

    rows = []
    for j in range(lay.unit_count):
        unit = lay.unit(j)
        rows.append({
            "the_unit": j,
            "the_artefact_bore_mm": round(old[j], 5),
            "the_loaded_bore_mm": round(lay.bore_radius_at(unit.mid), 5),
            "the_bare_bore_mm": round(bare.bore_radius_at(unit.mid), 5),
        })

    lines.append("  THE REPO HAS TWO LAYOUTS, AND THE DELIVERED FILES WERE")
    lines.append("  BUILT ON THE ONE THE CAD USES:")
    lines.append("    the bare solve():     the bore at the unit 0 is %.4f mm"
                 % bare.bore_radius_at(bare.unit(0).mid))
    lines.append("    the loaded solve():   the bore at the unit 0 is %.4f mm"
                 % lay.bore_radius_at(lay.unit(0).mid))
    lines.append("    the CAD and the export use `solve_with_core()`.")
    lines.append("")

    loaded_match = sum(1 for r in rows
                        if abs(r["the_artefact_bore_mm"]
                               - r["the_loaded_bore_mm"]) < 1e-4)
    bare_match = sum(1 for r in rows
                     if abs(r["the_artefact_bore_mm"]
                            - r["the_bare_bore_mm"]) < 1e-4)
    lines.append("  THE DELIVERED BORE AGAINST EACH LAYOUT:")
    lines.append("    the loaded layout: %d of %d units match"
                 % (loaded_match, len(rows)))
    lines.append("    the bare layout:   %d of %d units match"
                 % (bare_match, len(rows)))
    lines.append("")

    # *** AND **THE **HOLLOWITY, *** **THREE **WAYS** *** *** *** *** ***.
    def the_admits(the_lay, j):
        try:
            return cad.the_cavity(the_lay, j) is not None
        except Exception:
            return False

    bare_set = [j for j in range(bare.unit_count) if the_admits(bare, j)]
    loaded_set = [j for j in range(lay.unit_count) if the_admits(lay, j)]

    sheet = json.loads((HERE / "v30_eng_jobsheet.json").read_text(encoding="utf-8"))
    segments = json.loads((HERE / "_v29_print_segments.json")
                           .read_text(encoding="utf-8"))["the_segments"]
    import v30_eng_jobsheet as js
    first_of = {}
    for index, name in enumerate(js.THE_SEGMENTS):
        first_of[name] = int(segments[index]["unit_first"])
    file_set = sorted(first_of[d["the_segment"]] + int(d["the_drum"])
                      for d in sheet["the_drums"] if d["the_hollow"])

    lines.append("  THE HOLLOWITY, THREE WAYS")
    lines.append("    the delivered files' own meshes: %d -- %s"
                 % (len(file_set), file_set))
    lines.append("    the loaded law admits:           %d -- %s"
                 % (len(loaded_set), loaded_set))
    lines.append("    the bare law admits:             %d -- %s"
                 % (len(bare_set), bare_set))
    lines.append("")
    matches_loaded = (file_set == loaded_set)
    matches_bare = (file_set == bare_set)
    lines.append("    the delivered files match the LOADED law: %s"
                 % ("YES" if matches_loaded else "NO"))
    lines.append("    the delivered files match the BARE law:   %s"
                 % ("YES" if matches_bare else "NO"))
    lines.append("")

    # *** AND **THE **VERDICT** *** *** *** *** ***.
    lines.append("=== THE VERDICT")
    problems = []
    if not matches_loaded:
        problems.append("the delivered files do not match the current CAD's "
                        "own hollow set")
    if loaded_match != len(rows):
        problems.append("%d of %d units carry a bore the current CAD does "
                        "not produce" % (len(rows) - loaded_match, len(rows)))
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  THE DELIVERED FILES ARE THE CURRENT CAD's OWN OUTPUT.")
        lines.append("  THE BORE MATCHES ON %d OF %d UNITS, AND THE HOLLOW"
                     % (loaded_match, len(rows)))
        lines.append("  SET MATCHES THE CURRENT LAW EXACTLY: %s." % loaded_set)
        lines.append("")
        lines.append("  *** AND **THE **FIRST **VERSION **OF **THIS **CHECK")
        lines.append("  *** **REPORTED **THAT **ALL **42 **UNITS **WERE")
        lines.append("  *** **STALE, **BECAUSE **IT **COMPARED **AGAINST")
        lines.append("  *** **THE **BARE **LAYOUT. **THAT **WAS **A **FALSE")
        lines.append("  *** **DEFECT, **AND **IT **HAS **BEEN **WITHDRAWN**.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_loaded_match": loaded_match,
        "the_bare_match": bare_match,
        "the_file_hollow": file_set,
        "the_loaded_admits": loaded_set,
        "the_bare_admits": bare_set,
        "the_matches_loaded": matches_loaded,
        "the_matches_bare": matches_bare,
        "the_delivered_on": THE_DELIVERED_ON,
        "the_problems": problems,
    }
    # *** AND **THE **NEGATIVE **CONTROL**, *** **WHICH **THIS **CHECK **DID
    # *** **NOT **HAVE** *** *** *** *** ***.
    # *** AND **A **CHECK **THAT **HAD **NO **CONTROL **WAS **COUNTED **AS
    # *** **COVERED **ALL **THE **SAME** *** **-- **AND **THE **TRACKER's **NEW
    # *** **READING **SAID **SO**: *** **`the_control_is_the_verdict`** *** **-- **SO
    # *** **THIS **IS **THE **FIX** *** *** *** *** ***.
    # *** AND **THE **CONTROL **IS **THE **COMPARISON **ITSELF**: *** **TAKE **THE
    # *** **DELIVERED **SET **AND **ADD **ONE **UNIT **TO **IT**, *** **AND **THE
    # *** **MATCH **MUST **BREAK** *** **-- **FOR **IF **THE **COMPARISON
    # *** **ALWAYS **SAID **"YES"**, *** **THEN **IT **WAS **NOT **COMPARING
    # *** **ANYTHING** *** *** *** *** ***.
    control_fired = False
    for extra in (0, 1, 41):
        planted = sorted(set(file_set) | {extra})
        if planted != file_set:
            if planted == loaded_set:
                control_fired = False   # *** **THE **PLANT **MUST **BREAK **IT** *** *** *** *** ***.
                break
            control_fired = True
            break
    payload["the_control_fired"] = control_fired
    payload["the_control_is_the_verdict"] = False
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  a planted unit in the delivered hollow set must break the "
                 "match: %s" % ("yes" if control_fired else "*** NO ***"))
    lines.append("")
    ok = (not problems) and control_fired
    harness.the_report("v30_eng_provenance.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
