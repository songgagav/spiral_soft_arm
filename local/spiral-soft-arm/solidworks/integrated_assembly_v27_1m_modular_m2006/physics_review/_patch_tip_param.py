"""PATCH: THE TIP's DIAMETER BECOMES A PARAMETER, AND THE CACHE CARRIES IT.

*** (2026-12-01) *** The tip-diameter sweep returned THIRTY IDENTICAL
*** ROWS. *** The cause is a cache defect: `v30_layout`'s cache is keyed
*** on (n_units, dtheta) and stamped with (n, dtheta, E, curl) -- but
*** the tip's diameter is NOT in either. *** So every tip diameter read
*** the SAME cached layout, and the sweep silently measured one design
*** thirty times. ***

*** THAT IS THE "CACHE MUST CARRY THE DESIGN POINT" LESSON, ONE LEVEL
*** DEEPER. *** The design point is not just the unit count and the
*** turn: it is EVERY number that changes the layout. *** The tip's
*** diameter changes the tip's radius ratio, the tip drum's radius, the
*** cable hole's radius (0.60 of it), the moment arm, and the drum's
*** length -- so it is part of the design point. ***

*** THE FIX HAS TWO HALVES. ***
***  1. `v29_arm.solve` takes `tip_dia_mm` as a PARAMETER, so the tip's
***     diameter is never a global mutation.  A global mutation is not
***     just inelegant: it is invisible to the cache, because the cache
***     does not read the global. *** (The global stays as the default,
***     so every existing caller is unchanged.)
***  2. `v30_layout`'s cache stamp and file name carry the tip's
***     diameter, so a layout solved at a different tip can never be
***     loaded for this one.
"""
import io
import re
import sys

P29 = "v29_arm.py"
P30 = "v30_layout.py"

