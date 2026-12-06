import io

P = 'v30_verify.py'
src = io.open(P, encoding='utf-8', newline='').read()
NL = '\r\n' if '\r\n' in src else '\n'


def norm(s):
    """Normalise a search/replace block to the file's own newline."""
    return s.replace('\r\n', '\n').replace('\n', NL)


def rep(old, new):
    global src
    o = norm(old)
    n = norm(new)
    assert o in src, old[:70]
    src = src.replace(o, n, 1)


rep('''def say(ok, what, detail=""):
    """Record one check, and ACCUMULATE the overall verdict.''',
    '''def say(ok, what, detail="", expect=None):
    """Record one check, and ACCUMULATE the overall verdict.''')

rep('''    NOTES.append({"the_check": what, "the_detail": detail,
                  "the_pass": bool(ok)})''',
    '''    # *** THE SAME FOUR KEYS AS EVERY OTHER MODULE. *** The verify used
    # *** to file its checks under `the_detail`, and every other one of
    # *** the fifteen modules used `the_expect` and `the_got`. *** So a
    # *** reader scanning for `the_expect` would have found this
    # *** module's ~17 checks MISSING -- and a missing key reads as
    # *** "no failures". *** See
    # *** [[every-artefact-must-carry-the-same-three-keys]].
    #
    # *** AND `the_expect` MUST SAY WHAT WAS EXPECTED, NOT "it passes".
    # *** The detail is WHAT WAS GOT; the expectation is what the
    # *** number was compared AGAINST. *** A reader who cannot see the
    # *** threshold cannot tell how much margin there was.
    NOTES.append({"the_check": what,
                  "the_expect": (expect if expect is not None
                                 else "the check must hold"),
                  "the_got": detail,
                  "the_detail": detail,
                  "the_pass": bool(ok)})''')

