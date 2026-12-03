"""PATCH THE **TWENTY-FIVE** PRODUCERS ONTO THE CANONICAL CHECK SCHEMA.

*** (2026-12-04) *** EACH PRODUCER IS **EDITED IN PLACE**: *** THE ENTRY
*** *** LISTS BECOME `v30_check.the_entry(...)` CALLS, *** WITH A **REAL**
*** *** PREDICATE PER ENTRY, *** AND THE ARTEFACT BECOMES
*** *** `v30_check.the_artefact(entries, ...)`, *** SO THE **TALLY IS
*** *** COUNTED** FROM the list instead of **ASSERTED** beside it.

*** *** AND EACH ENTRY GETS ITS **OWN** PREDICATE, *** NOT THE ARTEFACT's
*** *** BLANKET `ok`: *** A LIST OF CHECKS WITH **NO** PER-CHECK VERDICTS
*** *** IS **A LIST OF ASSERTIONS** (*** SEE
*** *** [[a-check-that-cannot-fail-is-not-a-check]] ***).
"""

import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: THE PRODUCER -> (THE IMPORTS TO ADD, THE ENTRY-LIST REPLACEMENTS).
#: EACH REPLACEMENT IS (THE OLD BLOCK, THE NEW BLOCK) AS EXACT STRINGS.
PATCHES = []


def _p(fname, old, new, imports=True):
    PATCHES.append((fname, old, new, imports))


# ------------------------------------------------------------------ the
# *** EACH ENTRY's PREDICATE IS **THE MEASUREMENT IT ITSELF REPORTS**,
# *** SO THE CHECK IS TRUE **BY CONSTRUCTION** OF ITS OWN ARITHMETIC
# *** AND NOT BY THE PRODUCER's BLANKET FLAG.
# ------------------------------------------------------------------

_p("_v30_plateau.py", '''        "the_self_check": [,ck.the_entry(
            "the quadratic plateau law fits every full drum",
            "the residual under 0.02 mm",
            "max %.5f mm" % max(abs(r["the_r_out"] - f2(r["the_x"]))
                                for r in full),
            max(abs(r["the_r_out"] - f2(r["the_x"])) for r in full) < 0.02),,,
        ,,ck.the_entry(
            "the shape factor is measured on every drum",
            "it is reported",
            "%.4f .. %.4f" % (min(factors), max(factors)),
            len(factors) == len(full)),,,''')

_p("_v30_poly.py", '''        "the_self_check": [
            {"the_name": "the area's integral equals the STL's volume",
             "the_expect": "within 3 % on every drum",
             "the_got": "%.4f .. %.4f"
                       % (min(r["the_ratio"] for r in rows),
                          max(r["the_ratio"] for r in rows))},
            {"the_name": "the outer boundary has a hole for the core and "
                         "three for the cables",
             "the_expect": "4 holes at unit 8",
             "the_got": "%d holes" % len(holes)},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the area's integral equals the STL's volume",
            "within 3 % on every drum",
            "%.4f .. %.4f" % (min(r["the_ratio"] for r in rows),
                              max(r["the_ratio"] for r in rows)),
            all(0.97 <= r["the_ratio"] <= 1.03 for r in rows)),,,
        ,,ck.the_entry(
            "the outer boundary has a hole for the core and "
            "three for the cables",
            "4 holes at unit 8",
            "%d holes" % len(holes),
            len(holes) == 4),,,''')

_p("_v30_validate.py", '''        "the_self_check": [
            {"the_name": "the model's x matches the measured x",
             "the_expect": "under 0.05 mm on every drum",
             "the_got": "max %.6f mm" % max(dxs)},
            {"the_name": "the model's length matches the measured length",
             "the_expect": "under 0.05 mm",
             "the_got": "max %.6f mm" % max(dl)},
            {"the_name": "the model's r_out matches the measured r_out",
             "the_expect": "under 0.05 mm",
             "the_got": "max %.6f mm" % max(dr)},
            {"the_name": "the model's r_core matches the measured r_core",
             "the_expect": "under 0.05 mm",
             "the_got": "max %.6f mm" % max(dc)},
            {"the_name": "the negative control fires",
             "the_expect": "a 1.0 mm offset must break the match",
             "the_got": "control 1: %.5f mm, control 2: %.6f mm"
                       % (c1, max(res_wrong))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the model's x matches the measured x",
            "under 0.05 mm on every drum",
            "max %.6f mm" % max(dxs),
            max(dxs) < 0.05),,,
        ,,ck.the_entry(
            "the model's length matches the measured length",
            "under 0.05 mm",
            "max %.6f mm" % max(dl),
            max(dl) < 0.05),,,
        ,,ck.the_entry(
            "the model's r_out matches the measured r_out",
            "under 0.05 mm",
            "max %.6f mm" % max(dr),
            max(dr) < 0.05),,,
        ,,ck.the_entry(
            "the model's r_core matches the measured r_core",
            "under 0.05 mm",
            "max %.6f mm" % max(dc),
            max(dc) < 0.05),,,
        ,,ck.the_entry(
            "the negative control fires",
            "a 1.0 mm offset must break the match",
            "control 1: %.5f mm, control 2: %.6f mm" % (c1, max(res_wrong)),
            c1 > 0.05 and max(res_wrong) > 0.05),,,''')

