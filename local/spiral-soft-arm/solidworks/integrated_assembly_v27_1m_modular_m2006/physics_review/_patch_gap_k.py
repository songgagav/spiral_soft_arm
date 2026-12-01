"""PATCH: THE GAP's DRUM TERM, INTO `v30_layout`.

*** (2026-12-01) *** `gap_drum_k` is the cure for the bore that does
*** not fit inside the drum: it makes the gap long exactly where the
*** drum is long, and the drum's length is what sets the sag.
"""
import io

P = "v30_layout.py"
src = io.open(P, "r", encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in src else "\n"


def rep(old, new):
    global src
    o = old.replace("\n", nl)
    n = new.replace("\n", nl)
    assert o in src, "NOT FOUND: " + old[:80]
    src = src.replace(o, n, 1)


rep("""def the_layout(verbose=False, use_cache=True, n_units=None, dtheta_deg=None,
               tip_dia_mm=None, length_mm=None):""",
    """def the_layout(verbose=False, use_cache=True, n_units=None, dtheta_deg=None,
               tip_dia_mm=None, length_mm=None, gap_drum_k=None):""")

rep("""    _length = (vconst.ARM_LENGTH_MM if length_mm is None
               else float(length_mm))
    _design = {"the_n_units": _n_units,""",
    """    _length = (vconst.ARM_LENGTH_MM if length_mm is None
               else float(length_mm))
    # *** AND THE GAP's DRUM TERM IS A PARAMETER TOO. *** (2026-12-01)
    # *** `gap_drum_k` is the cure for the bore that does not fit in the
    # *** drum: it makes the gap long exactly where the drum is long,
    # *** and the drum's length is what sets the sag. *** It is a
    # *** PARAMETER because it is invisible to the cache otherwise, and
    # *** it is a lever as real as the length or the unit count.
    _gap_k = (vconst.GAP_DRUM_K if gap_drum_k is None
              else float(gap_drum_k))
    _design = {"the_n_units": _n_units,""")

rep("""               "the_tip_dia_mm": _tip_dia,
               "the_length_mm": _length}""",
    """               "the_tip_dia_mm": _tip_dia,
               "the_length_mm": _length,
               "the_gap_drum_k": _gap_k}""")

rep("""    _the_tag = "" if (n_units is None and dtheta_deg is None \\
                       and tip_dia_mm is None and length_mm is None) \\
        else "-n%d-d%.1f-t%.1f-L%.0f" % (_n_units, _dtheta, _tip_dia,
                                        _length)""",
    """    _the_tag = "" if (n_units is None and dtheta_deg is None \\
                       and tip_dia_mm is None and length_mm is None \\
                       and gap_drum_k is None) \\
        else "-n%d-d%.1f-t%.1f-L%.0f-k%.2f" % (_n_units, _dtheta, _tip_dia,
                                               _length, _gap_k)""")

rep("""    lay = v29_arm.solve(verbose=False, n_units=_n_units,
                        dtheta_deg=_dtheta,
                        tip_dia_mm=_tip_dia, length_mm=_length)""",
    """    lay = v29_arm.solve(verbose=False, n_units=_n_units,
                        dtheta_deg=_dtheta,
                        tip_dia_mm=_tip_dia, length_mm=_length,
                        gap_drum_k=_gap_k)""")

rep("""        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=holder, n_units=_n_units,
                                dtheta_deg=_dtheta,
                                tip_dia_mm=_tip_dia, length_mm=_length)""",
    """        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=holder, n_units=_n_units,
                                dtheta_deg=_dtheta,
                                tip_dia_mm=_tip_dia, length_mm=_length,
                                gap_drum_k=_gap_k)""")

rep("""        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=bore_law, n_units=_n_units,
                                dtheta_deg=_dtheta,
                                tip_dia_mm=_tip_dia, length_mm=_length)""",
    """        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=bore_law, n_units=_n_units,
                                dtheta_deg=_dtheta,
                                tip_dia_mm=_tip_dia, length_mm=_length,
                                gap_drum_k=_gap_k)""")

io.open(P, "w", encoding="utf-8", newline="").write(src)
print("patched v30_layout.py")
