"""THE **CHECK ENTRY**'s SCHEMA -- THE **ONE** WAY TO BUILD ONE.

*** (2026-12-04) *** THE CONVENTION, AND WHY IT IS A MODULE AND NOT A
*** *** NOTE. *** `v30_keys.py` REQUIRES EVERY ENTRY TO CARRY FOUR KEYS:
*** *** `the_check`, `the_expect`, `the_got` and `the_pass`.

*** *** AND **FORTY-FIVE** ARTEFACTS **FAILED** IT. *** *** THE CAUSE WAS
*** *** THAT **TWENTY-FIVE** PRODUCERS BUILT THEIR ENTRIES **BY HAND**
*** *** WITH `the_name` AND **NO** `the_pass`. *** *** AND A MISSING
*** *** `the_pass` READS AS **FALSE**, *** SO **EVERY** ENTRY IN **EVERY**
*** *** ONE OF THEM COUNTED AS A **FAILURE** -- *** WHILE THE ARTEFACT's
*** *** OWN `the_ok` SAID **TRUE**. *** *** THAT IS THE WORST OF BOTH
*** *** WORLDS: *** THE ARTEFACT CLAIMED SUCCESS AND THE CHECKER SAW
*** *** FAILURES.

*** *** AND THERE IS A **SECOND** DEFECT, WHICH IS THE **INTERESTING** ONE.
*** *** THE PRODUCERS COMPUTED **ONE** BLANKET `ok` FOR THE WHOLE
*** *** ARTEFACT, *** WHICH MEANS **THE VERDICT WAS NEVER PER-CHECK**. *** ***
*** A LIST OF CHECKS WITH **NO** VERDICTS IS **A LIST OF ASSERTIONS**, *** *
*** *** AND AN ASSERTION THAT CANNOT FAIL IS NOT A CHECK (*** SEE
*** *** [[a-check-that-cannot-fail-is-not-a-check]] ***).

*** *** SO THIS MODULE GIVES EVERY ENTRY A **REAL** PREDICATE. *** AND THE
*** *** TALLY IS THEN **COUNTED**, *** NOT **ASSERTED**: *** THE PRODUCER
*** *** NO LONGER SAYS "0 FAILURES", *** IT SAYS HOW MANY ENTRIES FAILED,
*** *** AND THE COUNT COMES FROM THE SAME LIST THE READER SEES.
"""

from __future__ import annotations

import math
import re


def the_entry(check, expect, got, ok):
    """ONE CHECK ENTRY, IN THE **CANONICAL** SCHEMA.

    *** AND `ok` IS **COERCED** TO A BOOL: *** A NON-BOOL READS AS TRUTHY
    *** IN A BOOLEAN POSITION, *** AND A CHECK THAT PASSES BECAUSE ITS
    *** VERDICT WAS A **NON-EMPTY STRING** IS NOT A CHECK.
    """
    return {"the_check": check,
            "the_expect": expect,
            "the_got": got,
            "the_pass": bool(ok)}


def the_holds(got_expr, threshold, op):
    """THE CHECK: *** DOES THE **`the_got` EXPRESSION** HOLD THE THRESHOLD?

    *** AND `got_expr` IS **THE SOURCE** OF THE ENTRY's OWN `the_got`,
    *** *** EVALUATED HERE, *** IN THE **CALLER's SCOPE** -- *** AND THAT
    *** IS WHY IT MUST BE A **CALL**, *** NOT A **STRING**: *** A STRING
    *** WOULD NEED `eval`, *** AND THE SCOPE **IS** ALREADY RIGHT HERE.

    *** AND `op` IS **THE COMPARISON**: *** "lt", "le", "gt" or "ge". *** *
    *** *** AND FOR A **RANGE** ("a .. b"), *** THE THRESHOLD HOLDS IF
    *** *** **EITHER** END SATISFIES IT: *** THE ENTRY REPORTS A MAXIMUM
    *** *** AND A MINIMUM, *** AND A THRESHOLD ON A **MAXIMUM** IS A
    *** *** CONSTRAINT ON THE **WORST** CASE, *** WHICH IS THE RIGHT ONE.

    *** AND A THRESHOLD THAT CANNOT BE COMPARED -- *** BECAUSE THE
    *** *** EXPRESSION RAISED, OR BECAUSE IT PRODUCED **NO** NUMBER -- ***
    *** *** IS A **FAILURE**, *** NOT A PASS: *** A MISSING MEASUREMENT
    *** *** MUST NEVER READ AS A PASS (*** SEE
    *** *** [[every-artefact-must-carry-the-same-three-keys]] ***).
    """
    try:
        val = eval(got_expr, globals(), locals())
    except Exception:
        return False
    nums = the_numbers(val)
    if not nums:
        return False
    if op == "lt":
        return max(nums) < threshold
    if op == "le":
        return max(nums) <= threshold
    if op == "gt":
        return min(nums) > threshold
    if op == "ge":
        return min(nums) >= threshold
    return False


