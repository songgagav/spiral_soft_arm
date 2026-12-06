"""MAKE THE **TALLY** DERIVED, *** IN EVERY PRODUCER.

*** (2026-12-04) *** THE ENTRY SCHEMA IS NOW FIXED (*** SEE
*** *** [[every-artefact-must-carry-the-same-three-keys]] ***), *** BUT THE
*** *** **TALLY** IS STILL **ASSERTED** BESIDE THE LIST: *** EVERY
*** *** PRODUCER WRITES
***
***     "the_ok": <something>,
***     "the_n_checks": <a number>,
***     "the_n_failures": <a number>,
***     "the_self_check": [ ... ],
***
*** *** AND **TWO** OF THOSE **THREE** NUMBERS ARE **A SECOND ANSWER**:
*** *** *** `_v30_design2.json` SAID **1092** CHECKS **AND** HELD **2**
*** *** ENTRIES *** (ITS TALLY WAS THE **SWEEP ROW COUNT**), *** AND
*** *** `_v30_design_point.json` SAID **576** CHECKS **AND** **550**
*** *** FAILURES **HOLDING** **ONE** ENTRY *** (IT COUNTED THE **ROWS THAT
*** *** FAILED** AS **THE CHECKS**).

*** *** AND THE FIX IS **MECHANICAL**: *** THE TALLY IS **COUNTED** FROM
*** *** THE LIST. *** AND IT IS DONE **WITH THE AST**, *** NOT WITH A
*** *** REGEX: *** THE AST KNOWS **WHICH** DICT IS THE ARTEFACT *** AND
*** *** **WHERE** ITS **THREE** TALLY KEYS ARE, *** AND A REGEX WOULD
*** *** MATCH THE **STRING** "the_n_checks" **INSIDE A DOCSTRING**.

*** *** AND THE OLD TALLY IS **KEPT** UNDER ITS OWN NAME (*** `the_n_rows`
*** *** ***), *** BECAUSE IT WAS A **ROW COUNT** AND **SOMETHING** MAY
*** *** READ IT.
"""

import ast
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: THE KEYS THAT ARE **REPLACED** BY THE DERIVED TALLY.
TALLY = ("the_ok", "the_n_checks", "the_n_failures")


def the_patch_one(path):
    """THE PRODUCER, WITH ITS TALLY **DERIVED**."""
    s = io.open(path, encoding="utf-8", newline="").read()
    if "the_self_check" not in s:
        return None
    tree = ast.parse(s)
    # *** THE ARTEFACT DICT: *** THE ONE THAT HOLDS `the_self_check`. ***
    art = None
    for n in ast.walk(tree):
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if (isinstance(k, ast.Constant)
                        and k.value == "the_self_check"
                        and isinstance(v, ast.List)):
                    art = n
                    break
        if art is not None:
            break
    if art is None:
        return None
    # *** THE **THREE** KEYS' **POSITIONS** IN THE DICT. ***
    pos = {}
    for i, (k, v) in enumerate(zip(art.keys, art.values)):
        if isinstance(k, ast.Constant) and k.value in TALLY:
            pos[k.value] = (i, v)
    if "the_n_checks" not in pos:
        return "the artefact has no the_n_checks"
    # *** THE **REPLACEMENT**. *** AND IT **CANNOT** BE AN EXPRESSION
    # *** INSIDE THE DICT: *** THE TALLY IS **COUNTED FROM** THE LIST,
    # *** AND THE LIST IS **INSIDE** THE DICT, *** SO THE COUNT **CANNOT**
    # *** BE READ **WHILE** THE DICT IS **BEING BUILT**. *** *** SO THE
    # *** THREE KEYS ARE **BLANKED** AND THE TALLY IS **APPLIED** ON THE
    # *** **NEXT** LINE, *** AFTER THE DICT EXISTS.
    new_ok = "None"
    new_n = "None"
    new_nf = "None"
    # *** THE **REPLACEMENT**, *** LINE BY LINE. *** (THE AST GIVES US
    # *** THE **EXACT** LINES ***.)
    lines = s.splitlines(keepends=True)
    nl = "\r\n" if "\r\n" in s else "\n"
    edits = []
    for key, expr in (("the_ok", new_ok),
                      ("the_n_checks", new_n),
                      ("the_n_failures", new_nf)):
        if key not in pos:
            continue
        i, v = pos[key]
        # *** THE VALUE's **LINE** IS THE ONE TO REPLACE. *** BUT IT MAY
        # *** SPAN **SEVERAL** LINES *** (A PARENTHESISED EXPRESSION ***),
        # *** SO THE **RANGE** IS THE VALUE's ***.)
        a = v.lineno - 1
        b = v.end_lineno
        # *** THE **INDENT** AND THE **PREFIX** (`"the_ok": `). *** THE
        # *** PREFIX IS THE **SOURCE** FROM THE LINE's START TO THE
        # *** VALUE's START COLUMN. ***
        line = lines[a]
        pre = line[:v.col_offset]
        edits.append((a, b, pre + expr + ("," if v is not art.values[-1]
                                           else "") + nl))
    # *** THE EDITS ARE APPLIED **FROM THE END**, *** SO THE **LINE
    # *** NUMBERS** STAY VALID. ***
    for a, b, txt in sorted(edits, key=lambda e: -e[0]):
        lines[a:b] = [txt]
    # *** AND THE **TALLY IS APPLIED** ON THE **NEXT** LINE, *** AFTER
    # *** THE DICT EXISTS. *** *** AND THE **NAME** IS THE ASSIGNEE's,
    # *** *** WHICH MAY NOT BE `artefact`.
    name = None
    for n2 in ast.walk(tree):
        if isinstance(n2, ast.Assign) and n2.value is art:
            if isinstance(n2.targets[0], ast.Name):
                name = n2.targets[0].id
                name_line = n2.end_lineno
            break
    if name:
        last_line = art.end_lineno
        apply_line = "    ck.the_tally(%s)" % name
        lines.insert(last_line, apply_line + nl)
    s2 = "".join(lines)
    # *** THE **IMPORT**. *** AND IT GOES **AT MODULE LEVEL**. ***
    if "import v30_check as ck" not in s2:
        tl = ast.parse(s2)
        last = 0
        for n2 in tl.body:
            if isinstance(n2, (ast.Import, ast.ImportFrom)):
                last = max(last, n2.end_lineno)
        ls = s2.splitlines(keepends=True)
        ls.insert(last, "import v30_check as ck" + nl)
        s2 = "".join(ls)
    io.open(path, "w", encoding="utf-8", newline="").write(s2)
    return "%d key(s)" % len(edits)


def main():
    print("=== THE TALLY, DERIVED ===")
    print()
    n = 0
    targets = sorted(set(list(HERE.glob("_v30_*.py")) + list(HERE.glob("v29_*.py"))
                          + [HERE / "_envelope.py", HERE / "_patch_lawval.py"]))
    for p in targets:
        if not p.exists():
            continue
        r = the_patch_one(p)
        if r:
            print("  %-34s %s" % (p.name, r))
            n += 1
    print()
    print("  %d producer(s) patched" % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
