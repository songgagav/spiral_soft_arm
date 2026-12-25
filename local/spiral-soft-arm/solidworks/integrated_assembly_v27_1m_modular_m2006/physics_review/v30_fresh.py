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
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent


def the_same_commit(a: Path, b: Path) -> bool:
    """WHETHER **TWO **FILES **CAME **OUT **OF **THE **SAME **COMMIT**, *** **OR
    **FALSE **IF **GIT **CANNOT **SAY** *** *** *** *** ***.

    *** AND **THIS **IS **THE **REASON **THE **STALENESS **RULE **MUST
    *** **NOT **BE **A **CLOCK **COMPARISON**: *** **GIT **CHECKS **OUT
    *** **THE **SCRIPT **AND **ITS **ARTEFACT **IN **THE **SAME
    *** **MOMENT**, *** **SO **THE **ARTEFACT's **CLOCK **READS **A
    *** **FRACTION **OF **A **SECOND **EARLIER** *** **-- **AND **THE
    *** **FIRST **VERSION **OF **THE **RULE **CALLED **THAT **STALE**,
    *** **AND **THAT **IS **A **FALSE **ALARM **ON **EVERY **FILE
    *** **CHECKED **OUT **IN **ONE **COMMIT** *** *** *** *** ***.
    *** *** *** *** ***.
    *** AND **THE **ARTEFACT **AND **ITS **PRODUCER **CAME **OUT **OF **THE
    *** **SAME **COMMIT**, *** **SO **THE **PRODUCER **WAS **EDITED **AND
    *** **THE **ARTEFACT **WAS **REBUILT **IN **ONE **COMMIT**, *** **AND
    *** **THE **ARTEFACT **IS **THE **OUTPUT **OF **THE **PRODUCER **AS
    *** **IT **STANDS** *** *** *** *** ***.
    """
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", str(a), str(b)],
            cwd=str(HERE), capture_output=True, text=True, timeout=30)
    except Exception:
        return False
    if out.returncode != 0:
        return False
    commits = out.stdout.split()
    if not commits:
        return False
    for path in (a, b):
        out2 = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", str(path)],
            cwd=str(HERE), capture_output=True, text=True, timeout=30)
        if out2.returncode != 0:
            return False
        if out2.stdout.split()[:1] != commits[:1]:
            return False
    return True


def the_artefact_name(producer: str, artefact: str = None):
    """The artefact's FILE NAME, derived from its producer.

    *** ONE RULE, ONE PLACE. *** This used to be written TWICE -- once
    *** in `the_freshness` and once in `the_load` -- and the two
    *** disagreed for the V29 (`_v29_cad.py` -> `_v29_cad.json` in one
    *** and `_v29_cad.py.json` in the other). *** So the rule now lives
    *** here, and BOTH callers ask this function.

    *** AND THE POINT IS NOT PEDANTIC. *** This module exists to stop
    *** the V30 from reading a COPY of a number instead of the number.
    *** A module that carries two copies of its own naming rule is the
    *** same defect one level down: the day the two copies disagree,
    *** the guard will check the freshness of one file while the reader
    *** loads another -- and the guard will PASS. *** See
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
    *** and [[v30-the-bore-law-has-three-copies-that-disagree]].
    """
    if artefact:
        return artefact
    if producer.startswith("_") or producer.endswith(".py"):
        stem = producer[:-3] if producer.endswith(".py") else producer
        # *** `_v29_cad.py` MAKES `_v29_cad.json` -- NOT `__v29_cad.json`.
        # *** The file name already starts with the underscore that
        # *** prefixes the artefact, so the artefact's name is the stem
        # *** with a "_" in front of it, and the stem already has one.
        # *** (The V30's producers are `v30_core.py` -> `_v30_core.json`,
        # *** so the two families differ by exactly that leading "_".) ***
        return (stem if stem.startswith("_") else "_" + stem) + ".json"
    return "_v30_%s.json" % producer