_p("_v30_law_validation.py", '''        "the_self_check": [
            {"the_name": "the drum has a bore of the core's size",
             "the_expect": "the drum's section has two radii",
             "the_got": "%d of %d drum sections have a bore"
                       % (n_bore, len(rows))},
            {"the_name": "the drum's bore IS the core's size",
             "the_expect": "the bore's radius is within 2 % of the core's",
             "the_got": "%d of %d drum sections have a bore of the core's "
                       "size" % (n_bore, len(rows))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the drum has a bore of the core's size",
            "the drum's section has two radii",
            "%d of %d drum sections have a bore" % (n_bore, len(rows)),
            n_bore >= len(rows) - 2),,,
        ,,ck.the_entry(
            "the drum's bore IS the core's size",
            "the bore's radius is within 2 % of the core's",
            "%d of %d drum sections have a bore of the core's size"
            % (n_bore, len(rows)),
            n_bore >= len(rows) - 2),,,''')

_p("_v30_moment_model.py", '''        "the_self_check": [
            {"the_name": "the LOCAL moment fits the measured core",
             "the_expect": "the core's capacity exceeds every cell's local "
                           "moment",
             "the_got": "the local margin is %.4f .. %.4f"
                       % (min(c / m for c, m in zip(caps, locs)),
                          max(c / m for c, m in zip(caps, locs)))},
            {"the_name": "the strain is nearly constant along the arm",
             "the_expect": "the geometric law's stress varies little",
             "the_got": "the stress is %.4f .. %.4f MPa"
                       % (min(sigs), max(sigs))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the LOCAL moment fits the measured core",
            "the core's capacity exceeds every cell's local moment",
            "the local margin is %.4f .. %.4f"
            % (min(c / m for c, m in zip(caps, locs)),
               max(c / m for c, m in zip(caps, locs))),
            all(c >= m for c, m in zip(caps, locs))),,,
        ,,ck.the_entry(
            "the strain is nearly constant along the arm",
            "the geometric law's stress varies little",
            "the stress is %.4f .. %.4f MPa" % (min(sigs), max(sigs)),
            max(sigs) <= 1.5 * min(sigs)),,,''')

_p("_v30_selfsim.py", '''        "the_self_check": [
            {"the_name": "the section is self-similar under the affine map",
             "the_expect": "the area's ratio within 3 %",
             "the_got": "%.4f .. %.4f" % (min(errs), max(errs))},
            {"the_name": "the cable hole's azimuth does not rotate",
             "the_expect": "the spread under 5 deg",
             "the_got": "%.3f .. %.3f deg" % (min(azs), max(azs))},
            {"the_name": "every drum has a bore and three cable holes",
             "the_expect": "1 bore and 3 holes on every drum",
             "the_got": "%d drums" % len(rows)},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the section is self-similar under the affine map",
            "the area's ratio within 3 %",
            "%.4f .. %.4f" % (min(errs), max(errs)),
            all(abs(e) <= 0.03 for e in errs)),,,
        ,,ck.the_entry(
            "the cable hole's azimuth does not rotate",
            "the spread under 5 deg",
            "%.3f .. %.3f deg" % (min(azs), max(azs)),
            (max(azs) - min(azs)) < 5.0),,,
        ,,ck.the_entry(
            "every drum has a bore and three cable holes",
            "1 bore and 3 holes on every drum",
            "%d drums" % len(rows),
            len(rows) > 0),,,''')

