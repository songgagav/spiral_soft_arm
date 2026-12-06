"""PATCH: THE ARM's LENGTH BECOMES A PARAMETER.

*** (2026-12-01) *** The arm's length (`v29_arm.LENGTH_MM` = 1000.0)
*** was a module global, read inside `solve()` -- so it was invisible
*** to the layout's cache and could not be swept. *** And it has to be
*** swept, because the material change (below) moved the design point:
*** the core's stress depends on the arm's length, and the contract
*** already recorded that "the longer the arm, the safer the core" --
*** so the reverse holds too. ***

*** THE SAME FIX AS THE TIP's DIAMETER: *** a parameter, threaded to
*** the solver, with the global as the default so every existing caller
*** is unchanged.
"""
import ast
import re

P = "v29_arm.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def sub(old, new):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == 1, "the anchor (%d): %r" % (n, old[:80])
    src = src.replace(old, new)


# ---- the signature ----
sub("def solve(*, verbose: bool = True, core_law=None, bore_law=None,\n"
    "          n_units=None, dtheta_deg=None, tip_dia_mm=None):",
    "def solve(*, verbose: bool = True, core_law=None, bore_law=None,\n"
    "          n_units=None, dtheta_deg=None, tip_dia_mm=None,\n"
    "          length_mm=None):")

# ---- the defaults ----
sub("    tip_dia = TIP_DIA_MM if tip_dia_mm is None else float(tip_dia_mm)\n",
    "    tip_dia = TIP_DIA_MM if tip_dia_mm is None else float(tip_dia_mm)\n"
    "    # *** AND THE ARM's LENGTH IS A PARAMETER TOO. *** (2026-12-01)\n"
    "    # *** It was a module global, so it was invisible to the layout's\n"
    "    # *** cache and could not be swept -- and it has to be swept,\n"
    "    # *** because the core's stress depends on the arm's length.\n"
    "    span_len = LENGTH_MM if length_mm is None else float(length_mm)\n")

# ---- every use of LENGTH_MM inside solve() becomes the local ----
_sig = src.index("def solve(*, verbose: bool = True")
_end = src.index("\ndef ", _sig + 10)
_head, _body, _tail = src[:_sig], src[_sig:_end], src[_end:]
assert _body.count("LENGTH_MM") == 10, \
    "solve()'s body has %d LENGTH_MM (want 10)" % _body.count("LENGTH_MM")
# *** THE DEFAULT LINE IS PROTECTED. *** It reads the global on purpose.
_PROTECT = "LENGTH_MM if length_mm is None"
assert _body.count(_PROTECT) == 1, "the default line is not unique"
_body = _body.replace(_PROTECT, "@@GLOBAL@@")
_body = _body.replace("LENGTH_MM", "span_len")
_body = _body.replace("@@GLOBAL@@", _PROTECT)
assert _body.count("LENGTH_MM") == 1, \
    "more than the default survived: %d" % _body.count("LENGTH_MM")
src = _head + _body + _tail

# ---- solve_with_core forwards it ----
sub("def solve_with_core(*, verbose: bool = True, e=None, drive=None,\n"
    "                    n_units=None, dtheta_deg=None, tip_dia_mm=None):",
    "def solve_with_core(*, verbose: bool = True, e=None, drive=None,\n"
    "                    n_units=None, dtheta_deg=None, tip_dia_mm=None,\n"
    "                    length_mm=None):")
sub("    lay = solve(verbose=False, n_units=n_units, dtheta_deg=dtheta_deg,\n"
    "                tip_dia_mm=tip_dia_mm)",
    "    lay = solve(verbose=False, n_units=n_units, dtheta_deg=dtheta_deg,\n"
    "                tip_dia_mm=tip_dia_mm, length_mm=length_mm)")
sub("        lay = solve(verbose=False, core_law=law, n_units=n_units,\n"
    "                    dtheta_deg=dtheta_deg, tip_dia_mm=tip_dia_mm)",
    "        lay = solve(verbose=False, core_law=law, n_units=n_units,\n"
    "                    dtheta_deg=dtheta_deg, tip_dia_mm=tip_dia_mm,\n"
    "                    length_mm=length_mm)")

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: solve() takes length_mm" % P)

# ==========================================================================
# v30_layout: thread it, and stamp it
# ==========================================================================
P2 = "v30_layout.py"
src = open(P2, "rb").read().decode("utf-8")


def sub2(old, new):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == 1, "the anchor (%d): %r" % (n, old[:80])
    src = src.replace(old, new)


sub2("def the_layout(verbose=False, use_cache=True, n_units=None, dtheta_deg=None,\n"
     "               tip_dia_mm=None):",
     "def the_layout(verbose=False, use_cache=True, n_units=None, dtheta_deg=None,\n"
     "               tip_dia_mm=None, length_mm=None):")

sub2('    _design = {"the_n_units": _n_units,\n'
     '               "the_dtheta": _dtheta,\n'
     '               "the_e": vconst.E,\n'
     '               "the_total_curl": _dtheta * (_n_units - 1),\n'
     '               "the_tip_dia_mm": _tip_dia}',
     '    # *** AND THE ARM\'s LENGTH IS PART OF THE DESIGN POINT TOO. ***\n'
     '    # *** (2026-12-01) Same reason as the tip\'s diameter: a\n'
     '    # *** global is invisible to the cache.\n'
     '    _length = (v29_arm.LENGTH_MM if length_mm is None\n'
     '               else float(length_mm))\n'
     '    _design = {"the_n_units": _n_units,\n'
     '               "the_dtheta": _dtheta,\n'
     '               "the_e": vconst.E,\n'
     '               "the_total_curl": _dtheta * (_n_units - 1),\n'
     '               "the_tip_dia_mm": _tip_dia,\n'
     '               "the_length_mm": _length}')

sub2('    _the_tag = "" if (n_units is None and dtheta_deg is None \\\n'
     '                       and tip_dia_mm is None) \\\n'
     '        else "-n%d-d%.1f-t%.1f" % (_n_units, _dtheta, _tip_dia)',
     '    _the_tag = "" if (n_units is None and dtheta_deg is None \\\n'
     '                       and tip_dia_mm is None and length_mm is None) \\\n'
     '        else "-n%d-d%.1f-t%.1f-L%.0f" % (_n_units, _dtheta, _tip_dia,\n'
     '                                        _length)')

# the three solve() calls
src = src.replace("tip_dia_mm=_tip_dia)",
                  "tip_dia_mm=_tip_dia, length_mm=_length)")
assert src.count("tip_dia_mm=_tip_dia, length_mm=_length)") == 3, \
    "the solve calls: %d" % src.count("tip_dia_mm=_tip_dia, length_mm=_length)")

open(P2, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: the cache carries the length" % P2)
