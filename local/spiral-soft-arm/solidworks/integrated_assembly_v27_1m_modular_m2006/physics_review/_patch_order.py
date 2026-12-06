"""PATCH THE PROBES: THE GENERATOR MUST BE ITERATED, NOT LISTED.

*** (2026-12-03) *** THE FIRST PATCH REPLACED THE MAP WITH A LIST
*** *** COMPREHENSION OVER THE COMPLETION: ***
***     for r in [f.result() for f in as_completed(...)]:  ***
*** *** AND THAT IS THE SAME DEFECT *** -- the list comprehension
*** *** CONSUMES THE WHOLE GENERATOR BEFORE THE FOR BODY RUNS ONCE. *** So
*** *** it printed NOTHING until every job was done. *** THE ORDER WAS
*** *** FIXED AND THE LATENCY WAS NOT. *** *** THE CORRECT FORM ITERATES
*** *** THE COMPLETION DIRECTLY: ***
***     for f in as_completed(...):  r = f.result()  ***
*** *** so EVERY RESULT IS PRINTED AS IT ARRIVES. *** *** SEE
*** *** [[the-exit-code-not-the-log]] AND
*** *** [[a-check-that-is-not-counted-is-not-a-check]].
"""

import io

OLD = (
    "    with ProcessPoolExecutor(max_workers=14) as ex:\n"
    "        for r in [f.result() for f in\n"
    "                  as_completed([ex.submit(the_one, j)\n"
    "                               for j in jobs])]:\n")

NEW = (
    "    # *** (2026-12-03) *** THE COMPLETION MUST BE ITERATED\n"
    "    # *** DIRECTLY, *** not collected into a list first -- a list\n"
    "    # *** comprehension consumes the whole generator before the\n"
    "    # *** body runs once, so it prints NOTHING until every job is\n"
    "    # *** done. *** THE ORDER WAS FIXED AND THE LATENCY WAS NOT. ***\n"
    "    with ProcessPoolExecutor(max_workers=14) as ex:\n"
    "        for f in as_completed([ex.submit(the_one, j)\n"
    "                                for j in jobs]):\n"
    "            r = f.result()\n")

for p in ('_probe2.py', '_probe3.py', '_probe4.py'):
    raw = io.open(p, 'r', encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in raw else '\n'
    old = OLD.replace("\n", nl)
    new = NEW.replace("\n", nl)
    if raw.count(old) != 1:
        print("SKIP", p, raw.count(old))
        continue
    raw = raw.replace(old, new)
    io.open(p, 'w', encoding='utf-8', newline='').write(raw)
    print("PATCHED", p)
