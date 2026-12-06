"""PATCH: THE HARD-CODED UNIT INDEXES THAT DO NOT EXIST AT THE V30's
DESIGN POINT.

*** (2026-12-01) *** `v30_solve.py` printed a table of the drums at
*** the indexes `(0, 1, 2, 5, 10, 20, 30, 40, n - 2)` -- and the V30's
*** design point has **30 units**, so `lay.unit(40)` raises an
*** IndexError and the module **CRASHES**. *** The V30's layout has
*** 30 units and always has; the list was written for a 42-unit V29
*** and the number was never updated. ***

*** THIS IS THE SAME DEFECT SHAPE AS `v30_spine.py`'s report, *** which
*** I fixed there by indexing only what exists -- but the fix was
*** applied to ONE module and the pattern was left everywhere else.
*** *** THE REPO HAS PAID FOR "THE FIX LANDED ON ONE COPY ONLY"
*** TWICE ALREADY (the hollow drum, the drum's face law), so this is
*** the third time and the pattern is now clearly systemic. ***

*** AND THE SAME LIST APPEARS IN OTHER MODULES. *** The fix is the
*** same in each: derive the indexes from the layout's unit count, so
*** they can never point past the end again.
"""
import ast
import glob
import os

# the pattern: a literal tuple of indexes, possibly ending in `n - 2`
LITERALS = [
    "for j in (0, 1, 2, 5, 10, 20, 30, 40, n - 2):",
    "for j in (0, 1, 2, 5, 10, 20, 30, 40, n - 1):",
    "for j in (0, 5, 10, 20, 30, 40, n - 1):",
    "for j in (0, 5, 10, 20, 30, 40):",
    "for j in (0, 5, 10, 20, 30, 40, lay.unit_count - 1):",
]

# the helper, appended to each patched module
HELPER = '''

def the_report_indexes(n):
    """The unit indexes a REPORT prints -- DERIVED from the unit count.

    *** (2026-12-01) *** The reports used to name a literal tuple of
    *** indexes -- `(0, 1, 2, 5, 10, 20, 30, 40, n - 2)` -- and the
    *** V30's layout has **30 units**, so `lay.unit(40)` raised an
    *** IndexError and `v30_solve.py` CRASHED. *** The list was
    *** written for the V29's 42-unit layout and never updated.
    *** *** THIS IS THE SIXTH INSTANCE OF THE SAME DEFECT SHAPE *** --
    *** a literal from a superseded design point, baked into the code.
    *** *** The indexes are now DERIVED, so they can never point past
    *** the end again, whatever the unit count is. ***
    """
    _want = [0, 1, 2, 5, 10, 20, 30, 40, n - 2]
    _out = sorted(set(j for j in _want if 0 <= j < n))
    if n - 1 not in _out:
        _out.append(n - 1)
    return tuple(_out)
'''

patched = []
for P in sorted(glob.glob("v30_*.py")) + sorted(glob.glob("v29_*.py")):
    src = open(P, "rb").read().decode("utf-8")
    orig = src
    for lit in LITERALS:
        if lit not in src:
            continue
        call = "the_report_indexes(n)"
        new = lit.replace("(0, 1, 2, 5, 10, 20, 30, 40, n - 2):",
                          call + ":")
        new = new.replace("(0, 1, 2, 5, 10, 20, 30, 40, n - 1):", call + ":")
        new = new.replace("(0, 5, 10, 20, 30, 40, n - 1):", call + ":")
        new = new.replace("(0, 5, 10, 20, 30, 40):", call + ":")
        # *** THE `lay.unit_count` VARIANT MUST REPLACE THE WHOLE
        # *** PARENTHESIS, NOT JUST ITS TAIL. ***
        new = new.replace("(0, 5, 10, 20, 30, 40, lay.unit_count - 1):",
                          "the_report_indexes(lay.unit_count):")
        # the index list must be computed from the LOCAL unit count
        src = src.replace(lit, new)
        patched.append((P, lit, new))
    if src == orig:
        continue
    # append the helper, before the `if __name__` block if there is one
    nl = "\r\n" if "\r\n" in src else "\n"
    helper = HELPER.replace("\n", nl)
    anchor = nl + 'if __name__ == "__main__":'
    if anchor in src:
        src = src.replace(anchor, helper + nl + 'if __name__ == "__main__":',
                          1)
    else:
        src = src.rstrip() + nl + helper
    open(P, "wb").write(src.encode("utf-8"))
    ast.parse(src)

for P, lit, new in patched:
    print("%s: %s -> %s" % (P, lit, new))
if not patched:
    print("*** NOTHING WAS PATCHED ***")
