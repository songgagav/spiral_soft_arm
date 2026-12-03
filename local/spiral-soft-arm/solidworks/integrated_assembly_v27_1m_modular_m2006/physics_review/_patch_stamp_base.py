"""PATCH: THE BASE's DIAMETER HAS A FOURTH COPY -- IN THE STAMP.

*** (2026-12-03) *** THE DESIGN POINT MOVED THE BASE's DIAMETER INTO
*** *** "v30_const", *** and "v30_layout.the_layout" WAS FIXED TO READ
*** *** IT FROM THERE. *** *** BUT THE STAMP -- "the_design_stamp" -- STILL
*** *** READ "v29_arm.BASE_DIA_MM". *** ***
*** *
*** *** SO THE STAMP SAID 120 mm WHILE THE GEOMETRY USED 105 mm. *** *** AND
*** *** THE STAMP IS THE CACHE's KEY, *** so THE CACHE WAS KEYED ON A
*** *** NUMBER THE LAYOUT NEVER USED. *** *** THAT IS EXACTLY THE DEFECT
*** *** CLASS [[a-cache-is-blind-to-a-global]] AND
*** *** [[the-v29-cad-artefact-was-stale-and-nobody-checked]]: *** THE
*** *** STAMP IS A PROMISE ABOUT WHICH DESIGN THE ARTEFACT IS, *** AND
*** *** HERE THE PROMISE WAS FALSE. *** ***

*** AND IT IS THE THIRD COPY OF THE SAME CONSTANT IN ONE MODULE: *** THE
*** *** MODULE GLOBAL, *** THE STAMP, *** AND NOW THE LAYOUT's DEFAULT.
*** *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** THE FIX: *** THE STAMP READS "vconst.BASE_DIA_MM", *** LIKE THE LAYOUT
*** *** DOES, *** so THE TWO CANNOT DISAGREE. *** *** AND THE VERIFY's
*** *** ARTEFACT MUST CARRY THE BASE, *** so A READER CAN SEE IT.
"""

import io

HERE = 'local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_' \
       'm2006/physics_review/'
p = HERE + 'v30_layout.py'

raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

OLD = (
    '        "the_base_dia_mm": (v29_arm.BASE_DIA_MM if base_dia_mm is None\n'
    '                            else float(base_dia_mm)),').replace("\n", nl)

NEW = (
    '        # *** (2026-12-03) *** IT USED TO READ "v29_arm.BASE_DIA_MM",'
    + nl +
    '        # *** *** WHICH IS THE V29\'s 120 mm, *** WHILE THE LAYOUT NOW'
    + nl +
    '        # *** *** READS "vconst.BASE_DIA_MM" (105 mm). *** *** SO THE'
    + nl +
    '        # *** *** STAMP SAID 120 WHILE THE GEOMETRY USED 105 -- *** AND'
    + nl +
    '        # *** *** THE STAMP IS THE CACHE\'s KEY, *** so THE CACHE WAS'
    + nl +
    '        # *** *** KEYED ON A NUMBER THE LAYOUT NEVER USED. *** *** THE'
    + nl +
    '        # *** *** STAMP IS A PROMISE ABOUT WHICH DESIGN THE ARTEFACT'
    + nl +
    '        # *** *** IS, *** AND HERE THE PROMISE WAS FALSE. *** *** SEE'
    + nl +
    '        # *** *** [[a-cache-is-blind-to-a-global]] AND'
    + nl +
    '        # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-'
    + nl +
    '        # *** *** make-it-an-import]].'
    + nl +
    '        "the_base_dia_mm": (vconst.BASE_DIA_MM if base_dia_mm is None'
    + nl +
    '                            else float(base_dia_mm)),')

assert raw.count(OLD) == 1, raw.count(OLD)
raw = raw.replace(OLD, NEW)
io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the stamp's base")
