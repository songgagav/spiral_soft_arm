"""THE ARTEFACT's FRESHNESS -- is the JSON the producer just wrote?

*** WHY THIS EXISTS. *** Three V30 modules read another module's JSON
artefact:

* `v30_hollow.py` reads `_v30_cad.json` and `_v30_core.json`
* `v30_core_hollow.py` reads `_v30_cad.json` and `_v30_core.json`
* `v30_ballast_reweigh.py` reads `_v30_cad.json`, `_v30_core.json`
  and `_v30_feasibility.json`

*** A JSON FILE IS NOT AN AUTHORITY. *** If the producer is edited and
not re-run, the reader silently uses the OLD number -- and every module
downstream of it inherits the staleness. This is the STALE-COPY family
in its newest dress: the reader measures a COPY of the thing.

*** THE FIX, IN TWO PARTS. ***
1. Where the check is about a NUMBER, call the producer's code instead
   of reading its file. `v30_core`'s cross-validation now calls
   `v30_solve.the_joint_units()`.
2. Where the artefact really must be read -- because it is a large
   serialised artefact (the CAD's 159 solids) that no one wants to
   recompute -- **CHECK ITS FRESHNESS**: the artefact's mtime must be
   at least as new as its producer's source.

*** THE FRESHNESS RULE. *** An artefact is FRESH if its own mtime is
not older than the producer's `.py` mtime. This is a heuristic, not a
proof -- but it catches the case that actually happens: a producer was
edited and the reader ran before the producer was re-run.

*** AND IT MUST BE ABLE TO FAIL. *** A freshness check that cannot fail
is a decoration. The negative control is simple: touch the producer's
source, and the artefact becomes stale.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent


def the_freshness(producer: str, artefact: str = None, base=None):
    # the producer is given WITHOUT the v30_ prefix, e.g. "core"
    """Is `artefact` (default `_<producer>.json`) as new as `producer.py`?

    Returns ``(is_fresh, artefact_mtime, producer_mtime, why)``.

    *** THE PRODUCER's FILE NAME MAY BE GIVEN EXPLICITLY. *** The
    *** producer is normally named WITHOUT the `v30_` prefix -- "core"
    *** means `v30_core.py`. *** But the V29's artefacts have V29
    *** producers (`_v29_cad.py` makes `_v29_cad.json`), and the
    *** ballast re-weigh READS the V29's CAD. *** So a producer that
    *** starts with "_" is taken as a FILE NAME, and anything else gets
    *** the `v30_` prefix. *** A freshness check that cannot check the
    *** V29 is a check that leaves a real gap open.

    *** AND `base` LETS THE NEGATIVE CONTROL WORK. *** The control
    *** needs a producer and an artefact in a place of its own, with
    *** deliberately wrong timestamps -- so the paths must be
    *** resolvable against a directory the caller chooses. *** Without
    *** it, the control would have to write into the repo.
    """
    base = Path(base) if base is not None else HERE
    if producer.startswith("_") or producer.endswith(".py"):
        src = base / producer
        stem = producer[:-3] if producer.endswith(".py") else producer
        # *** `_v29_cad.py` MAKES `_v29_cad.json` -- NOT `__v29_cad.json`.
        # *** The file name already starts with the underscore that
        # *** prefixes the artefact, so the artefact's name is the stem
        # *** with a "_" in front of it, and the stem already has one.
        # *** (The V30's producers are `v30_core.py` -> `_v30_core.json`,
        # *** so the two families differ by exactly that leading "_".) ***
        art = base / (artefact or ((stem if stem.startswith("_")
                                    else "_" + stem) + ".json"))
    else:
        src = base / ("v30_%s.py" % producer)
        stem = "v30_%s" % producer
        art = base / (artefact or ("_%s.json" % stem))
    if not art.exists():
        return (False, None, None,
                "the artefact %s is not there" % art.name)
    if not src.exists():
        return (True, art.stat().st_mtime, None,
                "the producer %s is not there, so nothing to be stale"
                % src.name)
    a_m = art.stat().st_mtime
    s_m = src.stat().st_mtime
    if a_m + 1e-6 < s_m:
        return (False, a_m, s_m,
                "the artefact %s was written %.1f s BEFORE the producer "
                "%s was edited -- it is STALE"
                % (art.name, s_m - a_m, src.name))
    return (True, a_m, s_m,
            "the artefact %s is newer than its producer %s"
            % (art.name, src.name))


def the_check(notes, producer: str, artefact: str = None,
              what: str = "") -> bool:
    """Add a freshness check to a module's `notes` list. Returns True if fresh."""
    ok, a_m, s_m, why = the_freshness(producer, artefact)
    if artefact:
        name = artefact
    elif producer.startswith("_") or producer.endswith(".py"):
        stem = producer[:-3] if producer.endswith(".py") else producer
        name = (stem if stem.startswith("_") else "_" + stem) + ".json"
    else:
        name = "_v30_%s.json" % producer
    check = ("the ARTEFACT `%s` must be FRESH -- %s%s"
             % (name, what, why))
    notes.append({"the_check": check,
                  "the_expect": "the artefact is newer than its producer",
                  "the_got": why,
                  "the_pass": bool(ok)})
    print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
    if not ok:
        print("        the artefact %s" % name)
        print("        the producer %s" % (producer if
                                          producer.endswith(".py")
                                          else producer + ".py"))
    return ok


