import io

p = "v30_layout.py"
with open(p, "rb") as f:
    raw = f.read()

# *** THE FILE IS CRLF. *** The patch must work on the BYTES, or the
# mixed-line-ending trap opens: half the file LF, half CRLF, and every
# later diff is noise. See [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
assert b"\r\n" in raw
txt = raw.decode("utf-8")

OLD = (
    '    cache = HERE / "_v30_layout.cache"\r\n'
    '    if use_cache and cache.exists():\r\n'
    '        try:\r\n'
    '            lay = the_layout_from_cache(cache)\r\n'
)
NEW = (
    '    # *** THE DESIGN POINT IS A PARAMETER. *** (2026-12-01) The\r\n'
    '    # *** unit count and the joint\'s turn are ONE decision -- the\r\n'
    '    # *** contract\'s 1230 deg spread over the joints -- and the\r\n'
    '    # *** design space around it has to be SWEPT, not guessed at.\r\n'
    '    # *** So `n_units` and `dtheta_deg` override the design point,\r\n'
    '    # *** and a sweep gets its OWN cache file, so a sweep can never\r\n'
    '    # *** overwrite the design\'s. *** AND THE CACHE\'s DESIGN-POINT\r\n'
    '    # *** STAMP MUST BE BUILT FROM THE OVERRIDE, not from\r\n'
    '    # *** `v30_const` -- otherwise a swept layout would be stamped\r\n'
    '    # *** as the design\'s and would be rejected on reload.\r\n'
    '    _n_units = vconst.N_UNITS if n_units is None else int(n_units)\r\n'
    '    _dtheta = (vconst.DTHETA if dtheta_deg is None\r\n'
    '               else float(dtheta_deg))\r\n'
    '    _design = {"the_n_units": _n_units,\r\n'
    '               "the_dtheta": _dtheta,\r\n'
    '               "the_e": vconst.E,\r\n'
    '               "the_total_curl": _dtheta * (_n_units - 1)}\r\n'
    '    # *** A SWEEP GETS ITS OWN CACHE, SO THE DESIGN\'s IS SAFE. ***\r\n'
    '    _the_tag = "" if (n_units is None and dtheta_deg is None) \\\r\n'
    '        else "-n%d" % _n_units\r\n'
    '    cache = HERE / ("_v30_layout%s.cache" % _the_tag)\r\n'
    '    if use_cache and cache.exists():\r\n'
    '        try:\r\n'
    '            lay = the_layout_from_cache(cache, design=_design)\r\n'
)

assert txt.count(OLD) == 1, "the anchor is not unique: %d" % txt.count(OLD)
txt = txt.replace(OLD, NEW)

# *** the solve's parameters come from the OVERRIDE, not `v30_const`. ***
OLD2 = (
    '    _n_units = vconst.N_UNITS\r\n'
    '    _dtheta = vconst.DTHETA\r\n'
    '\r\n'
    '    lay = v29_arm.solve(verbose=False, n_units=_n_units,\r\n'
)
NEW2 = (
    '    lay = v29_arm.solve(verbose=False, n_units=_n_units,\r\n'
)
assert txt.count(OLD2) == 1, "the second anchor is not unique: %d" % txt.count(OLD2)
txt = txt.replace(OLD2, NEW2)

# *** the cache read takes the design point as an argument. ***
OLD3 = 'def the_layout_from_cache(path):'
NEW3 = 'def the_layout_from_cache(path, design=None):'
assert txt.count(OLD3) == 1
txt = txt.replace(OLD3, NEW3)

OLD4 = (
    '    _want = {"the_n_units": vconst.N_UNITS,\r\n'
    '             "the_dtheta": vconst.DTHETA,\r\n'
    '             "the_e": vconst.E,\r\n'
    '             "the_total_curl": vconst.TOTAL_CURL}\r\n'
)
NEW4 = (
    '    _want = design\r\n'
    '    if _want is None:\r\n'
    '        _want = {"the_n_units": vconst.N_UNITS,\r\n'
    '                 "the_dtheta": vconst.DTHETA,\r\n'
    '                 "the_e": vconst.E,\r\n'
    '                 "the_total_curl": vconst.TOTAL_CURL}\r\n'
)
assert txt.count(OLD4) == 1, "the fourth anchor is not unique: %d" % txt.count(OLD4)
txt = txt.replace(OLD4, NEW4)

# *** the cache WRITE takes the design point too. ***
OLD5 = 'def the_layout_to_cache(lay, path):'
NEW5 = 'def the_layout_to_cache(lay, path, design=None):'
assert txt.count(OLD5) == 1
txt = txt.replace(OLD5, NEW5)

OLD6 = (
    '        "the_design_point": {\r\n'
    '            "the_n_units": vconst.N_UNITS,\r\n'
    '            "the_dtheta": vconst.DTHETA,\r\n'
    '            "the_e": vconst.E,\r\n'
    '            "the_total_curl": vconst.TOTAL_CURL,\r\n'
    '        },\r\n'
)
NEW6 = (
    '        "the_design_point": design if design is not None else {\r\n'
    '            "the_n_units": vconst.N_UNITS,\r\n'
    '            "the_dtheta": vconst.DTHETA,\r\n'
    '            "the_e": vconst.E,\r\n'
    '            "the_total_curl": vconst.TOTAL_CURL,\r\n'
    '        },\r\n'
)
assert txt.count(OLD6) == 1, "the sixth anchor is not unique: %d" % txt.count(OLD6)
txt = txt.replace(OLD6, NEW6)

OLD7 = '        the_layout_to_cache(lay, cache)'
NEW7 = '        the_layout_to_cache(lay, cache, design=_design)'
assert txt.count(OLD7) == 1
txt = txt.replace(OLD7, NEW7)

with open(p, "wb") as f:
    f.write(txt.encode("utf-8"))

compile(txt, p, "exec")
print("the patch applied and the file compiles")