# ==========================================================================
# 1. v29_arm.solve: tip_dia_mm AS A PARAMETER
# ==========================================================================
src = open(P29, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def patch(text, old, new, count=1, label=""):
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = text.count(old)
    assert n == count, "%s: the anchor appears %d times (want %d): %r" \
        % (label, n, count, old[:80])
    return text.replace(old, new)


# ---- the signature ------------------------------------------------------
src = patch(src,
    "def solve(*, verbose: bool = True, core_law=None, bore_law=None,\n"
    "          n_units=None, dtheta_deg=None):",
    "def solve(*, verbose: bool = True, core_law=None, bore_law=None,\n"
    "          n_units=None, dtheta_deg=None, tip_dia_mm=None):",
    label="the signature")

# ---- the docstring ------------------------------------------------------
# *** THE ANCHOR IS THE solve() ONE ONLY. *** The same two lines appear
# *** in `_build` (line ~511), which is a DIFFERENT function with a
# *** different signature -- and it takes the tip's radius through `a`.
src = patch(src,
    "    n_units = N_UNITS if n_units is None else n_units\n"
    "    dtheta_deg = DTHETA_DEG if dtheta_deg is None else dtheta_deg\n"
    "\n"
    "    # ---- b: the base/tip radius ratio --------------------------------\n",
    "    n_units = N_UNITS if n_units is None else n_units\n"
    "    dtheta_deg = DTHETA_DEG if dtheta_deg is None else dtheta_deg\n"
    "    # *** THE TIP's DIAMETER IS A PARAMETER TOO. *** (2026-12-01)\n"
    "    # *** It was a module global, and a global is INVISIBLE to the\n"
    "    # *** layout's cache -- so a sweep that changed the global read\n"
    "    # *** the same cached layout thirty times and returned thirty\n"
    "    # *** identical rows. *** The global remains the default, so\n"
    "    # *** every existing caller is unchanged. ***\n"
    "    tip_dia = TIP_DIA_MM if tip_dia_mm is None else float(tip_dia_mm)\n"
    "\n"
    "    # ---- b: the base/tip radius ratio --------------------------------\n",
    label="the defaults")

# ---- every use of the global INSIDE solve becomes the local -----------
# The scope is the solve() BODY ONLY -- from its signature to the next
# top-level def.  Beyond that, `report` and `solve_with_core` also
# mention the global, and they are handled separately.
_sig_at = src.index("def solve(*, verbose: bool = True")
_end_at = src.index("\ndef ", _sig_at + 10)
_head, _body, _tail = src[:_sig_at], src[_sig_at:_end_at], src[_end_at:]
assert _body.count("TIP_DIA_MM") == 7, \
    "solve()'s body has %d TIP_DIA_MM (want 7)" % _body.count("TIP_DIA_MM")
# *** THE DEFAULT LINE IS PROTECTED. *** It reads the global on purpose
# *** (that is the default), so it must survive the replacement.
_PROTECT = "TIP_DIA_MM if tip_dia_mm is None"
assert _body.count(_PROTECT) == 1, "the default line is not unique"
_body = _body.replace(_PROTECT, "@@TIPGLOBAL@@")
_body = _body.replace("BASE_DIA_MM / TIP_DIA_MM", "BASE_DIA_MM / tip_dia")
_body = _body.replace("TIP_DIA_MM / 2.0", "tip_dia / 2.0")
_body = _body.replace("@@TIPGLOBAL@@", _PROTECT)
assert _body.count("TIP_DIA_MM") == 1, \
    "more than the default survived in solve(): %r" % _body[:200]
src = _head + _body + _tail

# ---- and the layout must RECORD the tip's diameter ----------------------
# `solve` returns the layout; the layout must carry the tip's diameter
# so the caller can stamp the cache with it.
src = patch(src,
    "        \"the_length_mm\": lay.length_mm,",
    "        \"the_length_mm\": lay.length_mm,",
    label="noop") if False else src

open(P29, "wb").write(src.encode("utf-8"))
print("patched %s: solve() takes tip_dia_mm" % P29)

# ---- solve_with_core must FORWARD the parameter ------------------------
src = open(P29, "rb").read().decode("utf-8")
src = patch(src,
    "def solve_with_core(*, verbose: bool = True, e=None, drive=None,\n"
    "                    n_units=None, dtheta_deg=None):",
    "def solve_with_core(*, verbose: bool = True, e=None, drive=None,\n"
    "                    n_units=None, dtheta_deg=None, tip_dia_mm=None):",
    label="solve_with_core's signature")
src = patch(src,
    "    lay = solve(verbose=False, n_units=n_units, dtheta_deg=dtheta_deg)\n"
    "    for _ in range(60):\n"
    "        law = _core_law_callable(lay, drive, e)\n"
    "        lay = solve(verbose=False, core_law=law, n_units=n_units,\n"
    "                    dtheta_deg=dtheta_deg)",
    "    lay = solve(verbose=False, n_units=n_units, dtheta_deg=dtheta_deg,\n"
    "                tip_dia_mm=tip_dia_mm)\n"
    "    for _ in range(60):\n"
    "        law = _core_law_callable(lay, drive, e)\n"
    "        lay = solve(verbose=False, core_law=law, n_units=n_units,\n"
    "                    dtheta_deg=dtheta_deg, tip_dia_mm=tip_dia_mm)",
    label="solve_with_core's calls")
open(P29, "wb").write(src.encode("utf-8"))
print("patched %s: solve_with_core() forwards it" % P29)

# ==========================================================================
# 2. v30_layout: the cache CARRIES the tip's diameter
# ==========================================================================
src = open(P30, "rb").read().decode("utf-8")

src = patch(src,
    "def the_layout(verbose=False, use_cache=True, n_units=None, dtheta_deg=None):",
    "def the_layout(verbose=False, use_cache=True, n_units=None, dtheta_deg=None,\n"
    "               tip_dia_mm=None):",
    label="the layout's signature")

src = patch(src,
    "    _design = {\"the_n_units\": _n_units,\n"
    "               \"the_dtheta\": _dtheta,\n"
    "               \"the_e\": vconst.E,\n"
    "               \"the_total_curl\": _dtheta * (_n_units - 1)}",
    "    # *** AND THE TIP's DIAMETER IS PART OF THE DESIGN POINT. ***\n"
    "    # *** (2026-12-01) It was NOT, and the tip-diameter sweep\n"
    "    # *** returned thirty identical rows -- every one of them read\n"
    "    # *** the SAME cached layout. *** The tip's diameter changes the\n"
    "    # *** radius ratio, the tip drum's radius, the cable hole's\n"
    "    # *** radius, the moment arm and the drum's length, so it is\n"
    "    # *** as much a part of the design as the unit count. ***\n"
    "    _tip_dia = (v29_arm.TIP_DIA_MM if tip_dia_mm is None\n"
    "                else float(tip_dia_mm))\n"
    "    _design = {\"the_n_units\": _n_units,\n"
    "               \"the_dtheta\": _dtheta,\n"
    "               \"the_e\": vconst.E,\n"
    "               \"the_total_curl\": _dtheta * (_n_units - 1),\n"
    "               \"the_tip_dia_mm\": _tip_dia}",
    label="the design stamp")

src = patch(src,
    "    _the_tag = \"\" if (n_units is None and dtheta_deg is None) \\\n"
    "        else \"-n%d-d%.1f\" % (_n_units, _dtheta)",
    "    _the_tag = \"\" if (n_units is None and dtheta_deg is None \\\n"
    "                       and tip_dia_mm is None) \\\n"
    "        else \"-n%d-d%.1f-t%.1f\" % (_n_units, _dtheta, _tip_dia)",
    label="the cache tag")

# ---- every solve() call must pass the tip's diameter -------------------
src = patch(src,
    "lay = v29_arm.solve(verbose=False, n_units=_n_units,\n"
    "                        dtheta_deg=_dtheta)",
    "lay = v29_arm.solve(verbose=False, n_units=_n_units,\n"
    "                        dtheta_deg=_dtheta,\n"
    "                        tip_dia_mm=_tip_dia)",
    label="the first solve call")
src = patch(src,
    "lay_new = v29_arm.solve(verbose=False, core_law=core_law,\n"
    "                                bore_law=holder, n_units=_n_units,\n"
    "                                dtheta_deg=_dtheta)",
    "lay_new = v29_arm.solve(verbose=False, core_law=core_law,\n"
    "                                bore_law=holder, n_units=_n_units,\n"
    "                                dtheta_deg=_dtheta,\n"
    "                                tip_dia_mm=_tip_dia)",
    label="the second solve call")
src = patch(src,
    "lay_new = v29_arm.solve(verbose=False, core_law=core_law,\n"
    "                                bore_law=bore_law, n_units=_n_units,\n"
    "                                dtheta_deg=_dtheta)",
    "lay_new = v29_arm.solve(verbose=False, core_law=core_law,\n"
    "                                bore_law=bore_law, n_units=_n_units,\n"
    "                                dtheta_deg=_dtheta,\n"
    "                                tip_dia_mm=_tip_dia)",
    label="the third solve call")
assert src.count("tip_dia_mm=_tip_dia") == 3, \
    "the solve calls are %d (want 3)" % src.count("tip_dia_mm=_tip_dia")

open(P30, "wb").write(src.encode("utf-8"))
print("patched %s: the cache carries the tip's diameter" % P30)

# ==========================================================================
# 3. the CALLERS of v29_arm.solve ELSEWHERE must still work
# ==========================================================================
import subprocess
print()
print("the other callers of v29_arm.solve:")
out = subprocess.run(["grep", "-rn", "v29_arm.solve(\\|arm.solve(",
                      "--include=*.py", "."],
                     capture_output=True, text=True)
for line in out.stdout.splitlines():
    if "v30_layout.py" in line:
        continue
    print("   " + line)
