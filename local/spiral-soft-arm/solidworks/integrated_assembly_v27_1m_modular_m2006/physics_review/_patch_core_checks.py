"""PATCH: `v30_core.py`'s TWO CHECKS THAT DID NOT MEASURE THE LAW.

*** (2026-12-01) *** `v30_core.py` had:

1. A check that hard-coded `35.0` in the EXPRESSION while the
   module's own `STRENGTH` was `vconst.STRENGTH`. *** So the check
   reported a margin the module never computed. *** THE CHECK WAS NOT
   CHECKING THE LAW IT VERIFIES. *** And 35.0 was eSUN 85A's, not
   the user's material's.

2. A check that hard-coded `41 * 30.0` -- the V29's 42-unit layout
   at 30 deg -- inside a module that builds the V30's layout. *** The
   SAME defect as `v30_spine.py`: a superseded design point baked
   into a check, so the check passed for a layout that was not the
   one being built. *** The curl is now DERIVED from the layout.

*** AND THE CHECK NOW USES THE SAFETY FACTOR, *** not a bare
"margin > 1" -- the 1.5x convention the user chose, which the rest
of the V30 uses.
"""
import ast

P = "v30_core.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"
print("the newline is %r" % nl)


def sub(old, new, cnt=1):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == cnt, "the anchor (%d): %r" % (n, old[:100])
    src = src.replace(old, new)


# ---- (1) the strength check ----
sub('    add("the core\'s worst stress must be BELOW TPU 85A\'s 35 MPa, with a "\n'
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

# ---- (2) the curl check ----
sub('    add("the total curl must be EXACTLY 1230 deg -- 41 joints at 30 deg",\n'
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

# ---- the safety factor ----
sub("STRENGTH = vconst.STRENGTH",
    "STRENGTH = vconst.STRENGTH\n"
    "#: the safety factor ON the strength -- the same one `v30_seat` uses\n"
    "SAFETY_FACTOR = 1.5")

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: the core's checks now measure the law they verify" % P)