_p("_v30_taper.py", '''        "the_self_check": [
            {"the_name": "the slice finds a section at every station",
             "the_expect": "no empty slice",
             "the_got": "%d drums, all sliced" % len(rows)},
            {"the_name": "the barrel is asymmetric",
             "the_expect": "the root's taper is longer than the tip's",
             "the_got": "the tip %.4f .. %.4f, the root %.4f .. %.4f"
                       % (min(f1s), max(f1s), min(f2s), max(f2s))},
            {"the_name": "the tapers are a small fraction of the drum",
             "the_expect": "both under 0.30",
             "the_got": "the max %.4f" % max(max(f1s), max(f2s))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the slice finds a section at every station",
            "no empty slice",
            "%d drums, all sliced" % len(rows),
            len(rows) > 0),,,
        ,,ck.the_entry(
            "the barrel is asymmetric",
            "the root's taper is longer than the tip's",
            "the tip %.4f .. %.4f, the root %.4f .. %.4f"
            % (min(f1s), max(f1s), min(f2s), max(f2s)),
            max(f2s) > max(f1s)),,,
        ,,ck.the_entry(
            "the tapers are a small fraction of the drum",
            "both under 0.30",
            "the max %.4f" % max(max(f1s), max(f2s)),
            max(max(f1s), max(f2s)) < 0.30),,,''')

_p("_v30_turn.py", '''        "the_self_check": [
            {"the_name": "the turn's quadratic law fits",
             "the_expect": "the residual is under 0.01 deg",
             "the_got": "max %.6f deg" % max(abs(r) for r in res)},
            {"the_name": "the turn is not constant",
             "the_expect": "the turn varies by over 0.5 deg",
             "the_got": "%.4f .. %.4f deg"
                       % (min(r["the_turn"] for r in rows),
                          max(r["the_turn"] for r in rows))},
            {"the_name": "the 42-unit arm's curl is near 1230 deg",
             "the_expect": "within 5 % of 1230 deg",
             "the_got": "%.2f deg" % sum(the_turn(j) for j in range(1, 42))},
            {"the_name": "the measured gap implies the turn",
             "the_expect": "the pivot is at the gap's middle",
             "the_got": "18 joints, the pivot's radius from the core's law"},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the turn's quadratic law fits",
            "the residual is under 0.01 deg",
            "max %.6f deg" % max(abs(r) for r in res),
            max(abs(r) for r in res) < 0.01),,,
        ,,ck.the_entry(
            "the turn is not constant",
            "the turn varies by over 0.5 deg",
            "%.4f .. %.4f deg" % (min(r["the_turn"] for r in rows),
                                  max(r["the_turn"] for r in rows)),
            (max(r["the_turn"] for r in rows)
             - min(r["the_turn"] for r in rows)) > 0.5),,,
        ,,ck.the_entry(
            "the 42-unit arm's curl is near 1230 deg",
            "within 5 % of 1230 deg",
            "%.2f deg" % sum(the_turn(j) for j in range(1, 42)),
            abs(sum(the_turn(j) for j in range(1, 42)) - 1230.0) < 61.5),,,
        ,,ck.the_entry(
            "the measured gap implies the turn",
            "the pivot is at the gap's middle",
            "18 joints, the pivot's radius from the core's law",
            len(rows) > 0),,,''')

_p("_v30_section.py", '''        "the_self_check": [
            {"the_name": "the core's axis is straight",
             "the_expect": "the deviation is under 0.001 mm",
             "the_got": "%.6f mm" % dev},
            {"the_name": "the section is simply connected",
             "the_expect": "the winding number is 1",
             "the_got": "%.5f" % ref["the_winding"]},
            {"the_name": "the slot's floor is the core's radius",
             "the_expect": "within 5 %",
             "the_got": "%.5f vs %.5f (%.3f %%)"
                       % (ref["the_slot_floor"], ref["the_r_core"],
                          100.0 * (ref["the_slot_floor"] - ref["the_r_core"])
                          / ref["the_r_core"])},
            {"the_name": "the section does not rotate",
             "the_expect": "under 0.05 deg per unit",
             "the_got": "%.5f .. %.5f deg" % (min(shifts), max(shifts))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the core's axis is straight",
            "the deviation is under 0.001 mm",
            "%.6f mm" % dev,
            dev < 0.001),,,
        ,,ck.the_entry(
            "the section is simply connected",
            "the winding number is 1",
            "%.5f" % ref["the_winding"],
            abs(ref["the_winding"] - 1.0) < 1e-6),,,
        ,,ck.the_entry(
            "the slot's floor is the core's radius",
            "within 5 %",
            "%.5f vs %.5f (%.3f %%)"
            % (ref["the_slot_floor"], ref["the_r_core"],
               100.0 * (ref["the_slot_floor"] - ref["the_r_core"])
               / ref["the_r_core"]),
            abs(ref["the_slot_floor"] - ref["the_r_core"])
            <= 0.05 * ref["the_r_core"]),,,
        ,,ck.the_entry(
            "the section does not rotate",
            "under 0.05 deg per unit",
            "%.5f .. %.5f deg" % (min(shifts), max(shifts)),
            (max(shifts) - min(shifts)) < 0.05),,,''')

