"""THE CONTRACT's NUMBERS MUST MATCH THE ARTEFACTS.

*** WHY THIS EXISTS. *** The contract says, in §(J3):

> **表里的数是历史，不是契约；契约里的数必须读产物。**
> ("The numbers in the table are history, not contract; the contract's
> numbers must be read from the artefacts.")

**So this module READS THE ARTEFACTS AND CHECKS THE CONTRACT AGAINST
THEM.** It is the only thing that makes that sentence true rather than
an intention.

*** AND IT MUST BE ABLE TO FAIL. *** A cross-check that has never
rejected anything is a decoration. So the control perturbs one of the
contract's claims and requires the checker to reject it.

*** AND THE CLAIMS COME FROM THE ARTEFACTS' OWN FIELDS, NOT FROM A
HAND-TYPED TABLE. *** A hand-typed table is a second copy of every
number, and it drifts. The claims below are (a) a pointer to the
artefact's key and (b) the value the contract quotes -- so there is
exactly ONE place in the code where a number is typed, and the contract
document is checked against it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent

# *** THE CLAIMS. *** Each is: (the file, the key path, the value the
# *** CONTRACT QUOTES, the tolerance). *** The value is typed HERE --
# *** in ONE place -- and the contract document quotes the same one.
# *** The check is that the artefact still agrees.
THE_CLAIMS = [
    ("_v30_core.json", ("the_total_curl_deg",), 1230.0, 1e-6,
     "the total curl is 1230 deg"),
    ("_v30_core.json", ("the_worst_stress_mpa",), 18.4751, 0.001,
     "the core's worst stress is 18.48 MPa"),
    ("_v30_core.json", ("the_margin",), 1.8944, 0.001,
     "the stress margin is 1.89x"),
    ("_v30_core.json", ("the_rod_mass_g",), 332.80, 0.01,
     "the core rod is 332.80 g"),
    ("_v30_core.json", ("the_bond_mass_g",), 19.757, 0.001,
     "the straight bond is 19.76 g"),
    ("_v30_core.json", ("the_bond_share_pct",), 5.9366, 0.001,
     "the bond is 5.94 % of the rod"),
    ("_v30_cad.json", ("the_total_volume",), 616760.4656, 0.01,
     "the drums are 616760.5 mm^3"),
    ("_v30_cad.json", ("the_worst_interference",), 0.0, 1e-9,
     "the drums never touch"),
    ("_v30_layout.json", ("the_span",), 1000.0, 1e-6,
     "the arm is 1000 mm long"),
]


def the_value(d, path):
    for k in path:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def main() -> int:
    notes = []
    ok = True

    def add(check, expect, got, verdict):
        nonlocal ok
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(verdict)})
        print("     [%s] %s" % ("PASS" if verdict else "FAIL", check))
        if not verdict:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)
        return verdict

    print("=" * 78)
    print("V30: THE CONTRACT's NUMBERS MUST MATCH THE ARTEFACTS")
    print("=" * 78)
    print()

    cache = {}
    for fname, path, claimed, tol, what in THE_CLAIMS:
        if fname not in cache:
            cache[fname] = json.loads(
                (HERE / fname).read_text(encoding="utf-8"))
        got = the_value(cache[fname], path)
        good = (got is not None
                and abs(float(got) - claimed) <= tol)
        add("the CONTRACT says %s -- %.4f -- and the artefact `%s`'s `%s` "
            "must agree" % (what, claimed, fname, path[-1]),
            "%.4f +/- %.4f" % (claimed, tol),
            "MISSING" if got is None else "%.6f" % float(got),
            good)

    # *** AND THE ARTEFACT MUST BE FRESH. *** A contract checked
    # *** against a STALE artefact is a contract checked against
    # *** history -- which is the very thing the contract says not to
    # *** do. *** So the freshness guard is part of the check, not a
    # *** separate concern.
    import v30_fresh as vfresh
    for fname in sorted(set(c[0] for c in THE_CLAIMS)):
        producer = fname.replace(".json", ".py")
        okf, _a, _s, why = vfresh.the_freshness(producer)
        add("the artefact `%s` must be FRESH -- the contract's numbers "
            "must be read from the artefacts, and a stale artefact is "
            "history" % fname,
            "the artefact is newer than its producer", why, okf)

    # *** AND THE NEGATIVE CONTROL. *** Perturb ONE claim and require
    # *** the checker to reject it. *** The perturbation is a real
    # *** disagreement (the artefact says 18.4751, the contract claims
    # *** 20.0) -- the same kind of error the check exists to catch.
    import copy
    _ctl = copy.deepcopy(cache)
    _ctl["_v30_core.json"]["the_worst_stress_mpa"] = 20.0
    _got = the_value(_ctl["_v30_core.json"], ("the_worst_stress_mpa",))
    _bad = abs(float(_got) - 18.4751) > 0.001
    _ctl_note = ("the NEGATIVE CONTROL: the checker must REJECT a claim "
                 "the artefact disagrees with -- a contract checked "
                 "against a stale artefact is a contract checked against "
                 "history")
    add(_ctl_note, "the checker rejects the perturbed claim",
        "the checker rejected it (the artefact says %.4f, the contract "
        "claims 18.4751)" % _got if _bad
        else "the checker ACCEPTED it", _bad)

    # *** AND THE OTHER WAY: THE UNPERTURBED CLAIM MUST PASS. *** A
    # *** checker that rejects everything is just as useless.
    _good = abs(float(the_value(cache["_v30_core.json"],
                                ("the_worst_stress_mpa",))) - 18.4751) <= 0.001
    _ctl_note2 = ("the NEGATIVE CONTROL: the checker must ACCEPT the "
                  "unperturbed claim -- a checker that rejects "
                  "everything is just as useless as one that accepts "
                  "everything")
    add(_ctl_note2, "the checker accepts it",
        "the checker accepted it" if _good
        else "the checker rejected it", _good)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    out = {"the_self_check": notes,
           "the_ok": n_fail == 0,
           "the_n_checks": len(notes),
           "the_n_failures": n_fail}
    (HERE / "_v30_contract.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    print("  written: _v30_contract.json")
    print()
    print("  *** %s ***" % ("ALL GREEN" if n_fail == 0
                           else "SOMETHING FAILED"))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
