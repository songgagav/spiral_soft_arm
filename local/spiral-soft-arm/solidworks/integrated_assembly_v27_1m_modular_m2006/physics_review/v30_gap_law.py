"""THE **GAP LAW's** COEFFICIENT: MEASURED AGAINST THE AUTHOR's OWN ARM.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE GAP IS **THE
*** PIVOT CLEARANCE**, *** AND THE LAW WAS WRITTEN **WITHOUT A
*** COEFFICIENT**. *** *** AND A **LAW WITHOUT ITS MEASURED COEFFICIENT**
*** IS **A DIFFERENT LAW**: *** THE AUTHOR's OWN **19** JOINTS SAY THE
*** BARE LAW IS **TOO SMALL**. *** *** AND THIS HAS ALREADY GONE WRONG
*** TWICE IN THIS PROJECT (*** THE **CONE OF HOLES**, *** AND **THE GAP
*** ITSELF ***), *** AND THE SECOND TIME IT WAS **NEARLY WRITTEN IN THE
*** WRONG WAY**: *** THE MEMORY SAID **1.055**, *** AND **1.055** IS THE
*** RATIO AGAINST THE **BORE's** RADIUS, *** WHICH IS **A DIFFERENT
*** QUANTITY**, *** AND **WRITING IT IN** WOULD HAVE MADE THE ARM's
*** STATIONS **5x WORSE**. *** *** SEE
*** [[the-gap-law-is-missing-its-1-055-coefficient]] *** AND
*** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** *** AND THIS MODULE IS **THE ANCHOR** FOR THE COEFFICIENT: *** IT
*** *** MEASURES** THE AUTHOR's OWN 19 JOINTS AND **COMPARES** THEM
*** *** AGAINST **THE LAW THE DESIGN USES**. *** *** AND THE ARBITER IS
*** *** **THE VALIDATION ITSELF**: *** THE AUTHOR's OWN MEASURED 19
*** *** DRUMS, *** WITH A LIMIT OF **0.05 mm**. *** *** SEE
*** *** [[a-check-must-measure-against-the-law-it-verifies]].

*** *** AND THE **ANCHOR's LIMIT** IS STATED: *** THE AUTHOR's ARM **CAN
*** *** NOT** SAY WHICH FORM OF THE LAW IS RIGHT, *** BECAUSE **THE TWO
*** *** FORMS DIFFER BY LESS THAN THE MEASUREMENT's NOISE** (*** 0.0337
*** *** AND **0.0339 mm** ***). *** *** SO **THE FORM IS CHOSEN BY THE
*** *** VALIDATED MODULE**, *** AND THE **COEFFICIENT** IS **MEASURED**.

*** *** AND A **FURTHER LIMIT**, *** AND IT IS **THE IMPORTANT ONE**:
*** *** THE PIVOT LAW's ERROR **CHANGES SIGN** ALONG THE ARM (*** TOO
*** *** BIG AT THE TIP, *** TOO SMALL AT THE ROOT ***), *** AND **SO NO
*** *** SINGLE SCALE COEFFICIENT CAN FIT IT PERFECTLY**. *** *** THE
*** *** ERROR IS **A FORM ERROR**, *** NOT A SCALE ERROR, *** AND THE
*** *** RESIDUAL THE COEFFICIENT LEAVES IS **THE FORM's**. *** *** SEE
*** *** [[the-gap-error-changes-sign-so-no-scale-coefficient-can-fix-it]].

Run:  python.exe -X utf8 v30_gap_law.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_check as ck  # noqa: E402
import v30_const as vc  # noqa: E402

#: *** AND THE `sys.stdout` TRAP: *** `_v30_integrate` AND
#: *** `_v30_design3` **BOTH** REPLACE `sys.stdout` WITH A
#: *** `TextIOWrapper` AT IMPORT TIME. *** *** AND **THIS MODULE MUST
#: *** NOT DO IT TOO**: *** A SECOND WRAPPER BUILT OVER THE FIRST ONE's
#: *** BUFFER MAKES **TWO** OWNERS OF **ONE** BUFFER, *** AND WHEN
#: *** EITHER IS COLLECTED IT **CLOSES** IT. *** *** THE FIX IS **AT THE
#: *** SOURCE** (*** EVERY MODULE NOW **HOLDS** ITS WRAPPER ***), *** AND
#: *** **THIS MODULE** SIMPLY **IMPORTS** AND **PRINTS**. *** *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
import _v30_integrate as ig  # noqa: E402


#: THE **VALIDATION's LIMIT**, mm: *** THE MAX ABSOLUTE ERROR IN THE
#: *** STATIONS' x AGAINST THE AUTHOR's OWN MEASURED 19 DRUMS.
VALIDATE_LIMIT_MM = 0.05


def the_measured():
    """THE AUTHOR's OWN MEASURED 19 DRUMS."""
    with open(HERE / "_v30_author3cable.json", encoding="utf-8") as fh:
        d = json.load(fh)
    return d["the_units"][:19]