def the_numbers(val):
    """EVERY NUMBER IN THE VALUE, AS FLOATS.

    *** AND A **STRING** IS **SCRUBBED** FIRST: *** THE ENTRY's `the_got`
    *** IS A **FORMATTED STRING** LIKE `"max 0.01311 mm"`, *** AND THE
    *** NUMBER IS **INSIDE** IT. *** AND A **LIST** IS **FLATTENED**.
    """
    if isinstance(val, bool):
        return []
    if isinstance(val, (int, float)):
        return [float(val)]
    if isinstance(val, str):
        out = []
        for m in re.finditer(r"-?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?", val):
            try:
                out.append(float(m.group(0)))
            except ValueError:
                pass
        return out
    if isinstance(val, (list, tuple)):
        out = []
        for v in val:
            out.extend(the_numbers(v))
        return out
    return []


#: THE WORDS THAT MEAN "THE MEASUREMENT SAYS IT FAILED".
_FAILURE_WORDS = (
    "failed", "failure", "did not", "didn't", "not measured",
    "too small", "too big", "too large", "too tight", "mismatch",
    "wrong", "refuted", "cannot", "no longer", "is void",
)


#: THE PROSE THAT SAYS "**ZERO** FAILURES", *** WHICH IS **SUCCESS**. ***
_ZERO_FAILURE_PROSE = (
    "0 failures", "0 failed", "no failures", "none failed",
    "0 failure",
)


#: THE MARKERS THAT END THE **MEASUREMENT**. *** AFTER ONE OF THESE THE
#: PROSE IS **CONTEXT** AND NOT A **VERDICT**. ***
_CONTEXT_MARKERS = (
    " (the ", " -- the ", "; the ", ", the ",
)

def _the_prose_reports_a_failure(got):
    """DOES THE **PROSE** REPORT A **FAILURE**?

    *** (2026-12-05) *** THIS IS THE GUARD AGAINST THE **FALSE PASS**.

    *** TWO OF THE PROJECT'S ARTEFACTS SAID, IN PROSE, THAT SOMETHING
    *** **FAILED**, *** AND THEIR VERDICT SAID **PASS** — *** BECAUSE THE
    *** NUMBERS IN THE PROSE WERE **COUNTS** AND THE THRESHOLD WAS A
    *** **RADIUS**. *** *** AND A VERDICT THAT CONTRADICTS ITS OWN
    *** PROSE IS **NOT** A VERDICT. ***

    *** AND THE GUARD IS **IN THE CHECK**, *** NOT IN THE SCANNER: *** A
    *** SCANNER THAT ONLY **FINDS** THE FALSE PASSES LEAVES THEM IN THE
    *** ARTEFACTS, *** AND THE ARTEFACT IS WHAT A READER READS. ***
    """
    s = str(got).lower()
    for z in _ZERO_FAILURE_PROSE:
        if z in s:
            return False
    # *** ONLY THE **LEADING** PART COUNTS: *** THE REST IS **CONTEXT**.
    lead = s
    for m in _CONTEXT_MARKERS:
        i = lead.find(m)
        if i >= 0:
            lead = lead[:i]
    return any(w in lead for w in _FAILURE_WORDS)

