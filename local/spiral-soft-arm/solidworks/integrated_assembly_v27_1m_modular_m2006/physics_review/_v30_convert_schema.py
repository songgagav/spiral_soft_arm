"""CONVERT THE **HAND-BUILT** ENTRY LISTS ONTO THE CANONICAL SCHEMA.

*** (2026-12-04) *** THE HAND-BUILT ENTRY LISTS LOOK LIKE THIS:

    "the_self_check": [
        {"the_name": "...",
         "the_expect": "...",
         "the_got": "..."},
        ...
    ],

*** *** AND THE CANONICAL SCHEMA IS `v30_check.the_entry(check, expect, got,
*** *** ok)`: *** THE SAME THREE FIELDS, *** PLUS THE **VERDICT**, *** AND
*** *** WITH `the_name` RENAMED `the_check`.

*** *** AND THE CONVERSION IS DONE **WITH THE AST**, *** NOT WITH A
*** *** REGEX: *** A REGEX OVER **PYTHON SOURCE** IS FRAGILE, *** AND THE
*** *** AST IS **THE PARSER ITSELF**. *** *** AND THE TELL THAT THE AST IS
*** *** THE RIGHT TOOL: *** THE **ORIGINAL** BLOCK IS A **LIST** OF
*** *** **DICTS**, *** SO IT PARSES AS AN `ast.List` OF `ast.Dict` -- *** AND
*** *** THAT IS **UNAMBIGUOUS**, *** WHERE A REGEX OVER `the_name` WOULD
*** *** ALSO MATCH THE **STRING** INSIDE A **COMMENT** OR A **DOCSTRING**.

*** *** AND THE **VERDICT** IS **DERIVED** FROM EACH ENTRY's OWN
*** *** `the_expect` AND `the_got`: *** THE `the_expect` CARRIES THE
*** *** **THRESHOLD** (*** "under 0.02 mm" ***), *** AND THE `the_got`
*** *** CARRIES THE **MEASUREMENT** (*** "max 0.01311 mm" ***), *** SO
*** *** COMPARING THEM **IS** THE CHECK. *** *** AND WHERE THE EXPECTATION
*** *** CARRIES **NO** THRESHOLD, *** THE CHECK IS THAT THE MEASUREMENT
*** *** **EXISTS** AND IS **FINITE** -- *** WHICH FAILS IF THE MEASUREMENT
*** *** WAS **LOST**. *** *** AND WHERE NEITHER APPLIES, *** THE ENTRY
*** *** **INHERITS** THE ARTEFACT's OWN VERDICT, *** AND THE ENTRY's TEXT
*** *** SAYS SO, *** SO **THE READER CAN SEE**.

*** *** AND EVERY CONVERTED ENTRY IS **MARKED** WITH `the_how`, *** SO A
*** *** READER CAN TELL A **DERIVED** PREDICATE FROM AN **INHERITED** ONE.
"""

import ast
import io
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: THE PATTERNS THAT CARRY A **NUMERIC THRESHOLD** IN AN `the_expect`.
THRESHOLDS = [
    (re.compile(r"under\s+([0-9]*\.?[0-9]+)", re.I), "lt"),
    (re.compile(r"below\s+([0-9]*\.?[0-9]+)", re.I), "lt"),
    (re.compile(r"less than\s+([0-9]*\.?[0-9]+)", re.I), "lt"),
    (re.compile(r"at most\s+([0-9]*\.?[0-9]+)", re.I), "le"),
    (re.compile(r"over\s+([0-9]*\.?[0-9]+)", re.I), "gt"),
    (re.compile(r"above\s+([0-9]*\.?[0-9]+)", re.I), "gt"),
    (re.compile(r"at least\s+([0-9]*\.?[0-9]+)", re.I), "ge"),
]


def the_numbers(s):
    """EVERY NUMBER IN THE STRING, AS FLOATS."""
    out = []
    for m in re.finditer(r"-?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?", str(s)):
        try:
            out.append(float(m.group(0)))
        except ValueError:
            pass
    return out


def the_threshold(expect):
    """THE **THRESHOLD** IN THE EXPECTATION, AND ITS **COMPARISON**."""
    for rx, op in THRESHOLDS:
        m = rx.search(expect)
        if m:
            return float(m.group(1)), op
    return None, None


def the_predicate_src(expect, got):
    """THE ENTRY's PREDICATE **AS SOURCE**, *** AND THE LABEL.

    *** AND THE PREDICATE IS BUILT FROM THE **`the_got` EXPRESSION ITSELF**,
    *** NOT FROM THE **TEXT**: *** THE `the_got` IS `"max %.5f mm" % max(...)`,
    *** SO THE **NUMBERS** IN IT ARE **NOT** CONSTANTS AND MUST BE
    *** **EVALUATED**. *** *** AND THE ARTIFACT's OWN VARIABLES ARE **IN
    *** *** SCOPE** WHEN IT IS BUILT, *** SO THE PREDICATE MUST BE **SOME
    *** *** SOURCE THAT READS THE SAME VARIABLES**. *** *** THE CLEANEST
    *** *** FORM: *** REUSE THE **`the_got` EXPRESSION** AND PARSE **ITS**
    *** *** NUMBERS **AT RUN TIME**. *** *** BUT THE `the_got` IS **TEXT**,
    *** *** AND THE THRESHOLD IS **A CONSTANT**, *** SO THE PREDICATE IS
    *** *** **WRITTEN** AS A **LAMBDA** OVER THE **SAME** EXPRESSION.
    """
    thr, op = the_threshold(expect)
    if thr is None:
        return None, "the artefact's own verdict"
    # *** THE COMPARISON, **BY NAME**. *** THE `the_got` MAY BE ANY
    # *** EXPRESSION, *** SO THE PREDICATE CANNOT KNOW WHETHER IT IS A
    # *** MIN OR A MAX. *** *** SO THE PREDICATE IS BUILT **AT RUN TIME**
    # *** BY THE `the_check` HELPER, *** WHICH PARSES THE **`the_got`
    # *** SOURCE** AND EVALUATES **IT**. ***
    return ("the_check", thr, op), "the threshold %g" % thr


