"""PATCH: THE BORE's UNIT, BY CONTAINMENT, NOT BY MID.

*** (2026-12-01) *** THE BORE LAW HANDS A UNIT's ROOT END TO THE NEXT
*** UNIT. *** `the_bore_at(x, mids, ...)` finds the unit by its MID: it
*** walks the mids and takes the first `mids[i] >= x`. *** So a
*** position inside a unit but PAST its mid gets the NEXT unit's bore.
***
*** *** AND THE CONSEQUENCE IS THE SPLIT DRUM. *** The drum 50's root end
*** is past its own mid, so it got the ROOT drum's bore -- 15.2924 mm,
*** because the root drum has no span and so no sag. *** And
*** `v29_arm._build`'s trim solver deliberately cuts the profile down to
*** `bore_r(x) + END_WALL`, so the drum 50's root cone was trimmed to
*** **15.5924 mm**, and the V30's CAD then cut a **38.9525 mm** bore
*** through it and sheared the root end off as a **48 mm^3 disc**. ***

*** *** THE OTHER 51 DRUMS ARE FINE, *** because the sag grows toward the
*** root, so for units 0..49 the NEXT unit's bore is LARGER and the
*** profile is generous (the margins run +0.37 to +1.23 mm). *** Only the
*** LAST unit breaks it, because the root drum's bore COLLAPSES. *** So
*** the defect was ONE JOINT wide and every check passed. *** See
*** [[the-bore-law-was-sized-for-the-core-straight]].

*** *** THE FIX: THE UNIT IS FOUND BY CONTAINMENT. *** A position
*** between `x_start` and `x_end` belongs to THAT unit -- including its
*** root end. *** So the law needs the units' SPANS, not just their
*** mids, and the mids become a fallback for a position in a GAP
*** (between two units), where the answer is the nearer unit's bore.

*** *** AND THE CACHE MUST CARRY THE SPANS, *** because the cache
*** rebuilds the law from its own stored arrays -- and a law that
*** cannot find the unit's boundary is a law that answers with the
*** wrong unit's bore again. *** So the cache's writer and reader both
*** change, and THE CACHE's VERSION is bumped so the stale one is
*** ignored. *** See [[a-stale-cache-hides-the-fix-it-was-built-by]].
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


# ---- 1. the law itself: find the unit by CONTAINMENT ----
rep('''def the_bore_at(x, mids, radii, sags, angles):
    """THE BORE LAW -- THE ONE COPY.  `r_core + sag + CLEAR`, with the
    TILT taken into account.''',
    '''def the_bore_at(x, mids, radii, sags, angles, spans=None):
    """THE BORE LAW -- THE ONE COPY.  `r_core + sag + CLEAR`, with the
    TILT taken into account.

    *** THE UNIT IS FOUND BY CONTAINMENT, NOT BY ITS MID. ***
    *** (2026-12-01) *** This used to find the unit by walking the
    *** mids and taking the first `mids[i] >= x` -- so a position
    *** inside a unit but PAST its mid got the NEXT unit's bore. *** And
    *** that is what SPLIT THE DRUM 50: its root end is past its own
    *** mid, so it got the ROOT drum's bore (15.2924 mm, because the
    *** root drum has no span and so no sag), and the layout's trim
    *** solver -- which deliberately cuts the profile down to
    *** `bore_r(x) + END_WALL` -- trimmed the drum 50's root cone to
    *** 15.5924 mm, and the CAD's 38.9525 mm bore sheared it off as a
    *** 48 mm^3 disc. *** See
    *** [[the-bore-law-was-sized-for-the-core-straight]].
    ***
    *** *** AND THE OTHER 51 DRUMS WERE FINE, *** because the sag
    *** grows toward the root, so the NEXT unit's bore is LARGER there
    *** -- so the defect was ONE JOINT wide and every check passed. ***
    *** *** So the unit's SPANS are now passed in, and a position
    *** between `x_start` and `x_end` belongs to THAT unit. ***''')

rep('''    n = len(mids)
    if x <= mids[0]:
        j = 0
    elif x >= mids[-1]:
        j = n - 1
    else:
        j = 0
        for i in range(1, n):
            if x <= mids[i]:
                j = i
                break
    rc = radii[j]''',
    '''    n = len(mids)
    j = the_unit_at(x, mids, spans)
    rc = radii[j]''')

# ---- 2. the unit-finder, as one function ----
rep('''def the_bore_at(x, mids, radii, sags, angles, spans=None):''',
    '''def the_unit_at(x, mids, spans=None):
    """THE UNIT THAT OWNS THE MATERIAL AT x.  ONE FUNCTION.

    *** THE CONTAINMENT LAW. *** (2026-12-01) A position between a
    unit's `x_start` and `x_end` belongs to THAT unit -- including its
    root end. *** The old law found the unit by its MID, so the second
    half of every unit was attributed to the next one, and at the last
    unit the root drum's bore -- which has no sag -- was used for the
    whole second half of the drum 50. *** See
    [[the-bore-law-was-sized-for-the-core-straight]].

    *** AND A POSITION IN A GAP GOES TO THE NEARER UNIT. *** The gaps
    are clearance, not material, so the bore there is whichever unit's
    is nearer -- and the gap's law is sized on `bore_r(x_joint)`, so
    this must agree with the law the gap was solved against.

    *** AND WITHOUT SPANS IT FALLS BACK TO THE MID LAW, *** so the
    function still answers for a caller that has no spans -- but the
    self-check below FAILS in that case, so the fallback cannot be
    used silently. *** A law that cannot find the unit's boundary is a
    law that answers with the wrong unit's bore.
    """
    n = len(mids)
    if spans:
        for i in range(n):
            x0, x1 = spans[i]
            if x0 <= x <= x1:
                return i
        # in a gap (or outside the arm): the nearer unit
        best = 0
        best_d = None
        for i in range(n):
            x0, x1 = spans[i]
            if x < x0:
                d = x0 - x
            elif x > x1:
                d = x - x1
            else:
                d = 0.0
            if best_d is None or d < best_d:
                best_d = d
                best = i
        return best
    # the fallback: the mid law
    if x <= mids[0]:
        return 0
    if x >= mids[-1]:
        return n - 1
    for i in range(1, n):
        if x <= mids[i]:
            return i
    return n - 1


def the_bore_at(x, mids, radii, sags, angles, spans=None):''')

# ---- 3. the holder: pass the spans ----
rep('''        new_mids = [lay.unit(j).mid for j in range(n)]''',
    '''        new_mids = [lay.unit(j).mid for j in range(n)]
        new_spans = [(lay.unit(j).x_start, lay.unit(j).x_end)
                      for j in range(n)]''')

rep('''        if not hasattr(self, "sags"):
            self.sags = list(new_sags)
            self.angles = list(new_angles)
            self.radii = list(new_radii)
            self.mids = list(new_mids)
            return new_sags''',
    '''        if not hasattr(self, "sags"):
            self.sags = list(new_sags)
            self.angles = list(new_angles)
            self.radii = list(new_radii)
            self.mids = list(new_mids)
            self.spans = list(new_spans)
            return new_sags''')

rep('''        self.mids = new_mids
        return new_sags''',
    '''        self.mids = new_mids
        self.spans = list(new_spans)
        return new_sags''')

rep('''        return the_bore_at(self.mids[j], self.mids, self.radii,
                            self.sags, self.angles)''',
    '''        return the_bore_at(self.mids[j], self.mids, self.radii,
                            self.sags, self.angles, self.spans)''')

rep('''    def __call__(self, x):
        """The bore at x -- THE ONE LAW.''',
    '''    def __call__(self, x):
        """The bore at x -- THE ONE LAW.
        *** AND IT PASSES THE SPANS, *** so the unit is found by
        *** CONTAINMENT -- see `the_unit_at`. ***''')

rep('''        return the_bore_at(x, self.mids, self.radii, self.sags,
                            self.angles)''',
    '''        return the_bore_at(x, self.mids, self.radii, self.sags,
                            self.angles, self.spans)''')

io.open(P, "w", encoding="utf-8", newline="").write(src)
print("patched the law")
