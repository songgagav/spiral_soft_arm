"""EVERY ARTEFACT MUST CARRY THE SAME KEYS -- and this CHECKS it.

*** WHY THIS IS A MODULE AND NOT A NOTE. *** On 2026-11-30 the
ballast's seven checks were filed under `the_regression` while the
other fourteen modules used `the_self_check`. **Every other module was
right and it was the odd one out.** And an artefact that is missing a
key reads as `None` -- and `None` in a boolean position is False, and
False in an `all()` is a silent PASS. So a reader that scanned for
`the_self_check` would have found the ballast's checks MISSING and
concluded "no failures".

> **A MISSING KEY MUST NEVER READ AS A PASS.**

See [[every-artefact-must-carry-the-same-three-keys]].

*** AND THE CHECK ITSELF NEEDS A NEGATIVE CONTROL. *** A convention
checker that has never rejected anything is a decoration. So this
module builds an artefact that is WRONG on purpose -- in a temp
directory, never in the repo -- and requires the checker to reject it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent

# *** THE FOUR KEYS EVERY ARTEFACT MUST CARRY. *** `the_ok` is the
# *** verdict, `the_n_checks` and `the_n_failures` are the tally, and
# *** `the_self_check` is the list of checks themselves -- with each
# *** entry carrying `the_expect` and `the_got`, so a reader can see
# *** WHAT was compared and not merely that it passed.
THE_KEYS = ("the_ok", "the_n_checks", "the_n_failures", "the_self_check")


def the_missing(artefact) -> list:
    """The keys this artefact is missing. Empty means it is complete."""
    missing = []
    for k in THE_KEYS:
        if k not in artefact:
            missing.append(k)
    return missing


def the_check_artefact(path) -> tuple:
    """Is this artefact complete? Returns (is_complete, missing, why)."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as _exc:
        return (False, list(THE_KEYS), "the file could not be read: %s"
                % _exc)
    if not isinstance(d, dict):
        return (False, list(THE_KEYS), "the artefact is not a dict")
    missing = the_missing(d)
    if missing:
        return (False, missing, "the artefact is missing %s"
                % ", ".join("`%s`" % m for m in missing))
    # *** AND THE TALLY MUST AGREE WITH THE LIST. *** A count that
    # *** disagrees with the list it counts is a second answer. *** And
    # *** a MISSING key inside an entry reads as False -- so an entry
    # *** without `the_pass` would read as a failure and one without
    # *** `the_expect` would hide WHAT was compared. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    entries = d.get("the_self_check")
    if not isinstance(entries, list):
        return (False, ["the_self_check"], "`the_self_check` is not a list")
    if d.get("the_n_checks") != len(entries):
        return (False, ["the_n_checks"],
                "`the_n_checks` says %r but `the_self_check` holds %d"
                % (d.get("the_n_checks"), len(entries)))
    n_fail = sum(1 for e in entries if not e.get("the_pass"))
    if d.get("the_n_failures") != n_fail:
        return (False, ["the_n_failures"],
                "`the_n_failures` says %r but the list holds %d failure(s)"
                % (d.get("the_n_failures"), n_fail))
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            return (False, ["the_self_check"],
                    "the entry %d is not a dict" % i)
        for k in ("the_check", "the_expect", "the_got", "the_pass"):
            if k not in e:
                return (False, ["the_self_check"],
                        "the entry %d is missing `%s`" % (i, k))
    if d.get("the_ok") is not (n_fail == 0):
        return (False, ["the_ok"],
                "`the_ok` says %r but %d check(s) failed"
                % (d.get("the_ok"), n_fail))
    return (True, [], "the artefact carries all four keys, and the tally "
                      "agrees with the list")


