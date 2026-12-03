"""PATCH 3: THE CACHE's VERSION, AND THE CHECK THAT WOULD HAVE CAUGHT
THE SPLIT DRUM.

*** (2026-12-01) *** TWO THINGS. ***

*** ONE: THE CACHE's VERSION STILL SAID "19u-1800mm". *** The design
*** point moved to 52 units / 2600 mm, and the version string was never
*** updated -- so a cache stamped with the OLD name would be ACCEPTED.
*** The version is bumped to name the design point AND the law. *** See
*** [[a-stale-cache-hides-the-fix-it-was-built-by]].

*** TWO: THE CHECK THAT WAS MISSING. *** The layout's self-check
*** compared the bore with the drum's OUTER RADIUS ("the core fits in
*** every drum") -- but the drum's ROOT CONE necks down to
*** `bore + END_WALL`, and the bore's radius at that cone is what
*** shears it off. *** So the check must compare the bore with the
*** PROFILE, at every station of every drum. *** That is the check
*** that would have caught the split drum at the LAYOUT stage, where
*** the fix is cheap, instead of at the CAD stage, where it is a
*** 48 mm^3 sliver. *** See
*** [[the-bore-law-was-sized-for-the-core-straight]].

*** *** AND THE CHECK MUST FIRE ON THE OLD LAW, *** or it is not a
*** check. *** So it is run against the mid law as well, and the
*** negative control must show the mid law failing. *** See
*** [[a-check-that-cannot-fail-is-not-a-check]].
"""
import io

P = "v30_layout.py"
src = io.open(P, "r", encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in src else "\n"


def rep(old, new):
    global src
    o = old.replace("\n", nl)
    n = new.replace("\n", nl)
    assert o in src, "NOT FOUND: " + old[:100]
    assert src.count(o) == 1, "NOT UNIQUE: " + old[:100]
    src = src.replace(o, n, 1)


# ---- 1. the cache's version ----
rep('''THE_CACHE_VERSION = "2026-12-01-design-point-19u-1800mm-95A"''',
    '''THE_CACHE_VERSION = "2026-12-01-design-point-52u-2600mm-95A-bore-by-containment"''')

# ---- 2. the check: the bore vs the PROFILE, at every station ----
rep('''    # the negative control
    _root_i = lay.unit_count - 1''',
    '''    # *** THE BORE vs THE PROFILE, AT EVERY STATION. *** (2026-12-01)
    # *** THIS IS THE CHECK THAT WAS MISSING, AND ITS ABSENCE IS WHY
    # *** THE DRUM 50 SPLIT. *** The check above compares the bore with
    # *** the drum's OUTER RADIUS -- but the drum's ROOT CONE necks
    # *** down to `bore + END_WALL`, and the bore's radius AT THAT
    # *** CONE is what shears it off. *** So the bore must clear the
    # *** PROFILE at every station, not just the outer radius.
    # *** See [[the-bore-law-was-sized-for-the-core-straight]].
    _bad = []
    _worst_prof = 1e9
    _worst_prof_j = -1
    for j in range(n):
        u = lay.unit(j)
        for xl in u.stations():
            _x = u.x_start + xl
            _rb = lay.bore_radius_at(_x)
            _prof = u.outer_radius(xl)
            _slack = _prof - _rb
            if _slack < _worst_prof:
                _worst_prof = _slack
                _worst_prof_j = j
            if _slack < 0.0:
                _bad.append((j, xl, _rb, _prof, _slack))
    add("the bore must clear the PROFILE at every station -- the drum's "
        "root cone necks down to `bore + END_WALL`, and the bore's "
        "radius there is what shears the drum off",
        "0 stations with the bore outside the profile",
        "%d station(s) outside; the worst slack %.6f mm (at the unit %d)"
        % (len(_bad), _worst_prof, _worst_prof_j), not _bad)
    print("     [%s] the bore clears the PROFILE at every station"
          % ("PASS" if not _bad else "FAIL"))
    print("           the worst slack %.6f mm (at the unit %d)"
          % (_worst_prof, _worst_prof_j))
    for (j, xl, rb, prof, sl) in _bad[:6]:
        print("           the unit %d at x_local %.4f: the bore %.4f mm "
              "vs the profile %.4f mm -- short by %.4f mm"
              % (j, xl, rb, prof, -sl))

    # *** THE NEGATIVE CONTROL FOR THAT CHECK: *** the OLD law -- the
    # *** one that found the unit by its MID -- must FAIL it. *** If it
    # *** passes, the check cannot fail and is not a check. *** See
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    _ctrl_bad = 0
    for j in range(n):
        u = lay.unit(j)
        for xl in u.stations():
            _x = u.x_start + xl
            _rb = the_bore_at(_x, [uu.mid for uu in lay.units],
                              [lay.core_radius_at(uu.mid) for uu in lay.units],
                              sags, angles, None)
            if u.outer_radius(xl) - _rb < 0.0:
                _ctrl_bad += 1
    add("*** THE NEGATIVE CONTROL: *** the OLD law (the unit found by "
        "its MID) must FAIL the profile check -- if it passes, the "
        "check cannot fail",
        "the old law breaks the profile at >= 1 station",
        "the old law breaks it at %d station(s)" % _ctrl_bad,
        _ctrl_bad > 0)
    print("     [%s] the NEGATIVE CONTROL (the old mid law): it breaks "
          "the profile at %d station(s)"
          % ("PASS" if _ctrl_bad > 0 else "FAIL", _ctrl_bad))

    # the negative control
    _root_i = lay.unit_count - 1''')

io.open(P, "w", encoding="utf-8", newline="").write(src)
print("patched the version and the check")