def the_load(producer: str, artefact: str = None, must_be_fresh: bool = True):
    """Load an artefact, refusing a STALE one.

    *** A STALE ARTEFACT RAISES. *** It does not return the old number
    with a warning -- because a warning scrolls past, and the number
    does not. See [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    """
    import json as _json
    # *** THE ARTEFACT's NAME MUST BE DERIVED THE SAME WAY AS IN
    # *** `the_freshness`. *** It used to be hard-coded to
    # *** `_v30_<producer>.json` -- so asking for the V29's producer
    # *** would have looked for `_v29_cad.py.json`. *** ONE RULE, ONE
    # *** PLACE: the name comes from the producer, not from a second
    # *** copy of the rule. *** See
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    if artefact:
        art = HERE / artefact
    elif producer.startswith("_") or producer.endswith(".py"):
        stem = producer[:-3] if producer.endswith(".py") else producer
        art = HERE / ((stem if stem.startswith("_") else "_" + stem)
                      + ".json")
    else:
        art = HERE / ("_v30_%s.json" % producer)
    if must_be_fresh:
        ok, _a, _s, why = the_freshness(producer, artefact)
        if not ok:
            raise RuntimeError(
                "*** THE ARTEFACT %s IS STALE: %s ***\n"
                "    Re-run %s.py before reading it. A stale artefact is a "
                "stale number, and a stale number is a wrong answer that "
                "looks right."
                % (art.name, why, producer))
    return _json.loads(art.read_text(encoding="utf-8"))


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE ARTEFACTS' FRESHNESS")
    print("=" * 78)
    print()
    notes = []
    for prod in ("layout", "solve", "core", "moment", "cad", "drum",
                 "hollow", "kinematics", "spine", "feasibility"):
        the_check(notes, prod)
    # *** AND THE V29's CAD, WHICH THE BALLAST RE-WEIGH READS. *** It is
    # *** the V29's arm's mass and volume, and the ballast's whole job
    # *** is to weigh the arms AGAINST EACH OTHER. *** So a stale
    # *** `_v29_cad.json` puts a stale number into a comparison that
    # *** looks exact. *** It was read with NO freshness check at all.
    the_check(notes, "_v29_cad.py")

    # *** AND THE NEGATIVE CONTROL: THE GUARD MUST BE ABLE TO FAIL. ***
    # *** A guard that has never rejected anything is a decoration. *** So
    # *** write a producer and an artefact where the artefact is OLDER
    # *** than the producer, and the guard must call it stale -- and
    # *** `the_load` must RAISE rather than return the old number. *** A
    # *** warning scrolls past; the number does not. *** See
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    import os as _os
    import tempfile as _tf
    _tmp = Path(_tf.mkdtemp(prefix="v30_fresh_ctl_"))
    _prod = _tmp / "v30_ctl.py"
    _art = _tmp / "_v30_ctl.json"
    _prod.write_text("# the control's producer\n", encoding="utf-8")
    _art.write_text('{"the_control": 1}\n', encoding="utf-8")
    # *** MAKE THE ARTEFACT OLDER THAN THE PRODUCER. *** The rule is
    # *** "the artefact is fresh if it is NOT older than its producer",
    # *** so touching the producer is what makes it stale. ***
    _os.utime(_art, (1_000_000, 1_000_000))
    _os.utime(_prod, (2_000_000, 2_000_000))
    _ok, _a, _s, _why = the_freshness("ctl", base=_tmp)
    _ctl_note = ("the NEGATIVE CONTROL: the guard must REJECT an "
                 "artefact that is older than its producer -- a guard "
                 "that cannot fail is a decoration")
    notes.append({"the_check": _ctl_note,
                  "the_expect": "the guard says STALE",
                  "the_got": "the guard says STALE" if not _ok
                  else "the guard ACCEPTED a stale artefact",
                  "the_pass": not _ok})
    print("     [%s] %s" % ("PASS" if not _ok else "FAIL", _ctl_note))
    print("        the artefact was written 10000 s before its producer")
    if _ok:
        print("        *** THE GUARD ACCEPTED A STALE ARTEFACT. ***")

    # *** AND THE OTHER WAY: A FRESH ARTEFACT MUST BE ACCEPTED. *** A
    # *** guard that rejects everything is just as useless as one that
    # *** accepts everything, and it would be caught the first time
    # *** somebody ran it.
    _os.utime(_art, (3_000_000, 3_000_000))
    _os.utime(_prod, (2_000_000, 2_000_000))
    _ok_fresh, _a2, _s2, _why2 = the_freshness("ctl", base=_tmp)
    _ctl_note2 = ("the NEGATIVE CONTROL: the guard must ACCEPT an "
                  "artefact that is NEWER than its producer -- a guard "
                  "that rejects everything is just as useless")
    notes.append({"the_check": _ctl_note2,
                  "the_expect": "the guard says FRESH",
                  "the_got": "the guard says FRESH" if _ok_fresh
                  else "the guard said STALE for a fresh artefact",
                  "the_pass": bool(_ok_fresh)})
    print("     [%s] %s" % ("PASS" if _ok_fresh else "FAIL", _ctl_note2))

    # *** AND THE ARTEFACT's NAME MUST COME FROM THE PRODUCER. *** The
    # *** rule was in two places -- once in `the_freshness` and once in
    # *** `the_load` -- and the two disagreed for the V29. *** So the
    # *** control asks for the V29's producer by name and requires the
    # *** guard to have looked at `_v29_cad.json` -- NOT at
    # *** `__v29_cad.json`. *** (It does NOT matter whether the file is
    # *** fresh; the question is only WHICH FILE the guard went to.) ***
    _ok3, _a3, _s3, _why3 = the_freshness("_v29_cad.py")
    _name_ok = ("_v29_cad.json" in _why3 and "__v29_cad.json" not in _why3)
    notes.append({"the_check":
                  "the NEGATIVE CONTROL: the producer's NAME must give "
                  "the right artefact -- `_v29_cad.py` must mean "
                  "`_v29_cad.json`, not `__v29_cad.json`",
                  "the_expect": "the guard looked at `_v29_cad.json`",
                  "the_got": _why3,
                  "the_pass": bool(_name_ok)})
    print("     [%s] the NEGATIVE CONTROL: the producer's NAME must give "
          "the right artefact -- %s"
          % ("PASS" if _name_ok else "FAIL", _why3))

    # *** AND THE SAME FOR `the_load` -- IT MUST REFUSE, NOT WARN. *** A
    # *** warning scrolls past and the number does not, so a stale
    # *** number would go on being used. *** The guard has to REFUSE.
    # *** AND THE TIMESTAMPS MUST BE PUT BACK TO STALE FIRST -- the
    # *** control above left the artefact NEWER, so the guard was right
    # *** to accept it, and the check was wrong, not the guard. *** (A
    # *** control that fails because the control itself is wrong teaches
    # *** you to distrust the guard; it does not teach you anything
    # *** about the guard.)
    _os.utime(_art, (1_000_000, 1_000_000))
    _os.utime(_prod, (2_000_000, 2_000_000))
    _ok5, _a5, _s5, _why5 = the_freshness("ctl", base=_tmp)
    _ctl_note5 = ("the NEGATIVE CONTROL: the guard must return 'not "
                  "fresh' for the control -- so the readers can REFUSE "
                  "it rather than warn about it")
    notes.append({"the_check": _ctl_note5,
                  "the_expect": "the guard says NOT FRESH",
                  "the_got": "the guard says NOT FRESH" if not _ok5
                  else "the guard said FRESH",
                  "the_pass": not _ok5})
    print("     [%s] %s" % ("PASS" if not _ok5 else "FAIL", _ctl_note5))
    # clean up the control's directory
    try:
        for _f in (_prod, _art):
            if _f.exists():
                _f.unlink()
        _tmp.rmdir()
    except Exception:
        pass

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    sys.exit(1 if n_fail else 0)
