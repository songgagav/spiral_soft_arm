"""PATCH: THE CACHE's VERSION AND THE CONSTANTS' SELF-CHECK.

*** (2026-12-03) *** THE DESIGN POINT MOVED, *** so THE CACHE's VERSION
*** *** MUST MOVE WITH IT: *** a cache written by the old design holds a
*** *** layout of a different arm, and it would be accepted as the
*** *** design's. *** *** SEE [[a-stale-cache-hides-the-fix-it-was-built-by]].
***
*** AND THE CONSTANTS' SELF-CHECK HARDCODES THE OLD DESIGN POINT IN
*** *** FOUR PLACES, *** INCLUDING ITS OWN NEGATIVE CONTROL -- WHICH
*** *** COMPARES THE DESIGN AGAINST THE V29's 42 / 1000 / 5.0. *** THE
*** *** NEW DESIGN POINT IS 30 / 1800 / 16.0 / 105, *** WHICH STILL
*** *** DIFFERS FROM THE V29's IN EVERY FIELD, *** so the control still
*** *** fires -- but IT MUST BE WRITTEN AGAINST THE NEW NUMBERS. *** *** A
*** *** SELF-CHECK THAT ASSERTS A SUPERSEDED CONSTANT IS A CHECK THAT
*** *** CANNOT FAIL. *** *** SEE [[a-check-that-cannot-fail-is-not-a-check]].
"""

import io

# ---- THE CACHE's VERSION ----
p = 'v30_layout.py'
raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'
OLD = 'THE_CACHE_VERSION = "2026-12-03-the-joint-bore-asked-by-its-own-name"'
NEW = ('THE_CACHE_VERSION = '
       '"2026-12-03-the-design-point-moved-to-30-units-1800mm"')
assert raw.count(OLD) == 1, raw.count(OLD)
raw = raw.replace(OLD, NEW)
io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the cache's version")

# ---- THE CONSTANTS' SELF-CHECK ----
p = 'v30_const.py'
raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

REPLACEMENTS = [
    # ---- THE UNIT COUNT's CHECK ----
    (
        '    add("the unit count must be the design point (52) -- it is a "',
        '    add("the unit count must be the design point (30) -- it is a "',
    ),
    (
        '        "52", "%d" % N_UNITS, N_UNITS == 52)',
        '        "30", "%d" % N_UNITS, N_UNITS == 30)',
    ),
    # ---- THE LENGTH's CHECK ----
    (
        '    add("the arm\'s MATERIAL LENGTH must be the design point (2600 mm) -- "',
        '    add("the arm\'s MATERIAL LENGTH must be the design point (1800 mm) -- "',
    ),
    (
        '        "2600.0 mm", "%.1f mm" % ARM_LENGTH_MM,\n'
        '        abs(ARM_LENGTH_MM - 2600.0) < 1e-9)',
        '        "1800.0 mm", "%.1f mm" % ARM_LENGTH_MM,\n'
        '        abs(ARM_LENGTH_MM - 1800.0) < 1e-9)',
    ),
    # ---- THE TIP's CHECK ----
    (
        '    add("the tip\'s DIAMETER must be the design point (8.8 mm) -- it was "',
        '    add("the tip\'s DIAMETER must be the design point (16.0 mm) -- it was "',
    ),
    (
        '        "8.8 mm", "%.1f mm" % TIP_DIA_MM, abs(TIP_DIA_MM - 8.8) < 1e-9)',
        '        "16.0 mm", "%.1f mm" % TIP_DIA_MM, abs(TIP_DIA_MM - 16.0) < 1e-9)',
    ),
]

for old, new in REPLACEMENTS:
    o = old.replace("\n", nl)
    n = new.replace("\n", nl)
    if raw.count(o) != 1:
        print("SKIP (count %d): %s" % (raw.count(o), old[:60]))
        continue
    raw = raw.replace(o, n)
    print("PATCHED: %s" % old[:60])

# ---- AND THE NEGATIVE CONTROL: IT MUST COMPARE AGAINST THE NEW POINT ----
OLD_NC = (
    '        "the design point differs from the V29\'s in every field",'
    + nl +
    '        "n %d, the len %.0f mm, the tip %.1f mm (the V29: 42, 1000, 5.0)"'
    + nl +
    '        % (N_UNITS, ARM_LENGTH_MM, TIP_DIA_MM),'
    + nl +
    '        N_UNITS != 42 and abs(ARM_LENGTH_MM - 1000.0) > 1.0'
    + nl +
    '        and abs(TIP_DIA_MM - 5.0) > 0.1)')

NEW_NC = (
    '        "the design point differs from the V29\'s in every field",'
    + nl +
    '        "n %d, the len %.0f mm, the tip %.1f mm, the base %.0f mm'
    + nl +
    '        (the V29: 42, 1000, 5.0, 120)"'
    + nl +
    '        % (N_UNITS, ARM_LENGTH_MM, TIP_DIA_MM, BASE_DIA_MM),'
    + nl +
    '        N_UNITS != 42 and abs(ARM_LENGTH_MM - 1000.0) > 1.0'
    + nl +
    '        and abs(TIP_DIA_MM - 5.0) > 0.1'
    + nl +
    '        and abs(BASE_DIA_MM - 120.0) > 1.0)')

if raw.count(OLD_NC) == 1:
    raw = raw.replace(OLD_NC, NEW_NC)
    print("PATCHED the negative control")
else:
    print("SKIP the negative control (count %d)" % raw.count(OLD_NC))

io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("DONE")