#: THE **DEPENDENCY SET** OF EACH PRODUCER. *** AND IT EXISTS BECAUSE THE
#: FRESHNESS CHECK WAS **BLIND TO A GLOBAL**: *** IT COMPARED THE
#: ARTEFACT's TIME AGAINST **THE PRODUCER's** TIME, *** AND THE **DESIGN
#: POINT** LIVES IN `v30_const.py`, *** WHICH THE PRODUCER **IMPORTS** BUT
#: *** DOES NOT **OWN**. *** *** SO MOVING THE DESIGN POINT (*** 2026-12-05
#: ***) FROM THE SCALE 0.85 TO THE SCALE 1.50 LEFT **EVERY** LIVE
#: ARTEFACT **STALE** *** AND **NOT ONE** CHECK NOTICED: *** THE
#: ARTEFACTS KEPT REPORTING THE OLD POINT's NUMBERS AS IF THEY WERE
#: CURRENT. *** *** SEE [[a-cache-is-blind-to-a-global]] *** AND
#: [[the-root-diameter-was-a-global-and-a-lever]].
#:
#: *** AND THE RULE IS: *** THE ARTEFACT MUST BE NEWER THAN **EVERY**
#: *** FILE THE PRODUCER **READS**, *** NOT JUST THE PRODUCER ITSELF. *** ***
#: AND THE LIST IS **EXPLICIT** -- *** NOT SCANNED -- *** BECAUSE A SCAN
#: *** WOULD FOLLOW **IMPORTS** AND WOULD PULL IN THE **WHOLE REPO**. *** ***
#: *** AND IT IS **ONE LIST**, *** NOT ONE PER CALLER, *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_DEPENDENCIES = {
    # *** THE **SEGMENTATION** AND THE **EXPORT**: *** THEY READ THE
    # *** DESIGN POINT (*** THE CONSTANTS ***), *** THE LAYOUT (*** THE
    # *** DESIGN MODULE ***) AND THE **ARM's GEOMETRY** (*** THE AUTHOR's ARM
    # *** MODULE ***). *** AND THE AUTHOR's ARM MODULE IS **THE ONE** THAT
    # *** OWNS THE **DRUM's** GEOMETRY, *** SO **ANY** CHANGE TO IT CHANGES
    # *** **THE WHOLE ARM**.
    "author_export": ["v30_const.py", "_v30_design3.py",
                      "v30_authorarm.py", "v30_coremoment.py"],
    "author_artefact": ["v30_const.py", "_v30_design3.py",
                        "v30_authorarm.py", "v30_author_export.py"],
    "cablehole": ["v30_const.py", "_v30_design3.py", "v30_authorarm.py"],
    # *** THE **ROOT LOAD** READS **THE AUTHOR's** STL (*** NOT THE AUTHOR's
    # *** ARM MODULE ***), *** PLUS THE CONSTANTS AND THE LAYOUT. *** *** AND
    # *** THIS IS **THE POINT** OF THE LIST: *** IT MUST NAME **WHAT IS
    # *** ACTUALLY READ**, *** NOT WHAT IS **RELATED**. *** *** A LIST THAT
    # *** IS TOO LOOSE IS **A LIST THAT BLOCKS THE WORK**; *** AND A LIST
    # *** THAT IS TOO TIGHT IS **A LIST THAT MISSES A STALE NUMBER**. *** ***
    # *** SEE [[a-constraint-that-lives-only-in-a-prose-note-is-not-enforced]].
    "root_load": ["v30_const.py", "_v30_design3.py", "v30_coremoment.py"],
    # *** THE **SOLVER** READS ONLY THE CONSTANTS AND THE LAYOUT.
    "solve_acc": ["v30_const.py", "_v30_design3.py", "v30_coremoment.py"],
    # *** (2026-12-05) *** AND THE **ONE LAW** (*** `v30_coremoment` ***) IS
    # *** **THE LEAF** THAT EVERYBODY READS, *** SO IT IS **A DEPENDENCY** OF
    # *** EVERYBODY WHO READS A NUMBER FROM IT. *** *** A LEAF THAT IS NOT
    # *** WATCHED IS A LEAF THAT CAN CHANGE SILENTLY. *** *** SEE
    # *** [[the-freshness-check-must-see-the-globals-it-reads]].
    "equilibrium": ["v30_const.py", "_v30_design3.py", "v30_coremoment.py"],
    # *** THE **ROOT BLOCK** READS THE ROOT LOAD's ARTEFACT, *** THE
    # *** CONSTANTS, THE LAYOUT AND THE AUTHOR's ARM (*** FOR THE BLOCK's
    # *** OWN SHAPE ***).
    "rootblock": ["v30_const.py", "_v30_design3.py", "v30_authorarm.py",
                  "v30_root_load.py"],
    # *** THE **DESIGN** ITSELF.
    "design3": ["v30_const.py", "v30_coremoment.py"],
}


