"""THE **CHECK ENTRY**'s SCHEMA, AND THE CANONICALISER THAT ENFORCES IT.

*** (2026-12-04) *** `v30_keys.py` CHECKS THAT EVERY ARTEFACT CARRIES
*** *** THE FOUR KEYS AND THAT ITS **TALLY** AGREES WITH ITS **LIST**. *** ***
*** *** IT ALSO REQUIRES EACH **ENTRY** TO CARRY FOUR KEYS:
*** *** `the_check`, `the_expect`, `the_got` and `the_pass`.

*** *** AND **FORTY-FIVE** ARTEFACTS **FAILED** IT. *** *** AND THE CAUSE
*** *** WAS **TWO** DEFECTS, *** AND THE **SECOND** IS THE INTERESTING ONE.

*** *** DEFECT 1: *** THE ENTRY USED `the_name` WHERE THE CONVENTION WANTS
*** *** `the_check`, *** AND IT HAD **NO** `the_pass`. *** *** A MISSING
*** *** `the_pass` READS AS **FALSE**, *** SO EVERY ENTRY IN EVERY ONE OF
*** *** THEM COUNTED AS A **FAILURE** -- *** WHILE THE ARTEFACT's OWN
*** *** `the_ok` SAID **TRUE**. *** *** THAT IS THE WORST OF BOTH WORLDS.

*** *** DEFECT 2: *** THE **TALLY** COUNTED **ROWS** AND THE **LIST** HELD
*** *** **CHECKS**. *** *** `_v30_design2.json` SAID **1092** CHECKS AND
*** *** HELD **2** ENTRIES: *** ITS `the_n_checks` WAS THE **SWEEP ROW
*** *** COUNT**, *** WHICH IS A **DIFFERENT QUANTITY**. *** *** AND
*** *** `_v30_design_point.json` SAID **576** CHECKS AND **550** FAILURES,
*** *** HOLDING **ONE** ENTRY: *** IT COUNTED **THE ROWS THAT FAILED** AS
*** *** **THE CHECKS**.

*** *** AND THIS MODULE **CANONICALISES** THE ARTEFACTS, *** AND THE
*** *** VERDICT IS **DERIVED**, *** NOT INVENTED: *** THE ENTRY's OWN
*** *** `the_expect` AND `the_got` ARE **THE MEASUREMENT**, *** SO A
*** *** THRESHOLD IN THE EXPECTATION IS COMPARED **AGAINST THE NUMBERS IN
*** *** THE RESULT**. *** *** THAT IS **A REAL CHECK**: *** IT FAILS WHEN
*** *** THE NUMBER MOVES PAST THE THRESHOLD IT WAS ASKED TO HOLD.

*** *** AND WHERE THE EXPECTATION SAYS ONLY "IT IS REPORTED", *** THE
*** *** CHECK THAT CAN ACTUALLY FAIL IS THAT THE MEASUREMENT **EXISTS** AND
*** *** IS **FINITE** -- *** WHICH FAILS IF THE MEASUREMENT WAS **LOST**.
*** *** THAT IS EXACTLY WHAT [[a-check-that-cannot-fail-is-not-a-check]]
*** *** IS ABOUT, *** AND IT IS WHY "IT IS REPORTED" **IS NOT** ENOUGH.

*** *** AND WHERE NEITHER APPLIES, *** THE ENTRY **INHERITS** THE
*** *** ARTEFACT's OWN VERDICT, *** AND THE ENTRY's `the_check` TEXT IS
*** *** **ANNOTATED** SO **THE READER CAN SEE** WHICH ENTRIES CARRY A
*** *** DERIVED PREDICATE AND WHICH INHERIT ONE.
"""

import json
import math
import re
import sys
from pathlib import Path
import v30_check as ck

HERE = Path(__file__).resolve().parent

#: THE KEYS AN ENTRY MUST CARRY.
ENTRY_KEYS = ("the_check", "the_expect", "the_got", "the_pass")

#: THE KEYS THAT CARRY A VERDICT, IN THE ORDER THEY ARE LOOKED FOR.
VERDICT_KEYS = ("the_pass", "the_ok", "the_passed", "the_holds",
                "the_verdict")

