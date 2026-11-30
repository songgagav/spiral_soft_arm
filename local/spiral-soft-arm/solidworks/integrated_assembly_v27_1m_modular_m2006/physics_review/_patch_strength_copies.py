"""PATCH: TWO MORE COPIES OF THE WRONG MATERIAL's STRENGTH.

*** (2026-12-01) *** The material fix found three more places where
*** 35.0 MPa was baked in, in the LIVE V30 chain:
***
*** 1. `v30_seat.py` had its OWN copy: `STRENGTH = 35.0`. *** And the
***    seat's margins -- the "BALANCED" number that decides the whole
***    design point -- were computed against it. *** So every balanced
***    margin reported so far was against 85A's strength. *** The
***    module's own comment says "TPU's tensile strength, MPa", with
***    no source, and `v30_const` was supposed to be the ONE authority
***    (there is even a check in `v30_const` that scans for copies) --
***    but the scanner did not catch this one.
***
*** 2. `v30_core.py`'s check hard-coded `35.0` in the EXPRESSION while
***    the module's `STRENGTH` was `vconst.STRENGTH` (now 20.58). *** So
***    the check said "the margin 1.43x" while the module's own report
***    said a different number. *** THE CHECK WAS NOT CHECKING THE
***    LAW IT VERIFIES. ***
***
*** 3. `v30_core.py`'s curl check hard-coded `41 * 30.0` -- the V29's
***    42-unit layout at 30 deg -- in a module that builds the V30's
***    layout. *** Same defect as `v30_spine.py`: a superseded design
***    point baked into a check. *** The curl is now DERIVED from the
***    layout, and the check compares the layout's curl to the
***    contract's.
"""
import ast

# ==========================================================================
# 1. v30_seat.py -- its own copy of the strength
# ==========================================================================
P = "v30_seat.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def sub(old, new, cnt=1):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == cnt, "the anchor (%d): %r" % (n, old[:90])
    src = src.replace(old, new)


sub("#: TPU's tensile strength, MPa (TPU has no yield point)\n"
    "STRENGTH = 35.0",
    "#: TPU's tensile strength, MPa (TPU has no yield point).\n"
    "#: *** IT WAS A COPY, AND THE WRONG ONE. *** (2026-12-01) This\n"
    "#: module carried `STRENGTH = 35.0` -- eSUN TPU **85A**'s number --\n"
    "#: while the user's material is **Bambu Lab TPU 95A**, whose printed\n"
    "#: strength is 20.58 MPa. *** AND THE SEAT's MARGINS ARE THE\n"
    "#: BALANCED NUMBER THAT DECIDES THE WHOLE DESIGN POINT *** -- so\n"
    "#: every balanced margin reported so far was against the wrong\n"
    "#: material. *** Now it ALIASES `v30_const`, which is the one\n"
    "#: authority. ***\n"
    "STRENGTH = v30_const.STRENGTH")

# the import
sub("import math\n",
    "import math\n\n"
    "#: THE ONE AUTHORITY for the physical constants. (2026-12-01)\n"
    "import v30_const as vconst\n")

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: the seat's strength now aliases v30_const" % P)

# ==========================================================================
# 2. v30_core.py -- the check that did not check the law it verifies
# ==========================================================================
P2 = "v30_core.py"
src = open(P2, "rb").read().decode("utf-8")


def sub2(old, new, cnt=1):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == cnt, "the anchor (%d): %r" % (n, old[:90])
    src = src.replace(old, new)


sub2('    add("the core\'s worst stress must be BELOW TPU 85A\'s 35 MPa, with a "\n'
     '        "margin above 1 -- the load path\'s own margin",\n'
     '        "< 35 MPa, the margin > 1",\n'
     '        "%.2f MPa, the margin %.2fx" % (worst_sig, 35.0 / worst_sig),\n'
     '        (worst_sig < 35.0 and 35.0 / worst_sig > 1.0))',
     '    # *** THE CHECK MUST MEASURE AGAINST THE LAW IT VERIFIES. ***\n'
     '    # *** (2026-12-01) It USED TO HARD-CODE 35.0 in the expression\n'
     '    # *** while the module\'s own `STRENGTH` was `vconst.STRENGTH`\n'
     '    # *** -- so the check reported a margin the module never\n'
     '    # *** computed. *** And 35.0 was 85A\'s, not the user\'s\n'
     '    # *** material\'s. *** Now it measures `STRENGTH`, which is\n'
     '    # *** the authority, and it applies the SAFETY FACTOR rather\n'
     '    # *** than a bare "margin > 1".\n'
     '    add("the core\'s worst stress must be BELOW the material\'s "\n'
     '        "strength WITH THE SAFETY FACTOR -- the load path\'s own "\n'
     '        "margin",\n'
     '        "< %.2f MPa, the margin >= %.2fx"\n'
     '        % (STRENGTH / SAFETY_FACTOR, SAFETY_FACTOR),\n'
     '        "%.2f MPa, the margin %.2fx"\n'
     '        % (worst_sig, STRENGTH / worst_sig),\n'
     '        (worst_sig <= STRENGTH / SAFETY_FACTOR\n'
     '         and STRENGTH / worst_sig >= SAFETY_FACTOR))')

sub2('    add("the total curl must be EXACTLY 1230 deg -- 41 joints at 30 deg",\n'
     '        "1230.0 deg", "%.4f deg" % (41 * 30.0),\n'
     '        abs(41 * 30.0 - 1230.0) < 1e-9)',
     '    # *** AND THE CURL IS DERIVED, NOT A LITERAL. *** (2026-12-01)\n'
     '    # *** It USED TO BE `41 * 30.0` -- the V29\'s 42-unit layout\n'
     '    # *** at 30 deg -- inside a module that builds the V30\'s\n'
     '    # *** layout. *** Same defect as `v30_spine.py`: a superseded\n'
     '    # *** design point baked into a check, so the check passed for\n'
     '    # *** a layout that was not the one being built. ***\n'
     '    _lay, _g = the_geometry()\n'
     '    _curl = _lay.dtheta_deg * (_lay.unit_count - 1)\n'
     '    add("the total curl must be EXACTLY the contract\'s -- and it is "\n'
     '        "DERIVED FROM THE LAYOUT, not a literal "\n'
     '        "(41 * 30.0 was the V29\'s)",\n'
     '        "%.4f deg" % vconst.TOTAL_CURL, "%.4f deg" % _curl,\n'
     '        abs(_curl - vconst.TOTAL_CURL) < 1e-9)')

# the safety factor and the layout's curl
sub2("STRENGTH = vconst.STRENGTH",
     "STRENGTH = vconst.STRENGTH\n"
     "#: the safety factor ON the strength -- the same one `v30_seat` uses\n"
     "SAFETY_FACTOR = 1.5")

open(P2, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: the core's checks now measure the law they verify" % P2)
