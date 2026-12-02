"""PATCH THE FLOOR PROBE: A MINIMUM THAT STARTS AT ZERO NEVER MOVES.

*** (2026-12-03) *** THE FLOOR PROBE REPORTED THE BALANCE AS 0.0000 FOR
*** *** EVERY LAYOUT, *** AND THE MEASUREMENT SHOWED THE TRUTH IS
*** *** 1.5874 TO 1.6645. *** *** THE CAUSE IS THE MINIMUM's INITIAL
*** *** VALUE: *** IT STARTED AT ZERO AND ONLY MOVED DOWN, *** so it
*** *** NEVER MOVED AT ALL. *** *** AND A ZERO READS AS "NO DESIGN",
*** *** WHICH IS A DIFFERENT CLAIM FROM "A BAD DESIGN" -- *** so the
*** *** probe was answering a question it never asked. *** *** THE
*** *** VALUE MUST START ABOVE EVERY VALUE. *** *** SEE
*** *** [[a-check-that-is-not-counted-is-not-a-check]] AND
*** *** [[a-tally-that-shrinks-when-you-break-something-is-a-broken-tally]].
"""

import io

p = '_floor.py'
raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

OLD = ("    worst_bal = 0.0" + nl +
       "    for jd in joints:")

NEW = (
    "    # *** (2026-12-03) *** THE WORST MUST START ABOVE EVERY VALUE,"
    + nl +
    "    # *** *** NOT AT ZERO. *** A MINIMUM THAT STARTS AT ZERO AND"
    + nl +
    "    # *** *** ONLY GOES DOWN *** NEVER MOVES, *** so IT REPORTS"
    + nl +
    "    # *** *** 0.0000 FOR EVERY LAYOUT -- *** AND A ZERO READS AS"
    + nl +
    "    # *** *** NO DESIGN, WHICH IS A DIFFERENT CLAIM FROM A BAD"
    + nl +
    "    # *** *** DESIGN. *** THE VALUE WAS MEASURED AT 1.5874-1.6645."
    + nl +
    "    worst_bal = float('inf')" + nl +
    "    for jd in joints:")

assert raw.count(OLD) == 1, raw.count(OLD)
raw = raw.replace(OLD, NEW)

OLD2 = ("        b = res[\"the_balanced\"]" + nl +
        "        if b < worst_bal:" + nl +
        "            worst_bal = b")

NEW2 = ("        b = res[\"the_balanced\"]" + nl +
        "        if b < worst_bal:" + nl +
        "            worst_bal = b" + nl +
        "    if worst_bal == float('inf'):" + nl +
        "        worst_bal = 0.0")

assert raw.count(OLD2) == 1, raw.count(OLD2)
raw = raw.replace(OLD2, NEW2)

io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the balance's minimum")
