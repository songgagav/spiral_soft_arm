"""PATCH: THE SPINE's TURN MUST COME FROM THE LAYOUT IT DESCRIBES.

*** (2026-12-01) *** `v30_spine.py` had

    DTHETA = v29_arm.DTHETA_DEG      # the V29's 30 deg
    TH = math.radians(DTHETA)

*** and used it in TEN places, including the arc's angle and the
*** spine's own total curl. *** So the WHOLE SPINE -- the core's
*** centreline in the curled state, which is the frame every
*** interference check and every drum placement is built on -- was
*** built at 30 deg while the layout it was given is at 42.4138 deg
*** (or 53.4783 deg at 24 units). ***

*** THIS IS THE FOURTH INSTANCE OF THE SAME DEFECT. *** The first was
*** `v30_drum.TH` (the arc's geometry), the second and third were the
*** layout's cache rebuild and the sweep's arc functions. *** All four
*** have the same shape: *** a module-level constant that aliases a
*** SUPERSEDED design point. ***

*** THE FIX: *** the spine's turn is read from THE LAYOUT, in the
*** spine's constructor, and stored on the instance. *** So a spine
*** built from a 24-unit layout turns 53.4783 deg, and one built from
*** the 30-unit design turns 42.4138 deg. *** And the module's
*** remaining uses -- the check's total-curl assertion and the report
*** -- take the layout too. ***
"""
import ast
import re

P = "v30_spine.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def sub(old, new, count=1):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == count, "the anchor (%d, want %d): %r" % (n, count, old[:80])
    src = src.replace(old, new)


# ---- 1. the module-level constant becomes a LAZY resolver -------------
sub('''# *** THE JOINT's TURN IS NOT A COPY. *** `v29_arm.DTHETA_DEG` is
# *** the authority; this is an ALIAS, so it cannot drift. ***
DTHETA = v29_arm.DTHETA_DEG
TH = math.radians(DTHETA)''',
'''# *** THE JOINT's TURN COMES FROM THE LAYOUT, NOT FROM A MODULE
# *** CONSTANT. *** (2026-12-01) *** This was `v29_arm.DTHETA_DEG` --
# *** the V29's 30 deg -- and it was used in TEN places, so the WHOLE
# *** SPINE was built at 30 deg while the layout it was given was at
# *** 42.4138 deg (or 53.4783 at 24 units). *** That is the FOURTH
# *** instance of the same defect: `v30_drum.TH`, the layout's cache
# *** rebuild, the sweep's arc functions, and now this. *** The shape
# *** is always the same -- a module-level constant aliasing a
# *** SUPERSEDED design point. ***
#: the fallback, when no layout is given.  It is the design point's
#: turn, and it is only a fallback -- every spine that describes a
#: layout takes ITS turn.
DTHETA = v29_arm.DTHETA_DEG


def the_turn(lay=None):
    """The joint's turn, in radians, FROM THE LAYOUT.

    *** THE LAYOUT IS THE AUTHORITY. *** A spine that describes a
    *** 24-unit layout must turn 53.4783 deg, not the module's
    *** fallback.
    """
    if lay is None:
        return math.radians(DTHETA)
    return math.radians(lay.dtheta_deg)''')

# ---- 2. the constructor takes the turn from the layout ----------------
sub('''        if j < len(self.spans):''',
    '''        if j < len(self.spans):''')

# ---- 3. every use of TH INSIDE the class becomes self.TH --------------
# The class body runs from "class Spine:" to the next top-level def.
_ci = src.index("class Spine:")
_ce = src.index("\ndef ", _ci + 10)
_head, _body, _tail = src[:_ci], src[_ci:_ce], src[_ce:]
assert _body.count("TH") >= 8, "the class body's TH count: %d" \
    % len(re.findall(r"\bTH\b", _body))
# protect the module-level names that appear as substrings
_body = re.sub(r"\bTH\b", "self.TH", _body)
# the constructor must SET it, before its first use
_CTOR_OLD = ("    def __init__(self, lay):" + nl + "        self.lay = lay" + nl)
_CTOR_NEW = (_CTOR_OLD
             + "        # *** THE TURN IS THE LAYOUT's. ***" + nl
             + "        self.TH = the_turn(lay)" + nl)
assert _body.count(_CTOR_OLD) == 1, "the constructor: %d" % _body.count(_CTOR_OLD)
_body = _body.replace(_CTOR_OLD, _CTOR_NEW)
assert "self.TH = the_turn(lay)" in _body, "the constructor was not patched"
src = _head + _body + _tail

# ---- 4. the module-level uses (the check and the report) --------------
# They take a layout already, so use the resolver.
src = src.replace("math.degrees(TH) * (lay.unit_count - 1)",
                  "math.degrees(the_turn(lay)) * (lay.unit_count - 1)")
src = src.replace("math.degrees(TH)", "math.degrees(the_turn(lay))")
# and the arc's own `a2 = TH - a1` inside the class is now self.TH.
src = src.replace("a2 = TH - a1", "a2 = self.TH - a1")

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)

leftover = [m.start() for m in re.finditer(r"(?<![.\w])TH(?![.\w])", src)]
print("patched %s; %d bare TH remain:" % (P, len(leftover)))
for s in leftover:
    print("   ...%s..." % src[max(0, s - 60):s + 40].replace("\n", " | "))