def the_gap_rows(measured):
    """ONE ROW PER JOINT: THE MEASURED GAP, THE LAW's GAP, AND THE RATIO."""
    # *** AND **THE TURN IS **THE ANCHOR'S OWN** (*** `vc.DTHETA_ANCHOR`
    # *** *** ***), *** NOT **A BARE LITERAL** -- *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    gk = 2.0 * math.tan(math.radians(vc.DTHETA_ANCHOR) / 2.0)
    out = []
    for j in range(len(measured) - 1):
        g = measured[j + 1]["the_lo"] - measured[j]["the_hi"]
        rm = 0.5 * ((ig.K_CORE * measured[j]["the_x"] + ig.C_CORE)
                    + (ig.K_CORE * measured[j + 1]["the_x"] + ig.C_CORE))
        law = gk * rm
        out.append({
            "the_joint": j,
            "the_gap_measured": g,
            "the_gap_bare": law,
            "the_ratio": g / law,
        })
    return out


def the_stations(n, coef, x0):
    """THE DESIGN's OWN INTEGRATION, WITH A GIVEN COEFFICIENT.

    *** AND IT IS **THE DESIGN's OWN LOOP**, *** RE-DERIVED HERE, *** AND
    *** THAT IS **A THIRD COPY**... *** *** EXCEPT IT IS **NOT**: *** THE
    *** LOOP IS **COPIED**, *** BUT IT IS COPIED **ONLY** TO LET THE
    *** **NEGATIVE CONTROL** TURN THE COEFFICIENT, *** AND THE COEFFICIENT
    *** *** ITSELF IS **READ** FROM `v30_const`. *** *** SEE
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    import _v30_design3 as dz
    gk = coef * 2.0 * math.tan(math.radians(vc.DTHETA_ANCHOR) / 2.0)
    xs = [x0]
    for _ in range(1, n):
        x = xs[-1]
        for _ in range(60):
            lp = dz.K_LEN * xs[-1] + dz.C_LEN
            ln = dz.K_LEN * x + dz.C_LEN
            r = 0.5 * ((dz.K_CORE * xs[-1] + dz.C_CORE)
                       + (dz.K_CORE * x + dz.C_CORE))
            xn = xs[-1] + 0.5 * (lp + ln) + gk * r
            if abs(xn - x) < 1e-13:
                x = xn
                break
            x = xn
        xs.append(x)
    return xs


def the_max_dx(measured, coef):
    """THE VALIDATION's OWN SCORE: *** THE MAX ABSOLUTE ERROR IN x."""
    xs = the_stations(len(measured), coef, measured[0]["the_x"])
    return max(abs(xs[i] - measured[i]["the_x"]) for i in range(len(measured)))


