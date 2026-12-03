"""FIX THE **LIST BRACKETS** AND **COMMAS** THE SCHEMA PATCH DROPPED.

*** (2026-12-04) *** THE PATCH REPLACED THE ENTRY LIST WITH **CALLS** TO
*** *** `ck.the_entry(...)`, *** BUT IT **DROPPED THE LIST's OWN
*** *** BRACKETS** AND THE **COMMAS** BETWEEN THE CALLS.

*** *** AND THE BROKEN FORM IS **MECHANICAL**: *** THE LIST's OPEN BRACKET
*** *** IS **THERE** (*** IT WAS NEVER REMOVED ***), *** AND WHAT IS
*** *** MISSING IS THE **COMMA** BEFORE EACH CALL AND THE **CLOSING**
*** *** BRACKET AFTER THE LAST ONE. *** *** AND THE TELL IS **THE PARSER**:
*** *** `SyntaxError: ':' expected after dictionary key` -- *** WHICH IS
*** *** WHAT YOU GET WHEN **TWO** `key: value` PAIRS **FOLLOW** ONE ANOTHER
*** *** **WITHOUT A COMMA**, *** AND THAT IS EXACTLY WHAT TWO
*** *** `ck.the_entry(...)` CALLS **BACK TO BACK** LOOK LIKE.

*** *** AND THIS MODULE DOES **NOT** PARSE THE PYTHON: *** IT WALKS THE
*** *** BRACKETS, *** BECAUSE A REGEX OVER THE ENTRY BLOCK IS FRAGILE AND
*** *** A BRACKET WALK IS **NOT**: *** THE ENTRY BLOCK IS **BALANCED** BY
*** *** CONSTRUCTION, *** SO THE **DEPTH** TELLS US WHERE EACH CALL ENDS.

*** *** AND IT IS **IDEMPOTENT**: *** A FILE THAT IS ALREADY FIXED IS
*** *** **LEFT ALONE**, *** AND IT SAYS SO.
"""

import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

CALL = "ck.the_entry("


def the_call_end(s, k):
    """THE INDEX **JUST AFTER** THE `ck.the_entry(...)` CALL AT `k`."""
    d = 0
    m = k + len("ck.the_entry")
    while m < len(s):
        if s[m] == "(":
            d += 1
        elif s[m] == ")":
            d -= 1
            if d == 0:
                return m + 1
        m += 1
    return None


def the_fix_one(path):
    """THE PRODUCER, WITH ITS LIST BRACKETS AND COMMAS RESTORED."""
    s = io.open(path, encoding="utf-8", newline="").read()
    key = '"the_self_check":'
    i = s.find(key)
    if i < 0:
        return None
    j = s.find(CALL, i)
    if j < 0:
        return None
    # *** THE **LAST** CALL's END. ***
    last = s.rfind(CALL, j)
    end = the_call_end(s, last)
    if end is None:
        return "the entry block's brackets do not balance"
    # *** IS IT ALREADY FIXED? *** THE FORM IS
    # *** `"the_self_check": [ck.the_entry(...), ck.the_entry(...)],`
    # *** SO: *** A `[` **IMMEDIATELY** BEFORE THE FIRST CALL, *** AND A
    # *** `]` **IMMEDIATELY** AFTER THE LAST ONE.
    before = s[:j].rstrip()
    after = s[end:].lstrip()
    if before.endswith("[") and after.startswith("]"):
        return "already canonical"
    # *** THE **HEAD**: *** UP TO AND INCLUDING THE KEY. ***
    ki = s.rindex(key, 0, i + len(key))
    head = s[:ki] + key + " ["
    # *** THE **BLOCK**: *** THE CALLS, **COMMA-SEPARATED**. ***
    out = []
    pos = j
    while True:
        k = s.find(CALL, pos)
        if k < 0:
            break
        out.append(s[pos:k])
        e = the_call_end(s, k)
        out.append(s[k:e])
        pos = e
    block = ",".join(out)
    s = head + block + "]" + s[end:]
    io.open(path, "w", encoding="utf-8", newline="").write(s)
    return "%d call(s)" % block.count(CALL)


def main():
    print("=== THE LIST BRACKETS, RESTORED ===")
    print()
    n = 0
    for p in sorted(HERE.glob("_v30_*.py")) + sorted(HERE.glob("v29_*.py")):
        r = the_fix_one(p)
        if r:
            print("  %-34s %s" % (p.name, r))
            n += 1
    print()
    print("  %d producer(s) fixed" % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