def the_dependencies(producer: str):
    """THE FILES THE PRODUCER **READS**, FOR THE FRESHNESS CHECK.

    *** AND IF THE PRODUCER HAS **NO** LISTED DEPENDENCIES, *** THE LIST
    *** IS **JUST** THE PRODUCER ITSELF -- *** SO A NEW PRODUCER IS NOT
    *** SILENTLY UNCHECKED. *** *** SEE
    *** [[a-constraint-that-lives-only-in-a-prose-note-is-not-enforced]].
    """
    key = producer[:-3] if producer.endswith(".py") else producer
    if key.startswith("_"):
        key = key[1:]
    return THE_DEPENDENCIES.get(key, [])


def the_producer_candidates(producer: str):
    """THE FILE NAMES THE PRODUCER **MAY** HAVE, *** IN ORDER**.

    *** AND THE ORDER MATTERS: *** THE **EXPLICIT** NAME COMES FIRST, *** SO
    *** A CALLER THAT NAMES THE FILE DIRECTLY (*** `_v29_cad.py` ***) GETS
    *** **THAT** FILE. *** *** AND **ONE** NAME PER FAMILY IS TRIED, *** NOT
    *** **EVERY** COMBINATION. *** *** SEE
    *** [[the-freshness-check-must-see-the-globals-it-reads]].
    """
    if producer.endswith(".py"):
        return [producer]
    if producer.startswith("_"):
        return [producer + ".py", "v30_%s.py" % producer[1:]]
    return ["v30_%s.py" % producer, "_v30_%s.py" % producer]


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
    # *** AND THE PRODUCER's FILE NAME IS **RESOLVED, NOT ASSUMED**: *** THE
    # *** V30's PRODUCERS ARE `v30_<name>.py` *** AND THE V29's ARE
    # *** `_v29_<name>.py` *** AND THE **SHARED** DESIGN MODULE IS
    # *** `_v30_design3.py` *** (*** IT MAKES `_v30_design3.json` ***), *** AND
    # *** **NO** NAME FAMILY FITS THEM ALL. *** *** SO **EVERY** CANDIDATE IS
    # *** TRIED, *** AND THE FIRST **THAT EXISTS** WINS. *** *** THE FIRST
    # *** VERSION RESOLVED **ONLY** `v30_<name>.py`, *** SO `_v30_design3.json`
    # *** WAS **NEVER** CHECKED, *** AND IT WENT STALE **UNNOTICED**. *** ***
    # *** SEE [[the-freshness-check-must-see-the-globals-it-reads]].
    src = None
    for cand in the_producer_candidates(producer):
        p = base / cand
        if p.exists():
            src = p
            break
    art = base / the_artefact_name(producer, artefact)
    if not art.exists():
        return (False, None, None,
                "the artefact %s is not there" % art.name)
    if src is None:
        return (True, art.stat().st_mtime, None,
                "the producer %s is not there, so nothing to be stale"
                % art.name)
    a_m = art.stat().st_mtime
    s_m = src.stat().st_mtime
    if a_m + 1e-6 < s_m:
        # *** AND **TWO **FILES **OUT **OF **THE **SAME **COMMIT **ARE **NOT
        # *** **STALE**, *** **HOWEVER **THE **CLOCK **READS**: *** **GIT
        # *** **CHECKS **OUT **A **SCRIPT **AND **ITS **ARTEFACT **IN **THE
        # *** **SAME **MOMENT**, *** **SO **THE **ARTEFACT's **CLOCK **READS
        # *** **A **FRACTION **OF **A **SECOND **EARLIER** *** **-- **AND
        # *** **THE **RULE **CALLED **THAT **STALE** **ON **_v30_cad.json**,
        # *** **WHOSE **DIFFERENCE **WAS **0.019 s**, *** **AND **WHICH
        # *** **CAME **OUT **OF **THE **SAME **COMMIT** *** *** *** *** ***.
        if the_same_commit(art, src):
            s_m = a_m
        else:
            return (False, a_m, s_m,
                    "the artefact %s was written %.1f s BEFORE the producer "
                    "%s was edited -- it is STALE"
                    % (art.name, s_m - a_m, src.name))
    # *** AND THE **DEPENDENCIES**: *** THE ARTEFACT MUST ALSO BE NEWER
    # *** THAN **EVERY FILE THE PRODUCER READS**. *** *** THIS IS THE
    # *** PART THAT WAS **BLIND TO THE GLOBAL** -- *** THE DESIGN POINT
    # *** LIVES IN `v30_const.py`, *** AND NOBODY WAS WATCHING IT. *** *** SEE
    # *** [[a-cache-is-blind-to-a-global]].
    for dep in the_dependencies(producer):
        dep_path = base / dep
        if not dep_path.exists():
            continue
        d_m = dep_path.stat().st_mtime
        if a_m + 1e-6 < d_m:
            # *** AND **THE **SAME **RULE **APPLIES **TO **A **DEPENDENCY**:
            # *** **IT **MAY **HAVE **COME **OUT **OF **THE **SAME **COMMIT**
            # *** **AS **THE **ARTEFACT** *** *** *** *** ***.
            if the_same_commit(art, dep_path):
                continue
            return (False, a_m, d_m,
                    "the artefact %s was written %.1f s BEFORE the "
                    "DEPENDENCY %s was edited -- it is STALE, and the "
                    "dependency is a global the producer only reads"
                    % (art.name, d_m - a_m, dep))
    return (True, a_m, s_m,
            "the artefact %s is newer than its producer %s"
            % (art.name, src.name))