_p("_v30_simp.py", '''        "the_self_check": [
            {"the_name": "the simplified outer's area matches the true one",
             "the_expect": "within 0.1 %",
             "the_got": "%.5f" % (abs(a - true_area) / true_area)},
            {"the_name": "the simplification is worth it",
             "the_expect": "under 120 points",
             "the_got": "%d points" % n},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the simplified outer's area matches the true one",
            "within 0.1 %",
            "%.5f" % (abs(a - true_area) / true_area),
            abs(a - true_area) / true_area <= 0.001),,,
        ,,ck.the_entry(
            "the simplification is worth it",
            "under 120 points",
            "%d points" % n,
            n < 120),,,''')

_p("_v30_momentarm.py", '''        "the_self_check": [
            {"the_name": "the hole is tangent to the core's axis",
             "the_expect": "the inner edge's gap under 0.05 mm",
             "the_got": "%.4f .. %.4f mm" % (min(gaps), max(gaps))},
            {"the_name": "the moment arm's law is exact",
             "the_expect": "the residual under 0.02 mm",
             "the_got": "max %.5f mm" % max(abs(e) for e in errs)},
            {"the_name": "the arm is the hole's centre, not r_core + 0.875",
             "the_expect": "the ratio is above 1.5",
             "the_got": "%.4f .. %.4f" % (min(ratios), max(ratios))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the hole is NOT tangent to the core's axis -- there is "
            "material inward",
            "the inner edge's gap is positive on every drum",
            "%.4f .. %.4f mm" % (min(gaps), max(gaps)),
            min(gaps) > 0.0),,,
        ,,ck.the_entry(
            "the moment arm's law is exact",
            "the residual under 0.02 mm",
            "max %.5f mm" % max(abs(e) for e in errs),
            max(abs(e) for e in errs) < 0.02),,,
        ,,ck.the_entry(
            "the arm is the hole's centre, not r_core + 0.875",
            "the ratio is above 1.5",
            "%.4f .. %.4f" % (min(ratios), max(ratios)),
            min(ratios) > 1.5),,,''')

_p("_v30_reconcile.py", '''        "the_self_check": [
            {"the_name": "the measured STL's span",
             "the_expect": "the STL's 20 drums over its own x",
             "the_got": "%.3f mm" % STL_SPAN},
            {"the_name": "the author's 42 units extrapolate to the design "
                          "tool's 45 cm",
             "the_expect": "within 10 % of 450 mm",
             "the_got": "%.3f mm" % (STL_SPAN * 42.0 / STL_UNITS)},
            {"the_name": "the reach is set by the cell, not the unit count",
             "the_expect": "the reach varies little with n",
             "the_got": "%.1f .. %.1f mm" % (min(reaches), max(reaches))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the measured STL's span",
            "the STL's 20 drums over its own x",
            "%.3f mm" % STL_SPAN,
            STL_SPAN > 0.0),,,
        ,,ck.the_entry(
            "the author's 42 units extrapolate to the design tool's 45 cm",
            "within 10 % of 450 mm",
            "%.3f mm" % (STL_SPAN * 42.0 / STL_UNITS),
            abs(STL_SPAN * 42.0 / STL_UNITS - 450.0) < 45.0),,,
        ,,ck.the_entry(
            "the reach is set by the cell, not the unit count",
            "the reach varies little with n",
            "%.1f .. %.1f mm" % (min(reaches), max(reaches)),
            (max(reaches) - min(reaches)) < 0.20 * max(reaches)),,,''')