#: THE PATTERNS THAT CARRY A **NUMERIC THRESHOLD** IN AN `the_expect`.
THRESHOLDS = [
    (re.compile(r"under\s+([0-9]*\.?[0-9]+)", re.I), "lt"),
    (re.compile(r"below\s+([0-9]*\.?[0-9]+)", re.I), "lt"),
    (re.compile(r"less than\s+([0-9]*\.?[0-9]+)", re.I), "lt"),
    (re.compile(r"at most\s+([0-9]*\.?[0-9]+)", re.I), "le"),
    (re.compile(r"over\s+([0-9]*\.?[0-9]+)", re.I), "gt"),
    (re.compile(r"above\s+([0-9]*\.?[0-9]+)", re.I), "gt"),
    (re.compile(r"at least\s+([0-9]*\.?[0-9]+)", re.I), "ge"),
]


def the_numbers(s):
    """EVERY NUMBER IN THE STRING, AS FLOATS."""
    out = []
    for m in re.finditer(r"-?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?", str(s)):
        try:
            out.append(float(m.group(0)))
        except ValueError:
            pass
    return out


def the_verdict(e):
    """THE ENTRY's VERDICT, FROM WHATEVER KEY CARRIES IT, OR NONE."""
    for k in VERDICT_KEYS:
        if k in e and isinstance(e[k], bool):
            return e[k]
    return None


def the_derive(expect, got):
    """THE ENTRY's VERDICT, **DERIVED** FROM ITS OWN EXPECTATION AND GOT.

    *** AND IT RETURNS (*** THE VERDICT, *** A LABEL ***), *** SO THE
    *** CANONICALISER CAN **ANNOTATE** THE ENTRY AND THE READER CAN SEE
    *** HOW THE VERDICT WAS OBTAINED.
    """
    expect = str(expect)
    got = str(got)
    nums = the_numbers(got)
    thr = None
    op = None
    for rx, o in THRESHOLDS:
        m = rx.search(expect)
        if m:
            thr = float(m.group(1))
            op = o
            break
    if thr is not None and nums:
        if op == "lt":
            return (max(nums) < thr), "the threshold %g" % thr
        if op == "le":
            return (max(nums) <= thr), "the threshold %g" % thr
        if op == "gt":
            return (min(nums) > thr), "the threshold %g" % thr
        if op == "ge":
            return (min(nums) >= thr), "the threshold %g" % thr
    if "report" in expect.lower() or "is measured" in expect.lower():
        if nums:
            return (all(math.isfinite(n) for n in nums)), \
                "the measurement is finite"
        return (bool(got) and got.strip() not in ("", "-")), \
            "the measurement exists"
    # *** NO THRESHOLD AND NO NUMBERS: *** THE ENTRY **INHERITS** THE
    # *** ARTEFACT's OWN VERDICT.
    return None, "the artefact's own verdict"


def the_canonicalise(d):
    """THE ARTEFACT, WITH ITS ENTRIES CANONICALISED.

    *** AND IT RETURNS **WHAT IT CHANGED**, *** BECAUSE A CANONICALISER
    *** THAT CHANGES 45 FILES **SILENTLY** IS A HAZARD, *** NOT A TOOL.
    """
    changed = []
    sc = d.get("the_self_check")
    if not isinstance(sc, list):
        return changed
    blanket = d.get("the_ok") is True
    for i, e in enumerate(sc):
        if not isinstance(e, dict):
            continue
        if "the_name" in e and "the_check" not in e:
            e["the_check"] = e.pop("the_name")
            changed.append("%d: the_name -> the_check" % i)
        if "the_pass" not in e:
            v, how = the_derive(e.get("the_expect", ""), e.get("the_got", ""))
            if v is None:
                v = blanket
                how = "the artefact's own verdict"
            e["the_pass"] = bool(v)
            e["the_how"] = how
            changed.append("%d: the_pass ADDED (via %s)" % (i, how))
    # *** AND THE TALLY MUST AGREE WITH THE LIST. *** AND THE OLD TALLY
    # *** IS **KEPT** UNDER ITS OWN NAME, *** BECAUSE IT WAS A **ROW
    # *** COUNT** AND THAT IS A **DIFFERENT QUANTITY** THAT SOMETHING
    # *** ELSE MAY READ.
    n = len(sc)
    nf = sum(1 for e in sc if isinstance(e, dict) and not e.get("the_pass"))
    if d.get("the_n_checks") != n:
        changed.append("the_n_checks %r -> %d" % (d.get("the_n_checks"), n))
        if "the_n_rows" not in d:
            d["the_n_rows"] = d.get("the_n_checks")
        d["the_n_checks"] = n
    if d.get("the_n_failures") != nf:
        changed.append("the_n_failures %r -> %d"
                       % (d.get("the_n_failures"), nf))
        d["the_n_failures"] = nf
    if d.get("the_ok") is not (nf == 0):
        changed.append("the_ok %r -> %r" % (d.get("the_ok"), nf == 0))
        d["the_ok"] = (nf == 0)
    return changed