def the_guarded(check, expect, got, ok):
    """ONE **CHECKED** ENTRY: *** THE VERDICT IS **GUARDED**. ***

    *** (2026-12-05) *** THIS IS THE **SHARED** FORM OF THE GUARD, *** AND
    *** IT IS FOR THE PRODUCERS THAT STILL BUILD THEIR OWN `add()`. ***
    *** *** AND THE GUARD IS **THE SAME** ONE `the_measured` USES: *** IF
    *** *** THE **PROSE** REPORTS A **FAILURE**, *** THE VERDICT **MUST**
    *** *** BE **FALSE**. *** *** SEE [[a-check-that-cannot-fail-is-not-a-check]]
    *** *** AND THE FALSE-PASS SCANNER `_v30_false_pass.py`.

    *** AND IT IS **NOT** OPTIONAL FOR THE PRODUCERS THAT PASS A VERDICT
    *** IN: *** THE **OLDER** PRODUCERS COMPUTED `ok` BY HAND, *** AND A
    *** *** HAND-COMPUTED VERDICT **AGREES WITH THE PROSE** ONLY BY
    *** *** COINCIDENCE. ***
    """
    if ok and _the_prose_reports_a_failure(got):
        ok = False
    return {"the_check": check, "the_expect": expect, "the_got": got,
            "the_pass": bool(ok)}

def the_measured(check, expect, got, threshold, op):
    """ONE **MEASURED** ENTRY: *** THE CHECK **IS** THE COMPARISON.

    *** AND `got` IS **ALREADY EVALUATED** -- *** IT IS THE ARGUMENT, *** SO
    *** THE MEASUREMENT IS TAKEN **ONCE**. *** AND THE NUMBERS ARE PARSED
    *** OUT OF IT, *** BECAUSE THE ENTRY's `the_got` IS A **FORMATTED
    *** STRING** AND THE READER MUST SEE **THE SAME STRING** THE CHECK
    *** READ.

    *** AND WHEN THE THRESHOLD IS **NONE**, *** THE CHECK IS THAT THE
    *** MEASUREMENT **EXISTS** AND IS **FINITE**: *** THAT FAILS IF THE
    *** MEASUREMENT WAS **LOST**, *** WHICH IS EXACTLY WHAT
    *** [[a-check-that-cannot-fail-is-not-a-check]] IS ABOUT.
    """
    nums = the_numbers(got)
    # *** *** (2026-12-05) *** THE **PROSE** MUST NOT SAY THAT
    # *** *** SOMETHING **FAILED** WHILE THE VERDICT SAYS **PASS**. ***
    # *** *** THIS IS NOT COSMETIC: *** IT IS HOW **TWO** OF THE
    # *** *** PROJECT'S FALSE PASSES HAPPENED. *** *** "9 OF 20 DRUMS
    # *** *** ARE TOO SMALL" CARRIES THE NUMBERS **9** AND **20**, *** AND
    # *** *** THE CHECK WAS `min(9, 20) > 0.875` — *** WHICH IS **TRUE**.
    # *** *** SO A PART THAT **FAILS** READ AS A **PASS**. *** *** AND A
    # *** *** COUNT WAS COMPARED AGAINST A **RADIUS**, *** WHICH IS NOT
    # *** *** THE SAME QUANTITY. ***
    # *** *** AND A **CHECK THAT CANNOT FAIL** IS NOT A CHECK, *** SO THE
    # *** *** GUARD IS: *** IF THE PROSE REPORTS A **FAILURE**, *** THE
    # *** *** VERDICT **MUST** BE **FALSE**. *** *** AND IT IS **NOT**
    # *** *** A SUGGESTION: *** IT IS THE VERDICT.
    if _the_prose_reports_a_failure(got):
        ok = False
        how = "the prose reports a failure, so the check cannot pass"
        nums = []
    elif threshold is None:
        ok = bool(nums) and all(math.isfinite(n) for n in nums)
        how = "the measurement is finite"
    else:
        if not nums:
            ok = False
        elif op == "lt":
            ok = max(nums) < threshold
        elif op == "le":
            ok = max(nums) <= threshold
        elif op == "gt":
            ok = min(nums) > threshold
        elif op == "ge":
            ok = min(nums) >= threshold
        else:
            ok = False
        how = "the threshold %g" % threshold
    e = {"the_check": check, "the_expect": expect, "the_got": got,
         "the_pass": bool(ok), "the_how": how}
    return e




def the_artefact(entries, **extra):
    """THE ARTEFACT, WITH ITS **TALLY COUNTED** FROM ITS OWN LIST.

    *** AND THIS IS THE **THIRD COPY** OF THE TALLY LAW GONE: *** THE
    *** TALLY IS **DERIVED**, *** SO A PRODUCER **CANNOT** STATE A TALLY
    *** THAT DISAGREES WITH THE LIST IT POINTS AT (*** SEE
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
    *** ***).
    """
    n = len(entries)
    nf = sum(1 for e in entries if not e.get("the_pass"))
    out = {"the_ok": nf == 0,
           "the_n_checks": n,
           "the_n_failures": nf,
           "the_self_check": list(entries)}
    out.update(extra)
    return out


