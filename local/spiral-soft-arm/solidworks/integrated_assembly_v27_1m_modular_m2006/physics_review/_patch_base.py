"""PATCH: THE BASE's DIAMETER MUST REACH THE LAYOUT FROM THE DESIGN POINT.

*** (2026-12-03) *** "v30_const" NOW CARRIES THE BASE's DIAMETER, *** as
*** *** part of the design point, *** but "v30_layout" STILL READS
*** *** "v29_arm.BASE_DIA_MM" AS ITS DEFAULT. *** *** AND A CONSTANT THAT
*** *** IS WRITTEN BUT NOT READ IS NOT A CONSTANT -- *** IT IS A NOTE.
*** *** THIS IS THE SAME CLASS OF DEFECT AS THE ONE THE MEMORY RECORDS:
*** *** "A FLOOR THAT OVERRIDES THE CONTRACT" AND "A THIRD COPY OF A
*** *** CONSTANT IS THE SIGNAL TO MAKE IT AN IMPORT". *** *** SEE
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** AND THE STAMP MUST CARRY IT TOO, *** because the cache is keyed on
*** *** the stamp and the base changes the layout: *** the root drum's
*** *** length, the taper, and therefore every drum. *** A CACHE THAT
*** *** IGNORES A GLOBAL IS BLIND. *** See [[a-cache-is-blind-to-a-global]].
"""

import io

p = 'v30_layout.py'
raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

OLD = ("    _base_dia = (v29_arm.BASE_DIA_MM if base_dia_mm is None"
       + nl +
       "                 else float(base_dia_mm))")

NEW = (
    "    # *** (2026-12-03) *** THE BASE's DIAMETER COMES FROM THE DESIGN"
    + nl +
    "    # *** POINT, *** NOT FROM THE MODULE GLOBAL. *** IT USED TO COME"
    + nl +
    "    # *** FROM \"v29_arm.BASE_DIA_MM\", *** WHICH IS THE V29's 120 mm,"
    + nl +
    "    # *** AND \"v30_const.BASE_DIA_MM\" WAS WRITTEN BUT NEVER READ --"
    + nl +
    "    # *** *** A CONSTANT THAT IS WRITTEN BUT NOT READ IS A NOTE. ***"
    + nl +
    "    # *** THE BASE IS A LEVER AND A FLOOR: *** IT SETS THE TAPER,"
    + nl +
    "    # *** THE TAPER SETS THE ROOT DRUM's LENGTH, *** AND AN ARM CANNOT"
    + nl +
    "    # *** BE SHORTER THAN ITS OWN ROOT. *** SEE"
    + nl +
    "    # *** [[the-root-diameter-was-a-global-and-a-lever]]."
    + nl +
    "    _base_dia = (vconst.BASE_DIA_MM if base_dia_mm is None"
    + nl +
    "                 else float(base_dia_mm))")

assert raw.count(OLD) == 1, raw.count(OLD)
raw = raw.replace(OLD, NEW)

io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the base's source")
