"""REWRITE the patch's part-2 anchor: the ORIGINAL's text, not the
already-patched text."""
P = "_patch_bracket.py"
lines = open(P, "rb").read().decode("utf-8").split("\n")

# the block is lines 148..236 (1-indexed), i.e. indices 147..235
assert lines[147].startswith('sub("""    # ---- p:'), lines[147]
assert lines[235].startswith('""")'), repr(lines[235])

NEW = '''sub("""    # ---- p: the length, including the gaps ---------------------------
    lo, hi = 0.02, 0.98
    flo = build(lo)[1] - span_len
    fhi = build(hi)[1] - span_len
    assert flo * fhi < 0, "no solution for p"
""",
    """    # ---- p: the length, including the gaps ---------------------------
    # *** THE BRACKET IS FOUND, NOT ASSUMED. *** (2026-12-01) See
    # *** `the_bracket` -- it was a FIXED window, and the root at
    # *** n = 23 was just outside it.
    lo, hi, flo = the_bracket(lambda pp: build(pp)[1], span_len)
    fhi = build(hi)[1] - span_len
""")'''

lines[147:236] = NEW.split("\n")
open(P, "wb").write("\n".join(lines).encode("utf-8"))
print("the anchor is rewritten")