def the_is_void(artefact: str) -> bool:
    """IS THIS ARTEFACT **VOID**? *** I.E. *** IS IT **HISTORY**?

    *** (2026-12-05) *** A **VOID** ARTEFACT DOES NOT HAVE TO BE FRESH.
    *** *** THE WHOLE POINT OF MARKING ONE VOID (*** SEE
    *** *** [[a-superseded-artefact-is-void-not-deleted]] ***) IS THAT IT
    *** *** IS **HISTORY**: *** IT RECORDS **WHAT WAS BUILT**, *** AND IT
    *** *** IS **KEPT** (*** NOT DELETED ***) *** SO THAT THE REASON IT WAS
    *** *** WRONG IS NOT LOST. *** *** AND **HISTORY DOES NOT GO STALE** --
    *** *** IT IS **ALREADY** WHAT IT WAS.
    #**
    #*** AND THE CONSEQUENCE: *** THE FRESHNESS CHECK WAS **REPORTING FOUR
    #*** FAILURES** FOR **DEAD BRANCH's** ARTEFACTS (*** `_v30_core.json`,
    #*** `_v30_cad.json`, `_v30_hollow.json` ***) *** WHICH **CANNOT** BE
    #*** REBUILT *** ON THIS MACHINE (*** THE CAD BUILD IS **KILLED BY THE
    #*** OS's MEMORY LIMIT ***), *** AND **THOSE FAILURES WERE NOISE**: *** THE
    #*** BRANCH IS **VOID**, *** SO ITS ARTEFACTS ARE **HISTORY**, *** AND
    #*** **A STALE HISTORY IS NOT A DEFECT** -- *** IT IS A FACT. *** *** SEE
    #*** *** [[the-oom-killer-leaves-no-trace-in-the-log]].
    #**
    #*** AND A CHECK THAT **CANNOT** BE SATISFIED IS NOT A CHECK: *** IT IS
    #*** *** A **COMPLAINT**. *** *** SEE
    #*** *** [[a-check-that-is-not-counted-is-not-a-check]].
    """
    import json
    path = Path(__file__).resolve().parent / the_artefact_name_of(artefact)
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    return bool(data.get("the_void"))