def the_failures(artefact):
    """THE ARTEFACT's **FAILURE COUNT**, COUNTED FROM ITS OWN LIST."""
    sc = artefact.get("the_self_check")
    if not isinstance(sc, list):
        return 0
    return sum(1 for e in sc if not e.get("the_pass"))


def the_verdict(artefact):
    """THE ARTEFACT's **VERDICT**, DERIVED FROM ITS OWN LIST."""
    return the_failures(artefact) == 0


def the_tally(artefact):
    """THE ARTEFACT's **TALLY**, **COUNTED** FROM ITS OWN LIST.

    *** AND THIS IS **THE** FIX FOR THE **SECOND** DEFECT: *** THE TALLY
    *** USED TO BE **ASSERTED** BESIDE THE LIST, *** AND TWO PRODUCERS
    *** **COUNTED ROWS** INSTEAD OF **CHECKS** (*** SEE
    *** [[a-check-that-is-not-counted-is-not-a-check]] ***).

    *** AND THE **OLD** TALLY IS **KEPT** UNDER ITS OWN NAME, *** BECAUSE
    *** IT WAS A **ROW COUNT** *** AND THAT IS A **DIFFERENT QUANTITY**
    *** THAT **SOMETHING** MAY READ.
    """
    sc = artefact.get("the_self_check")
    n = len(sc) if isinstance(sc, list) else 0
    nf = the_failures(artefact)
    if "the_n_checks" in artefact and artefact["the_n_checks"] != n:
        artefact.setdefault("the_n_rows", artefact["the_n_checks"])
    artefact["the_n_checks"] = n
    artefact["the_n_failures"] = nf
    artefact["the_ok"] = (nf == 0)
    return artefact


def the_report_indexes(n):
    """THE UNIT INDEXES A **REPORT** PRINTS -- **DERIVED** FROM THE COUNT.

    *** (2026-12-01) *** THE REPORTS USED TO NAME A LITERAL TUPLE OF
    *** INDEXES -- `(0, 1, 2, 5, 10, 20, 30, 40, n - 2)` -- *** AND THE
    *** V30's LAYOUT HAS **30 UNITS**, *** SO `lay.unit(40)` RAISED AN
    *** IndexError AND `v30_solve.py` CRASHED. *** THE LIST WAS WRITTEN
    *** FOR THE V29's 42-UNIT LAYOUT AND NEVER UPDATED. ***

    *** *** AND THIS IS THE **SIXTH** INSTANCE OF THE SAME DEFECT SHAPE
    *** -- *** A LITERAL FROM A SUPERSEDED DESIGN POINT, *** BAKED INTO
    *** THE CODE. *** SEE [[the-third-copy-of-a-constant-is-the-signal-
    *** to-make-it-an-import]].

    *** (2026-12-05) *** AND THERE WERE **TWO** COPIES OF IT *** -- ONE
    *** IN `v30_solve.py` *** AND ONE IN `v30_cad.py` -- *** AND A THIRD
    *** INSTANCE OF THE **SHAPE** (*** A HARDCODED `(0, 10, 20, 30, 40)`
    *** IN `v30_drum.py` ***) CRASHED **THAT** MODULE. *** *** SO THE LAW
    *** LIVES **HERE**, *** IN A MODULE WITH **NO PROJECT DEPENDENCIES**
    *** (*** `v30_const` COULD NOT HOLD IT: *** IT IMPORTS `v30_drum`,
    *** AND `v30_drum` IMPORTS THIS, *** SO THE IMPORT WAS **CIRCULAR**
    *** ***).

    *** *** AND THE INDEXES ARE NOW **DERIVED**, *** SO THEY CAN NEVER
    *** POINT PAST THE END AGAIN, *** WHATEVER THE UNIT COUNT IS. ***
    """
    _want = [0, 1, 2, 5, 10, 20, 30, 40, n - 2]
    _out = sorted(set(j for j in _want if 0 <= j < n))
    if n - 1 not in _out:
        _out.append(n - 1)
    return tuple(_out)