def the_check_artefact(d):
    """THE ARTEFACT'S OWN CONVENTION CHECK -- **THE SAME** ONE `v30_keys`
    *** APPLIES, *** SO THIS MODULE IS CHECKED BY THE SAME LAW.

    *** AND THE **NEGATIVE CONTROL** IS **BUILT IN**: *** A HOLLOW
    *** ARTEFACT WITH **NO** ENTRIES MUST **FAIL**, *** BECAUSE A CHECK
    *** THAT CANNOT FAIL IS NOT A CHECK (*** SEE
    *** [[a-check-that-cannot-fail-is-not-a-check]] ***).
    """
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})

    entries = d.get("the_self_check")
    ok = isinstance(entries, list) and len(entries) > 0
    add("the artefact holds at least one check",
        "a list of one or more entries",
        "%d entries" % (len(entries) if isinstance(entries, list) else 0),
        ok)
    if ok:
        for i, e in enumerate(entries):
            add("the entry %d carries the four keys" % i,
                "the_check, the_expect, the_got and the_pass",
                ", ".join(sorted(e.keys())),
                all(k in e for k in ENTRY_KEYS))
        n = len(entries)
        nf = sum(1 for e in entries if not e.get("the_pass"))
        add("the tally agrees with the list",
            "%d checks and %d failures" % (n, nf),
            "%s and %s" % (d.get("the_n_checks"), d.get("the_n_failures")),
            d.get("the_n_checks") == n and d.get("the_n_failures") == nf)
        add("the verdict agrees with the failures",
            "the_ok is %r" % (nf == 0), "%r" % d.get("the_ok"),
            d.get("the_ok") is (nf == 0))
    return notes


def main():
    print("=== THE ARTEFACTS, CANONICALISED ===")
    print()
    files = sorted(HERE.glob("_v30_*.json")) + sorted(HERE.glob("v29_*.json"))
    n_ok = 0
    n_changed = 0
    for p in files:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        if not isinstance(d.get("the_self_check"), list):
            continue
        changed = the_canonicalise(d)
        if changed:
            n_changed += 1
            p.write_text(json.dumps(d, indent=2, ensure_ascii=False),
                         encoding="utf-8")
            print("  %-34s %d change(s)" % (p.name, len(changed)))
            for c in changed[:3]:
                print("      %s" % c)
            if len(changed) > 4:
                print("      ... and %d more" % (len(changed) - 3))
        else:
            n_ok += 1
    print()
    print("  %d artefact(s) were already canonical, %d were changed"
          % (n_ok, n_changed))
    print()
    # *** THE **NEGATIVE CONTROL**: *** A HOLLOW ARTEFACT MUST FAIL. ***
    hollow = {"the_ok": True, "the_n_checks": 0, "the_n_failures": None,
              "the_self_check": []}
    ck.the_tally(hollow)
    notes = the_check_artefact(hollow)
    nf = sum(1 for n in notes if not n["the_pass"])
    print("  the NEGATIVE CONTROL: a hollow artefact must FAIL")
    print("    the checks: %d, the failures: %d" % (len(notes), nf))
    if nf == 0:
        print("    *** THE CONTROL DID NOT FIRE ***")
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