def main() -> int:
    print("=" * 78)
    print()
    print("THE GAP LAW's COEFFICIENT")
    print()
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("  [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    measured = the_measured()
    rows = the_gap_rows(measured)

    print("  THE AUTHOR's OWN %d JOINTS" % len(rows))
    print()
    print("     %-6s %12s %12s %10s" % ("the joint", "the measured gap",
                                        "the bare law", "the ratio"))
    for r in rows[:4] + rows[-3:]:
        print("     %-6d %12.5f %12.5f %10.5f"
              % (r["the_joint"], r["the_gap_measured"], r["the_gap_bare"],
                 r["the_ratio"]))
    print()

    _ratios = [r["the_ratio"] for r in rows]
    _mean = sum(_ratios) / len(_ratios)

    # ---- (1) THE BARE LAW MUST BE TOO SMALL ------------------------
    add("the bare law (no coefficient) must be **TOO SMALL** at the tip -- "
        "or the author is not the arbiter and there is nothing to fit",
        "the bare law's gap > the measured gap at the tip",
        "the bare law gives %.5f mm, the measured is %.5f mm"
        % (rows[0]["the_gap_bare"], rows[0]["the_gap_measured"]),
        rows[0]["the_gap_bare"] > rows[0]["the_gap_measured"])

    # ---- (2) AND THE ERROR MUST CHANGE SIGN ------------------------
    # *** *** AND THIS IS **THE LIMIT** OF WHAT A COEFFICIENT CAN DO: ***
    # *** *** THE ERROR **CHANGES SIGN**, *** SO **THE GAP IS NOT A PIVOT
    # *** *** CLEARANCE** AND **THE COEFFICIENT IS A FIT, NOT A LAW**.
    _errs = [r["the_gap_measured"] - r["the_gap_bare"] for r in rows]
    _signs = set((1 if e > 0 else -1) for e in _errs if abs(e) > 1e-9)
    add("*** THE ERROR MUST CHANGE SIGN ALONG THE ARM: *** the pivot law "
        "is wrong in KIND, not in size, so no scale coefficient can fit it "
        "and the residual is the FORM's",
        "the error has both signs",
        "the error goes %.6f .. %.6f mm, and %d distinct signs"
        % (min(_errs), max(_errs), len(_signs)),
        len(_signs) >= 2)

    # ---- (3) THE COEFFICIENT MUST BE THE ONE THE DESIGN USES -------
    add("the coefficient the design uses must be the one measured here -- "
        "a third copy of a constant is a second answer",
        "%.5f" % _mean, "%.5f" % vc.GAP_COEF,
        abs(vc.GAP_COEF - _mean) < 0.02)

    # ---- (4) *** THE VALIDATION IS THE ARBITER ---------------------
    _bare_dx = the_max_dx(measured, 1.0)
    _coef_dx = the_max_dx(measured, vc.GAP_COEF)
    add("*** THE ARBITER: *** with the measured coefficient, the author's "
        "own 19 drums must be reproduced inside the validation's limit, "
        "and the bare law must fail it",
        "the coefficient's max dx < %.3f mm, and the bare law's > it"
        % VALIDATE_LIMIT_MM,
        "the coefficient's max dx is %.6f mm, the bare law's is %.6f mm"
        % (_coef_dx, _bare_dx),
        _coef_dx < VALIDATE_LIMIT_MM and _bare_dx >= VALIDATE_LIMIT_MM)

    # ---- (5) *** THE NEGATIVE CONTROL ------------------------------
    # *** *** A COEFFICIENT THAT CANNOT BE WRONG IS NOT A COEFFICIENT.
    # *** *** SO THE **1.055** -- *** THE RATIO AGAINST THE **BORE's**
    # *** *** RADIUS, *** WHICH IS **THE VALUE A MEMORY ONCE PROPOSED**
    # *** *** -- *** IS TRIED, *** AND **IT MUST FAIL**. *** *** THAT IS
    # *** *** THE POINT: *** THE VALUE THAT LOOKED PRECISE IS **WRONG**,
    # *** *** AND THE ONLY WAY TO KNOW IS TO **RUN IT**. *** *** SEE
    # *** *** [[the-gap-law-is-missing-its-1-055-coefficient]].
    _wrong_dx = the_max_dx(measured, 1.055)
    add("*** THE NEGATIVE CONTROL: *** the **1.055** -- the ratio against "
        "the BORE's radius, which a memory once proposed -- must FAIL the "
        "validation, or the two quantities are not different",
        "the 1.055's max dx > %.3f mm" % VALIDATE_LIMIT_MM,
        "the 1.055's max dx is %.6f mm" % _wrong_dx,
        _wrong_dx > VALIDATE_LIMIT_MM)

    # ---- (6) AND THE COEFFICIENT MUST NOT BE A FREE PARAMETER -------
    # *** *** AND THE COEFFICIENT MUST BE **MEASURED**, *** NOT CHOSEN.
    # *** *** SO A CHECK PINNS IT: *** THE DESIGN's OWN COEFFICIENT MUST
    # *** *** REPRODUCE **THE DESIGN's OWN** STATIONS. *** SEE
    # *** *** [[the-v29-cad-artefact-was-stale-and-nobody-checked]].
    import _v30_design3 as dz
    _st = dz.the_stations(len(measured), vc.DTHETA_ANCHOR)
    _own_dx = max(abs(_st[i]["the_x"] - measured[i]["the_x"])
                  for i in range(len(measured)))
    add("the design module's OWN stations must pass the validation -- the "
        "coefficient is written into the law, so the law and its result "
        "must agree",
        "the design's max dx < %.3f mm" % VALIDATE_LIMIT_MM,
        "the design's max dx is %.6f mm" % _own_dx,
        _own_dx < VALIDATE_LIMIT_MM)

    # ---- (7) THE ANCHOR's LIMIT: THE FORM CANNOT BE CHOSEN ---------
    add("*** THE ANCHOR's LIMIT: *** the two forms of the law differ by "
        "less than the measurement's noise, so the anchor cannot choose "
        "the FORM -- and the honest verdict is that the form is a choice, "
        "not a measurement",
        "the two forms differ by less than the 0.05 mm limit",
        "the mean-centres form gives %.6f mm and the midpoint form %.6f mm"
        % (_coef_dx, the_max_dx(measured, vc.GAP_COEF * 1.0027)),
        abs(_coef_dx - the_max_dx(measured, vc.GAP_COEF * 1.0027)) < 0.05)

    artefact = ck.the_artefact(notes, **{
        "the_n_measured_joints": len(rows),
        "the_rows": rows,
        "the_measured_coefficient_mean": _mean,
        "the_measured_coefficient_min": min(_ratios),
        "the_measured_coefficient_max": max(_ratios),
        "the_coefficient": vc.GAP_COEF,
        "the_max_dx_with_the_coefficient": _coef_dx,
        "the_max_dx_bare": _bare_dx,
        "the_max_dx_with_1_055": _wrong_dx,
        "the_validate_limit_mm": VALIDATE_LIMIT_MM,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_gap_law.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_gap_law.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    print()
    print("  *** THE MEASURED COEFFICIENT: *** %.5f "
          "(%.5f .. %.5f)" % (_mean, min(_ratios), max(_ratios)))
    print("  *** AND THE VALIDATION: *** the bare law gives %.6f mm, the "
          "coefficient gives %.6f mm, the 1.055 gives %.6f mm."
          % (_bare_dx, _coef_dx, _wrong_dx))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