CALLS = [
    ('''    say(worst < 1e-12, "the two copies of the_span_gap agree",
        "the worst difference %.2e mm" % worst)''',
     '''    say(worst < 1e-12, "the two copies of the_span_gap agree",
        "the worst difference %.2e mm" % worst,
        "the difference < 1e-12 mm")'''),

    ('''    say(arc_ok, "the core's arc is right on every drum",
        "" if arc_ok else "the checks below are VACUOUS")''',
     '''    say(arc_ok, "the core's arc is right on every drum",
        "" if arc_ok else "the checks below are VACUOUS",
        "the arc is right on EVERY drum")'''),

    ('''    say(inter_ok, "the core never touches the bore",
        "" if inter_ok else "there is an intrusion")''',
     '''    say(inter_ok, "the core never touches the bore",
        "" if inter_ok else "there is an intrusion",
        "0 mm^3 of intrusion at every drum")'''),

    ('''    say(ctrl_ok, "the NEGATIVE CONTROL fired on every drum",
        "" if ctrl_ok else "the test is BROKEN")''',
     '''    say(ctrl_ok, "the NEGATIVE CONTROL fired on every drum",
        "" if ctrl_ok else "the test is BROKEN",
        "the control fires at EVERY drum")'''),

    ('''    say(one_ok, "every drum is ONE solid",
        "" if one_ok else "the bore split the drum")''',
     '''    say(one_ok, "every drum is ONE solid",
        "" if one_ok else "the bore split the drum",
        "1 solid per drum")'''),

    ('''    say(law_ok, "the bore's law clears the true envelope",
        "" if law_ok else "the law is optimistic")''',
     '''    say(law_ok, "the bore's law clears the true envelope",
        "" if law_ok else "the law is optimistic",
        "the envelope is inside the bore at every drum")'''),

    ('''    say(worst < 1e-9, "every joint turns exactly 30 deg",
        "the worst error %.2e deg" % worst)''',
     '''    say(worst < 1e-9, "every joint turns exactly 30 deg",
        "the worst error %.2e deg" % worst,
        "the error < 1e-9 deg at every joint")'''),

    ('''    say(worst < 1e-9, "the arc's axial advance is the drum plus the gap",
        "the worst error %.2e mm" % worst)''',
     '''    say(worst < 1e-9, "the arc's axial advance is the drum plus the gap",
        "the worst error %.2e mm" % worst,
        "the error < 1e-9 mm at every joint")'''),

    ('''    say(worst < 1e-9, "the departure is 0 at the bond and the sag at the far",
        "the worst error %.2e mm" % worst)''',
     '''    say(worst < 1e-9, "the departure is 0 at the bond and the sag at the far",
        "the worst error %.2e mm" % worst,
        "the error < 1e-9 mm at every drum")'''),

    ('''        say(False, "the drums never touch in the curled state",
            "%d of the %d booleans FAILED -- the interference was NOT "
            "measured" % (n_nan, len(all_vals)))''',
     '''        say(False, "the drums never touch in the curled state",
            "%d of the %d booleans FAILED -- the interference was NOT "
            "measured" % (n_nan, len(all_vals)),
            "0 mm^3, and every boolean must have SUCCEEDED")'''),

    ('''        say(worst < 1e-6, "the drums never touch in the curled state",
            "the worst %.6f mm3 (the joint %d, the roll %.0f deg)"
            % (worst, worst_j, worst_roll))''',
     '''        say(worst < 1e-6, "the drums never touch in the curled state",
            "the worst %.6f mm3 (the joint %d, the roll %.0f deg)"
            % (worst, worst_j, worst_roll),
            "0 mm^3 over every joint and every roll")'''),

    ('''    say(ctrl_ok, "the NEGATIVE CONTROL fired at every joint",
        "the smallest control %.4f mm3 (the joint flattened)" % ctrl_worst)''',
     '''    say(ctrl_ok, "the NEGATIVE CONTROL fired at every joint",
        "the smallest control %.4f mm3 (the joint flattened)" % ctrl_worst,
        "the control fires at EVERY joint")'''),

    ('''    say(not crit_bad,
        "the criterion agrees: no joint overlaps",
        "" if not crit_bad else "the criterion says OVERLAP at %s"
        % crit_bad)''',
     '''    say(not crit_bad,
        "the criterion agrees: no joint overlaps",
        "" if not crit_bad else "the criterion says OVERLAP at %s"
        % crit_bad,
        "the criterion reports no overlap at any joint")'''),

    ('''    say(bool(pre_bad),
        "the criterion's NEGATIVE CONTROL fired on the pre-fix faces",
        "the criterion says OVERLAP at %d of the %d joints" % (len(pre_bad), n - 1)
        if pre_bad else "*** THE CRITERION NEVER FIRES ***")''',
     '''    say(bool(pre_bad),
        "the criterion's NEGATIVE CONTROL fired on the pre-fix faces",
        "the criterion says OVERLAP at %d of the %d joints" % (len(pre_bad), n - 1)
        if pre_bad else "*** THE CRITERION NEVER FIRES ***",
        "the criterion MUST fire on the pre-fix faces")'''),

    ('''    say(worst_sigma < STRENGTH, "the core's stress is under TPU's strength",
        "the worst %.3f MPa (the unit %d) against %.1f"
        % (worst_sigma, worst_j, STRENGTH))''',
     '''    say(worst_sigma < STRENGTH, "the core's stress is under TPU's strength",
        "the worst %.3f MPa (the unit %d) against %.1f"
        % (worst_sigma, worst_j, STRENGTH),
        "the stress < %.1f MPa" % STRENGTH)'''),

    ('''    say(abs(lay.length_mm - 1000.0) < 1e-6, "the arm is 1000 mm long",
        "%.6f mm" % lay.length_mm)''',
     '''    say(abs(lay.length_mm - 1000.0) < 1e-6, "the arm is 1000 mm long",
        "%.6f mm" % lay.length_mm,
        "1000 mm within 1e-6 mm")'''),

    ('''    say(load <= 1.0 + 1e-6, "the motor's torque covers the root's tension",
        "the load %.4f N against %.4f N (%.1f %%)"
        % (t_root, t_max, 100.0 * load))''',
     '''    say(load <= 1.0 + 1e-6, "the motor's torque covers the root's tension",
        "the load %.4f N against %.4f N (%.1f %%)"
        % (t_root, t_max, 100.0 * load),
        "the load <= 100 % of the motor's usable torque")'''),
]

for old, new in CALLS:
    rep(old, new)

io.open(P, 'w', encoding='utf-8', newline='').write(src)
print('the verify now carries the_expect and the_got on every check')