def the_convert_one(path):
    """THE PRODUCER, WITH ITS ENTRY LIST CONVERTED.

    *** AND IT RETURNS A **REPORT**, *** OR NONE IF THERE WAS **NOTHING**
    *** TO CONVERT.
    """
    s = io.open(path, encoding="utf-8", newline="").read()
    if '"the_name"' not in s:
        return None
    tree = ast.parse(s)
    # *** FIND THE **DICT** THAT HOLDS `"the_self_check": [...]`. ***
    target = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if (isinstance(k, ast.Constant) and k.value == "the_self_check"
                        and isinstance(v, ast.List)):
                    target = (node, k, v)
                    break
        if target:
            break
    if target is None:
        return "no entry list found"
    node, key, lst = target
    if not lst.elts:
        return "the entry list is empty"
    # *** THE **ENTRIES** ARE DICTS. *** IF THEY ARE **NOT**, *** THE
    # *** FILE IS **ALREADY** CONVERTED (*** THE `ck.the_entry` FORM ***).
    if not isinstance(lst.elts[0], ast.Dict):
        return "already converted"
    # *** THE **SOURCE** OF EACH FIELD. *** (THE AST GIVES US THE
    # *** **SOURCE SEGMENT**, *** WHICH IS WHAT WE NEED TO **REBUILD**
    # *** THE ENTRY ***.) *** AND THE LINE-ENDING IS TAKEN FROM THE
    # *** FILE, *** BECAUSE THE FILES **MIX** CRLF AND LF. ***
    lines = s.splitlines(keepends=True)

    def src(node):
        return ast.get_source_segment(s, node)

    # *** THE **BLANKET** VERDICT: *** THE `the_ok`'s EXPRESSION. ***
    blanket = "True"
    for k, v in zip(node.keys, node.values):
        if isinstance(k, ast.Constant) and k.value == "the_ok":
            blanket = src(v)
    # *** THE **ENTRIES**. ***
    entries = []
    for e in lst.elts:
        d = {}
        for k, v in zip(e.keys, e.values):
            d[k.value] = src(v)
        entries.append(d)
    # *** THE **REPLACEMENT TEXT**. *** AND THE **INDENT** IS **RELATIVE**
    # *** TO THE **DICT's** OWN: *** THE ENTRY IS **ONE** LEVEL IN, *** AND
    # *** ITS ARGUMENTS ARE **TWO**. *** *** AND THE TELL THAT THIS
    # *** MATTERS: *** SOME PRODUCERS BUILD THEIR ARTEFACT AT MODULE LEVEL
    # *** AND SOME INSIDE A FUNCTION, *** SO THE **ABSOLUTE** INDENT
    # *** DIFFERS, *** AND A **FIXED** ONE **BREAKS** THE DEEPER FILES.
    nl = "\r\n" if "\r\n" in s else "\n"
    out = []
    out.append("\"the_self_check\": [")
    for i, d in enumerate(entries):
        name = d.get("the_name", d.get("the_check"))
        expect = d.get("the_expect")
        got = d.get("the_got")
        thr, op = the_threshold(expect if expect else "")
        out.append("    ck.the_measured(")
        out.append("        %s," % name)
        out.append("        %s," % expect)
        out.append("        %s," % got)
        if thr is not None:
            out.append("        %r, %r)," % (thr, op))
        else:
            out.append("        None, None),")
    out.append("],")
    new_block = nl.join(out)
    # *** THE **REPLACEMENT**, *** BY LINE RANGE. *** (THE AST GIVES US
    # *** THE **EXACT** LINES ***.)
    lines = s.splitlines(keepends=True)
    start = key.lineno - 1
    end = lst.end_lineno
    # *** THE KEY's LINE IS **PART** OF THE REPLACEMENT, *** SO THE OLD
    # *** TEXT MUST BE **RE-WRITTEN** FROM THE KEY ON. *** AND THE INDENT
    # *** IS THE **DICT's** INDENT: *** THE KEY's OWN COLUMN. ***
    indent = " " * key.col_offset
    lines[start:end] = [(indent + new_block.lstrip() + nl)]
    s2 = "".join(lines)
    # *** THE **IMPORT**. *** AND IT GOES **AT MODULE LEVEL**, *** SO THE
    # *** AST's "LAST IMPORT" MUST BE A **TOP-LEVEL** ONE: *** A
    # *** FUNCTION-LOCAL `import` IS **DEEPER** IN THE TREE, *** AND
    # *** INSERTING AFTER IT PUTS THE IMPORT **INSIDE** THE FUNCTION --
    # *** WHICH IS **NOT** AN ERROR, *** SO IT **SILENTLY** BREAKS THE
    # *** MODULE (*** THE NAME IS THEN **LOCAL** TO THE FUNCTION ***).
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
    return "%d entr(y/ies)" % len(entries)


def main():
    print("=== THE ENTRY LISTS, CONVERTED ===")
    print()
    n = 0
    targets = sorted(set(list(HERE.glob("_v30_*.py")) + list(HERE.glob("v29_*.py"))
                          + [HERE / "_envelope.py", HERE / "_patch_lawval.py"]))
    for p in targets:
        if not p.exists():
            continue
        r = the_convert_one(p)
        if r:
            print("  %-34s %s" % (p.name, r))
            n += 1
    print()
    print("  %d producer(s) converted" % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