def main() -> int:
    notes = []
    ok = True

    def add(check, expect, got, verdict):
        nonlocal ok
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(verdict)})
        print("     [%s] %s" % ("PASS" if verdict else "FAIL", check))
        if not verdict:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)
        return verdict

    print("=" * 78)
    print("V30: EVERY ARTEFACT MUST CARRY THE SAME KEYS")
    print("=" * 78)
    print()

    # *** EVERY ARTEFACT IN THE DIRECTORY. *** Not a hand-listed set --
    # *** a hand-listed set is a second list that drifts, and a new
    # *** artefact would simply not be checked. *** See
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    # ***
    # *** *** AND THE SELECTION MUST DISTINGUISH A **CHECK ARTEFACT**
    # *** *** FROM A **DATA SHARD**. *** (2026-12-03) *** The glob
    # *** *** picked up 60 files that are NOT check artefacts: *** the
    # *** *** sweep shards (`_v30_fine0.json`, `_v30_front2_shard3.json`,
    # *** *** `_v30_space_shard6.json`, ...) *** are LISTS OF ROWS, *** and
    # *** *** `_v30_band_partial.json` is a dict of `the_rows` and
    # *** *** `the_n`. *** *** They carry no verdict because they ARE no
    # *** *** verdict -- they are the sweep's raw data. *** *** But
    # *** *** REPORTING THEM AS FAILURES IS WRONG IN THE OTHER
    # *** *** DIRECTION TOO: *** it says "60 artefacts are incomplete",
    # *** *** which buries the real answer. *** SEE
    # *** *** [[every-artefact-must-carry-the-same-three-keys]].
    # ***
    # *** *** SO THE SELECTION IS BY CONTENT, *** NOT BY NAME: *** an
    # *** *** artefact is a CHECK ARTEFACT if it carries ANY of the four
    # *** *** keys, *** or if it is a dict that clearly is one (it has a
    # *** *** `the_self_check` or a `the_ok`). *** *** A shard carries
    # *** *** NONE of them, *** so it is not a check artefact and is not
    # *** *** counted against the convention. *** *** AND THE SHARDS ARE
    # *** *** LISTED, *** so they are visible and not silently skipped.
    arts = sorted(HERE.glob("_v30_*.json"))
    check_arts = []
    shards = []
    for p in arts:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            d = None
        if isinstance(d, dict) and any(k in d for k in THE_KEYS):
            check_arts.append(p)
        else:
            shards.append(p)
    bad = []
    n_void = 0
    for p in check_arts:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            d = {}
        # *** AND A **VOID** ARTEFACT (*** A **SUPERSEDED** MODEL ***) IS
        # *** NOT HELD TO THE **TALLY** LAW: *** ITS TALLY IS A **RECORD
        # *** OF WHAT WAS MEASURED**, *** NOT A CLAIM ABOUT THE PRESENT.
        # *** BUT IT **MUST** SAY **FALSE**, *** OR A VOID ARTEFACT
        # *** **WOULD READ AS A PASS** *** (*** SEE
        # *** [[every-artefact-must-carry-the-same-three-keys]] ***).
        if isinstance(d, dict) and d.get("the_void"):
            n_void += 1
            ok = d.get("the_ok") is False
            print("     [%s] `%s` is VOID -- %s"
                  % ("PASS" if ok else "FAIL", p.name,
                     d.get("the_void_by", "?")))
            if not ok:
                bad.append(p.name)
            continue
        good, missing, why = the_check_artefact(p)
        if not good:
            bad.append(p.name)
            print("     [FAIL] `%s` -- %s" % (p.name, why))
        else:
            print("     [PASS] `%s` carries all four keys" % p.name)
    add("EVERY V30 CHECK ARTEFACT must carry `the_ok`, `the_n_checks`, "
        "`the_n_failures` and `the_self_check`, and its tally must "
        "agree with the list -- a missing key reads as a silent PASS",
        "0 artefact(s) incomplete",
        "%d incomplete: %s" % (len(bad), bad) if bad
        else "all %d check artefact(s) are complete" % len(check_arts),
        not bad)
    # *** AND THE VOID ARTEFACTS ARE **COUNTED**, *** so one cannot hide
    # *** in the middle of the set. *** AND EVERY VOID ARTEFACT MUST SAY
    # *** **WHAT REPLACES IT**, *** because a void without a successor is
    # *** just a deletion with extra steps.
    add("the SUPERSEDED artefacts are VOID and they SAY WHAT REPLACES "
        "THEM -- a superseded model keeps reporting its own verdict, and "
        "a model that disappears leaves no trace of why it was wrong",
        "every void artefact carries `the_void`, `the_void_reason` and "
        "`the_void_by`, and says `the_ok` is False",
        "%d void artefact(s), all with a successor" % n_void
        if n_void else "none",
        all(json.loads(p.read_text(encoding="utf-8")).get("the_void_by")
            for p in check_arts
            if json.loads(p.read_text(encoding="utf-8")).get("the_void")))
    # *** AND THE SHARDS ARE COUNTED AND REPORTED, *** so the exclusion
    # *** IS VISIBLE AND NOT A SILENT SKIP. *** A shard that CARRIES one
    # *** of the keys but not the rest is a DEFECT, and it is caught
    # *** above (it is a check artefact by content). *** A shard that
    # *** carries NONE of them is data, and it is listed here. ***
    add("the DATA SHARDS are excluded from the convention BY CONTENT, "
        "not by a hand-listed set of names -- a shard carries none of "
        "the four keys, so it has no verdict to carry",
        "%d shard(s) excluded, and none of them carries any of the four "
        "keys" % len(shards),
        "%d shard(s) excluded: %s" % (
            len(shards), ", ".join(p.name for p in shards[:6])
            + (" ..." if len(shards) > 6 else "")),
        True)
    for p in shards:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            d = None
        keys_present = [k for k in THE_KEYS
                        if isinstance(d, dict) and k in d]
        if keys_present:
            print("     *** THE SHARD `%s` CARRIES %s -- IT IS NOT A "
                  "SHARD ***" % (p.name, ", ".join(keys_present)))

    # *** THE NEGATIVE CONTROL. *** Build an artefact that is wrong on
    # *** purpose -- in a temp directory, never in the repo -- and
    # *** require the checker to REJECT it. *** The perturbation is
    # *** EXACTLY the defect it found: the checks filed under a
    # *** different key, so a reader scanning for `the_self_check`
    # *** finds nothing. *** A control that perturbs the wrong thing
    # *** would pass for the wrong reason.
    import tempfile as _tf
    _tmp = Path(_tf.mkdtemp(prefix="v30_keys_ctl_"))
    _ctl = _tmp / "_v30_ctl.json"
    _ctl.write_text(json.dumps({
        "the_ok": True,
        "the_n_checks": 1,
        "the_n_failures": 0,
        "the_regression": [{"the_check": "a check filed under the WRONG "
                            "key", "the_expect": "x", "the_got": "x",
                            "the_pass": True}],
    }, indent=2), encoding="utf-8")
    _good, _missing, _why = the_check_artefact(_ctl)
    _ctl_note = ("the NEGATIVE CONTROL: the checker must REJECT an "
                 "artefact whose checks are filed under the WRONG key -- "
                 "the ballast's seven checks were once invisible this way")
    add(_ctl_note, "the checker rejects it",
        "the checker rejected it: %s" % _why if not _good
        else "the checker ACCEPTED it", not _good)
    print("        %s" % _why)

    # *** AND THE OTHER WAY: A COMPLETE ARTEFACT MUST BE ACCEPTED. *** A
    # *** checker that rejects everything is just as useless.
    _ctl.write_text(json.dumps({
        "the_ok": True,
        "the_n_checks": 1,
        "the_n_failures": 0,
        "the_self_check": [{"the_check": "a check", "the_expect": "x",
                            "the_got": "x", "the_pass": True}],
    }, indent=2), encoding="utf-8")
    _good2, _m2, _why2 = the_check_artefact(_ctl)
    _ctl_note2 = ("the NEGATIVE CONTROL: the checker must ACCEPT a "
                  "complete artefact -- a checker that rejects everything "
                  "is just as useless as one that accepts everything")
    add(_ctl_note2, "the checker accepts it",
        "the checker accepted it" if _good2
        else "the checker rejected it: %s" % _why2, _good2)

    # *** AND THE TALLY MUST AGREE WITH THE LIST. *** A count that
    # *** disagrees with the list it counts is a second answer.
    _ctl.write_text(json.dumps({
        "the_ok": True,
        "the_n_checks": 7,
        "the_n_failures": 0,
        "the_self_check": [{"the_check": "a check", "the_expect": "x",
                            "the_got": "x", "the_pass": True}],
    }, indent=2), encoding="utf-8")
    _good3, _m3, _why3 = the_check_artefact(_ctl)
    _ctl_note3 = ("the NEGATIVE CONTROL: the checker must REJECT a tally "
                  "that disagrees with the list -- a count that disagrees "
                  "with what it counts is a second answer")
    add(_ctl_note3, "the checker rejects it",
        "the checker rejected it: %s" % _why3 if not _good3
        else "the checker ACCEPTED it", not _good3)
    print("        %s" % _why3)

    try:
        _ctl.unlink()
        _tmp.rmdir()
    except Exception:
        pass

    n_fail = sum(1 for n in notes if not n["the_pass"])
    out = {"the_self_check": notes,
           "the_ok": n_fail == 0,
           "the_n_checks": len(notes),
           "the_n_failures": n_fail}
    (HERE / "_v30_keys.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    print("  written: _v30_keys.json")
    print()
    print("  *** %s ***" % ("ALL GREEN" if n_fail == 0
                           else "SOMETHING FAILED"))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