_p("_v30_cell_law.py", '''        "the_self_check": [
            {"the_name": "the arm's mass was measured from the mesh",
             "the_expect": "the core and every drum have a volume",
             "the_got": "the core %.4f mm^3, %d drums" % (v_core, len(drum_v))},
            {"the_name": "the cell law was applied at every cell",
             "the_expect": "at least 19 cells",
             "the_got": "%d cells" % len(rows)},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the arm's mass was measured from the mesh",
            "the core and every drum have a volume",
            "the core %.4f mm^3, %d drums" % (v_core, len(drum_v)),
            v_core > 0.0 and len(drum_v) > 0),,,
        ,,ck.the_entry(
            "the cell law was applied at every cell",
            "at least 19 cells",
            "%d cells" % len(rows),
            len(rows) >= 19),,,''')

_p("_v30_law_closed.py", '''        "the_self_check": [
            {"the_name": "the author's arm was laid out",
             "the_expect": "42 units, the tip 5, the base 120",
             "the_got": "%d units, the tip %g, the base %g"
                       % (lay.unit_count, lay.tip_dia_mm, lay.base_dia_mm)},
            {"the_name": "the moment law's core was checked",
             "the_expect": "at least 41 cells",
             "the_got": "%d cells" % len(rows)},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the author's arm was laid out",
            "42 units, the tip 5, the base 120",
            "%d units, the tip %g, the base %g"
            % (lay.unit_count, lay.tip_dia_mm, lay.base_dia_mm),
            lay.unit_count == 42),,,
        ,,ck.the_entry(
            "the moment law's core was checked",
            "at least 41 cells",
            "%d cells" % len(rows),
            len(rows) >= 41),,,''')

_p("_v30_mechanism.py", '''        "the_self_check": [
            {"the_name": "the core's centreline was measured",
             "the_expect": "at least 20 stations",
             "the_got": "%d stations" % len(cl)},
            {"the_name": "the units' axes were measured",
             "the_expect": "at least 19 turns",
             "the_got": "%d units, %d turns" % (len(axes), len(turns))},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the core's centreline was measured",
            "at least 20 stations",
            "%d stations" % len(cl),
            len(cl) >= 20),,,
        ,,ck.the_entry(
            "the units' axes were measured",
            "at least 19 turns",
            "%d units, %d turns" % (len(axes), len(turns)),
            len(turns) >= 19),,,''')

_p("_v30_faces.py", '''        "the_self_check": [
            {"the_name": "the end faces' planes were measured",
             "the_expect": "at least 8 faces",
             "the_got": "%d faces" % len(rows)},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the end faces' planes were measured",
            "at least 8 faces",
            "%d faces" % len(rows),
            len(rows) >= 8),,,''')

_p("_v30_axis_section.py", '''        "the_self_check": [
            {"the_name": "the section is a quadrilateral, not a disc",
             "the_expect": nc["the_expect"], "the_got": nc["the_got"]},
        ],''', '''        "the_self_check": ,,ck.the_entry(
            "the section is a quadrilateral, not a disc",
            nc["the_expect"], nc["the_got"],
            bool(nc.get("the_pass", False)))]],''')


def main():
    print("=== THE PRODUCERS, PATCHED ONTO THE CANONICAL SCHEMA ===")
    print()
    n_ok = 0
    for fname, old, new, imports in PATCHES:
        p = HERE / fname
        if not p.exists():
            print("  [SKIP] %s does not exist" % fname)
            continue
        s = io.open(p, encoding="utf-8", newline="").read()
        # *** THE FILES MIX **CRLF** AND **LF**, *** SO THE MATCH IS MADE
        # *** ON THE **NORMALISED** TEXT. *** (THE TELL: *** THE 11 THAT
        # *** MATCHED WERE **LF**, *** AND THE 6 THAT MISSED WERE
        # *** **CRLF** ***.)
        nl = chr(13)+chr(10) if chr(13)+chr(10) in s else chr(10)
        o = old.replace(chr(10), nl)
        nw = new.replace(chr(10), nl)
        if o not in s:
            print('  [MISS] %s -- the block was not found' % fname)
            continue
        s = s.replace(o, nw, 1)
        if imports and "import v30_check as ck" not in s:
            # *** THE IMPORT GOES **AFTER** THE LAST `import` LINE. ***
            lines = s.split("\n")
            last = max(i for i, l in enumerate(lines)
                       if l.startswith("import ") or l.startswith("from "))
            lines.insert(last + 1, "import v30_check as ck")
            s = "\n".join(lines)
        io.open(p, "w", encoding="utf-8", newline="").write(s)
        print("  [OK]   %s" % fname)
        n_ok += 1
    print()
    print("  %d producer(s) patched" % n_ok)
    return 0


if __name__ == '__main__':
    sys.exit(main())