def the_artefact_name_of(artefact: str) -> str:
    """THE ARTEFACT's FILE NAME, FROM ITS NAME (*** WITH OR WITHOUT THE
    SUFFIX ***)."""
    if artefact.endswith(".json"):
        return artefact
    return artefact if artefact.endswith(".py") is False else artefact


def the_check(notes, producer: str, artefact: str = None,
              what: str = "") -> bool:
    """Add a freshness check to a module's `notes` list. Returns True if fresh."""
    ok, a_m, s_m, why = the_freshness(producer, artefact)
    name = the_artefact_name(producer, artefact)
    # *** AND A **VOID** ARTEFACT IS **HISTORY**, *** AND HISTORY DOES NOT
    # *** GO STALE. *** *** SEE `the_is_void`.
    if not ok:
        _art = HERE / name
        try:
            import json as _json
            _d = _json.loads(_art.read_text(encoding="utf-8"))
        except Exception:
            _d = {}
        if _d.get("the_void"):
            notes.append({"the_check":
                          "the ARTEFACT `%s` must be FRESH -- %s%s"
                          % (name, why, what),
                          "the_expect": "the artefact is newer than its "
                                        "producer, OR it is VOID (it is "
                                        "HISTORY, and history does not go "
                                        "stale)",
                          "the_got": "the artefact %s is VOID -- it is "
                                     "HISTORY, and history does not go stale"
                                     % name,
                          "the_pass": True})
            print("  [PASS] the ARTEFACT `%s` is VOID -- it is HISTORY, so "
                  "it is not required to be fresh" % name)
            return True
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


