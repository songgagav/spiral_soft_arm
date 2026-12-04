import io

P = 'v30_fresh.py'
src = io.open(P, encoding='utf-8', newline='').read()
NL = '\r\n' if '\r\n' in src else '\n'
lines = src.split(NL)


def find(pred, start=0):
    for i in range(start, len(lines)):
        if pred(lines[i]):
            return i
    raise SystemExit('NOT FOUND')


# ---------------------------------------------------------------- 1. the
# NEW FUNCTION, inserted before `the_freshness`.
NEW = '''def the_artefact_name(producer: str, artefact: str = None):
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

'''.split('\n')

i_fresh = find(lambda L: L.startswith('def the_freshness('))
lines = lines[:i_fresh] + NEW + lines[i_fresh:]

# ---------------------------------------------------------------- 2. the
# `the_freshness` MUST ASK THE ONE RULE.
i = find(lambda L: L.strip().startswith('base = Path(base) if base is not None else HERE'), i_fresh)
# the block runs from `base = ...` to the line before `if not art.exists():`
i_end = find(lambda L: L.strip().startswith('if not art.exists():'), i)
NEW_BLOCK = [
    '    base = Path(base) if base is not None else HERE',
    '    if producer.startswith("_") or producer.endswith(".py"):',
    '        src = base / producer',
    '    else:',
    '        src = base / ("v30_%s.py" % producer)',
    '    art = base / the_artefact_name(producer, artefact)',
]
lines = lines[:i] + NEW_BLOCK + lines[i_end:]

# ---------------------------------------------------------------- 3. the
# `the_check` MUST ASK THE ONE RULE.
i = find(lambda L: L.strip().startswith('ok, a_m, s_m, why = the_freshness('), i)
i_end = find(lambda L: L.strip().startswith('check = ('), i)
lines = lines[:i] + [
    '    ok, a_m, s_m, why = the_freshness(producer, artefact)',
    '    name = the_artefact_name(producer, artefact)',
] + lines[i_end:]

# ---------------------------------------------------------------- 4. the
# `the_load` MUST ASK THE ONE RULE -- AND MUST BE ABLE TO LOOK SOMEWHERE
# ELSE, so its negative control can run in a temp dir.
i = find(lambda L: L.strip().startswith('def the_load('))
i_end = find(lambda L: L.strip().startswith('if must_be_fresh:'), i)
NEW_LOAD = [
    'def the_load(producer: str, artefact: str = None,',
    '              must_be_fresh: bool = True, base=None):',
    '    """Load an artefact, refusing a STALE one.',
    '',
    '    *** A STALE ARTEFACT RAISES. *** It does not return the old',
    '    number with a warning -- because a warning scrolls past, and the',
    '    number does not. See',
    '    [[a-cross-validation-that-reads-a-file-is-stale-by-design]].',
    '',
    '    *** AND `base` LETS THE NEGATIVE CONTROL WORK. *** The control',
    '    *** needs a producer and an artefact in a place of its own, so',
    '    *** it can make one stale without touching the repo. ***',
    '    """',
    '    import json as _json',
    '    # *** THE ARTEFACT\'s NAME COMES FROM THE ONE RULE. *** It used to',
    '    # *** be hard-coded to `_v30_<producer>.json` -- so asking for the',
    '    # *** V29\'s producer would have looked for `_v29_cad.py.json`. ***',
    '    # *** It used to be written out a SECOND time here, which is the',
    '    # *** same drift the guard is meant to catch. *** See',
    '    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].',
    '    base = Path(base) if base is not None else HERE',
    '    art = base / the_artefact_name(producer, artefact)',
]
lines = lines[:i] + NEW_LOAD + lines[i_end:]

# the freshness call inside `the_load` must use the SAME base.
i = find(lambda L: L.strip().startswith('ok, _a, _s, why = the_freshness('), i)
lines[i] = ('        ok, _a, _s, why = the_freshness(producer, artefact, '
            'base=base)')

io.open(P, 'w', encoding='utf-8', newline='').write(NL.join(lines))
print('the ONE RULE is in place')
