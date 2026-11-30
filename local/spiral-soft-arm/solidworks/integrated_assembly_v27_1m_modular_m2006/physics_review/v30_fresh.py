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


def the_freshness(producer: str, artefact: str = None):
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
    """
    if producer.startswith("_") or producer.endswith(".py"):
        src = HERE / producer
        stem = producer[:-3] if producer.endswith(".py") else producer
        # *** `_v29_cad.py` MAKES `_v29_cad.json` -- NOT `__v29_cad.json`.
        # *** The file name already starts with the underscore that
        # *** prefixes the artefact, so the artefact's name is the stem
        # *** with a "_" in front of it, and the stem already has one.
        # *** (The V30's producers are `v30_core.py` -> `_v30_core.json`,
        # *** so the two families differ by exactly that leading "_".) ***
        art = HERE / (artefact or ((stem if stem.startswith("_")
                                    else "_" + stem) + ".json"))
    else:
        src = HERE / ("v30_%s.py" % producer)
        stem = "v30_%s" % producer
        art = HERE / (artefact or ("_%s.json" % stem))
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
                "the artefact was written %.1f s BEFORE the producer was "
                "edited -- it is STALE" % (s_m - a_m))
    return (True, a_m, s_m, "the artefact is newer than its producer")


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
    art = HERE / (artefact or ("_v30_%s.json" % producer))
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
    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    sys.exit(1 if n_fail else 0)