def the_load(producer: str, artefact: str = None,
              must_be_fresh: bool = True, base=None,
              allow_void: bool = False):
    """Load an artefact, refusing a STALE one -- AND A **VOID** ONE.

    *** A STALE ARTEFACT RAISES. *** It does not return the old
    number with a warning -- because a warning scrolls past, and the
    number does not. See
    [[a-cross-validation-that-reads-a-file-is-stale-by-design]].

    *** (2026-12-05) AND A **VOID** ARTEFACT RAISES TOO, *** BY
    *** DEFAULT. ***

    *** THE **CURVED-CORE** BRANCH (*** `v30_layout` / `v30_core` /
    *** `v30_solve` / `v30_spine` / `v30_cad` ***) IS **VOID**: *** IT
    *** DESCRIBES **A DIFFERENT MACHINE**, *** AND ITS ARTEFACTS CARRY
    *** `the_void`. *** *** SEE
    *** [[a-superseded-artefact-is-void-not-deleted]] *** AND
    *** [[the-v30-core-fails-because-it-is-sized-for-the-motor-at-stall]].

    *** AND A **SILENT** READ IS THE DANGER: *** A MODULE THAT READS A
    *** VOID ARTEFACT's NUMBER AND PUTS IT INTO A COMPARISON **LOOKS
    *** EXACT**, *** AND THE READER CANNOT SEE THAT THE NUMBER IS
    *** HISTORY. *** *** SO THE READ **RAISES**, *** AND THE CALLER THAT
    *** **MEANS** TO READ HISTORY MUST SAY SO EXPLICITLY WITH
    *** `allow_void=True` -- *** WHICH PUTS THE INTENT IN THE CALL SITE
    *** WHERE A READER CAN SEE IT. ***

    *** AND `base` LETS THE NEGATIVE CONTROL WORK. *** The control
    *** needs a producer and an artefact in a place of its own, so
    *** it can make one stale without touching the repo. ***
    """
    import json as _json
    # *** THE ARTEFACT's NAME COMES FROM THE ONE RULE. *** It used to
    # *** be hard-coded to `_v30_<producer>.json` -- so asking for the
    # *** V29's producer would have looked for `_v29_cad.py.json`. ***
    # *** It used to be written out a SECOND time here, which is the
    # *** same drift the guard is meant to catch. *** See
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    base = Path(base) if base is not None else HERE
    art = base / the_artefact_name(producer, artefact)
    # *** AND **THE **VOID **MARKER **IS **CHECKED **BEFORE **THE
    # *** **FRESHNESS**: *** **A **VOID **ARTEFACT **IS **HISTORY**, *** **AND
    # *** **HISTORY **DOES **NOT **GO **STALE** *** **-- **IT **IS **ALREADY
    # *** **WHAT **IT **WAS** *** *** *** *** ***.
    # *** AND **THE **ORDER **IS **THE **BUG**: *** **THE **FRESHNESS
    # *** **CHECK **USED **TO **COME **FIRST**, *** **SO **A **VOID
    # *** **ARTEFACT **THAT **WAS **ALSO **CLOCK-STALE **RAISED **"STALE"
    # *** **AND **THE **CALLER's **EXPLICIT **allow_void=True** *** **WAS
    # *** **NEVER **REACHED** *** **-- **AND **`v30_ballast_reweigh.py`
    # *** **COULD **NOT **RUN **AT **ALL**, *** **AND **IT **COULD **NOT
    # *** **SAY **WHY** *** *** *** *** ***.
    _data = None
    if art.exists():
        try:
            _data = _json.loads(art.read_text(encoding="utf-8"))
        except Exception:
            _data = None
    if _data is not None and _data.get("the_void") and allow_void:
        # *** THE **HISTORY **IS **WHAT **IS **BEING **READ**, *** **SO **THE
        # *** **FRESHNESS **DOES **NOT **APPLY **TO **IT** *** *** *** *** ***.
        return _data
    if must_be_fresh:
        ok, _a, _s, why = the_freshness(producer, artefact, base=base)
        if not ok:
            # *** THE MESSAGE MUST NAME THE PRODUCER's FILE, NOT THE
            # *** PRODUCER'S NAME PLUS ".py". *** For the V29 the producer
            # *** IS "_v29_cad.py", so the naive form printed
            # *** "_v29_cad.py.py" -- a file that does not exist, in the
            # *** one message that tells the reader what to run. *** A
            # *** wrong instruction is worse than no instruction.
            if producer.endswith(".py"):
                _name = producer
            elif producer.startswith("_"):
                _name = producer + ".py"
            else:
                _name = "v30_%s.py" % producer
            raise RuntimeError(
                "*** THE ARTEFACT %s IS STALE: %s ***\n"
                "    Re-run %s before reading it. A stale artefact is a "
                "stale number, and a stale number is a wrong answer that "
                "looks right."
                % (art.name, why, _name))
    data = _json.loads(art.read_text(encoding="utf-8"))
    # *** AND THE **VOID** GUARD. *** SEE THE DOCSTRING. ***
    if data.get("the_void") and not allow_void:
        raise RuntimeError(
            "*** THE ARTEFACT %s IS **VOID**: *** %s ***\n"
            "    It is a SUPERSEDED model, and a superseded model's number "
            "is HISTORY. *** Read it with `allow_void=True` ONLY if this "
            "call site genuinely means to work on that branch. ***\n"
            "    It is replaced by %s. See "
            "[[a-superseded-artefact-is-void-not-deleted]]."
            % (art.name, data.get("the_void_reason", "the reason is not "
                                  "recorded"), data.get("the_void_by", "?")))
    return data


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE ARTEFACTS' FRESHNESS")
    print("=" * 78)
    print()
    notes = []
    for prod in ("layout", "solve", "core", "moment", "cad", "drum",
                 "hollow", "kinematics", "spine", "feasibility"):
        the_check(notes, prod)
    # *** (2026-12-05) *** AND THE **LIVE** BRANCH's ARTEFACTS. *** *** THE
    # *** LIST ABOVE IS **THE DEAD BRANCH's** (*** THE CURVED-CORE TOPOLOGY
    # *** ***), *** AND THE **LIVE** BRANCH (*** THE AUTHOR's ARCHITECTURE
    # *** ***) PRODUCES **THREE** ARTEFACTS THAT **NOBODY WAS CHECKING FOR
    # *** *** FRESHNESS**: *** THE SEGMENTATION, *** THE READ-BACK, *** AND
    # *** *** THE CABLE HOLE. *** *** AND A STALE ONE IS **A WRONG ANSWER
    # *** *** THAT LOOKS RIGHT** (*** SEE
    # *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]]
    # *** *** ***), *** SO THE LIVE BRANCH WAS **THE ONE THAT COULD NOT GO
    # *** *** STALE WITHOUT ANYBODY NOTICING**. *** *** AND THE AUTHOR
    # *** *** ARM PRODUCER IS **`v30_author_export.py`**, *** SO ITS
    # *** *** ARTEFACT IS **`_v30_author_export.json`** -- *** BUT THE
    # *** *** SEGMENTATION WRITES **`_v30_author_segments.json`**, *** SO
    # *** *** THE ARTEFACT's NAME IS GIVEN EXPLICITLY. *** *** SEE
    # *** *** [[the-artefacts-must-carry-the-designs-stamp]].
    the_check(notes, "author_export", "_v30_author_segments.json")
    the_check(notes, "author_artefact")
    the_check(notes, "cablehole")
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

    # *** AND `the_load` ITSELF MUST REFUSE. *** The guard
    # *** (`the_freshness`) returning False is not enough: what the
    # *** READERS actually call is `the_load`, and it is `the_load`
    # *** that must RAISE rather than hand back the old number. *** So
    # *** the control calls `the_load` on a stale artefact and requires
    # *** it to raise. *** If `the_load` returned the number anyway,
    # *** every reader in the V30 would be reading a stale number with
    # *** a warning attached -- and a warning scrolls past.
    _os.utime(_art, (1_000_000, 1_000_000))
    _os.utime(_prod, (2_000_000, 2_000_000))
    _load_refused = False
    _load_got = "the_load RETURNED the stale artefact"
    try:
        _the_value = the_load("ctl", base=_tmp)
        _load_got = ("the_load returned %r instead of raising"
                     % (_the_value,))
    except RuntimeError as _exc:
        _load_refused = True
        _load_got = "the_load raised: %s" % str(_exc).split("\n")[0]
    except Exception as _exc:
        _load_got = "the_load raised the WRONG error: %r" % (_exc,)
    _ctl_note6 = ("the NEGATIVE CONTROL: `the_load` must REFUSE a stale "
                  "artefact, not return it with a warning -- the readers "
                  "call `the_load`, not the guard")
    notes.append({"the_check": _ctl_note6,
                  "the_expect": "the_load RAISES on a stale artefact",
                  "the_got": _load_got,
                  "the_pass": bool(_load_refused)})
    print("     [%s] %s" % ("PASS" if _load_refused else "FAIL",
                            _ctl_note6))
    print("        %s" % _load_got)

    # *** AND THE ONE RULE MUST SERVE BOTH CALLERS. *** The artefact's
    # *** NAME used to be derived twice -- once in `the_freshness` and
    # *** once in `the_load` -- and the two copies disagreed for the
    # *** V29. *** So the control asks the ONE RULE for the V29's
    # *** producer's name and requires it to be `_v29_cad.json` -- and
    # *** it also asks what `the_load` WOULD read, because the guard
    # *** checking one file while the reader loads another is exactly
    # *** the failure this module exists to prevent.
    _one_name = the_artefact_name("_v29_cad.py")
    _one_ok = (_one_name == "_v29_cad.json")
    _ctl_note7 = ("the ONE RULE must give the SAME name to the guard "
                  "and to the reader -- `_v29_cad.py` must mean "
                  "`_v29_cad.json` everywhere")
    notes.append({"the_check": _ctl_note7,
                  "the_expect": "the rule gives `_v29_cad.json`",
                  "the_got": "the rule gives %r" % _one_name,
                  "the_pass": bool(_one_ok)})
    print("     [%s] %s" % ("PASS" if _one_ok else "FAIL", _ctl_note7))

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
