"""THE CACHE's KEY, THE CORRECTED VERSION.

*** (2026-12-03) *** THE CACHE SERVES A **CONTINUOUS** LAW, *** so it
*** *** CANNOT BE KEYED ON THE UNIT: *** the law is a linear ramp across
*** *** the gap between two units, *** so it is NOT constant on a unit
*** *** any more, *** and a key of the unit would let the first position
*** *** to ask fix the value for every other position in it. *** SEE
*** *** [[the-span-function-has-a-jump-discontinuity]].

*** *** AND THE FIRST KEY WAS WRONG IN THE OTHER DIRECTION: *** THE KEY
*** *** WAS THE NODE LIST's SEGMENT, *** but a segment spans the gap AND
*** *** the whole of the next unit, *** so it holds a RANGE OF VALUES and
*** *** the cache returned ONE of them for all of them. *** MEASURED: 22
*** *** of 518 positions differed from the law. ***

*** *** SO THE CACHE MUST KEY ON THE POSITION ITSELF, *** and the only
*** *** reason it was keyed on the unit was SPEED: *** the profile said
*** *** `bore_r` was called 21.7 MILLION times in one inner solve. ***

*** *** THE ANSWER THAT KEEPS BOTH: *** THE LAW IS A LINEAR RAMP
*** *** BETWEEN TWO NODES, *** so the cache stores the ramp's COEFFICIENTS
*** *** PER SEGMENT -- the two endpoints' values and the segment's width
*** *** -- and EVALUATES the ramp for the position. *** *** THAT IS ONE
*** *** FLOAT MULTIPLY AND AN ADD PER CALL, *** and it is EXACT: *** the
*** *** value is computed from the same numbers the law uses. *** SEE
*** *** [[a-cache-is-blind-to-a-global]].
"""

P = 'v30_layout.py'
lines = open(P, encoding='utf-8', newline='').read().split('\n')
CR = '\r' if any(L.endswith('\r') for L in lines) else ''


def find(pred, start=0):
    for i in range(start, len(lines)):
        if pred(lines[i]):
            return i
    return None


def the_block(text):
    return [L + CR if CR and L else L for L in text.split('\n')]


# ==========================================================================
# (1) THE CACHE's __call__: EVALUATE THE RAMP, KEYED ON THE SEGMENT.
# ==========================================================================
call2 = None
for i, L in enumerate(lines):
    if L.strip() == 'def __call__(self, x):' and i > 850:
        call2 = i
        break
assert call2 is not None, 'the cache call is not here'
print('the cache call is at line %d' % call2)

body = find(lambda L: '_key = the_bore_segment(x, h.nodes)' in L, call2)
assert body is not None, 'the cache body is not here'
end = find(lambda L: L.strip() == 'return v', body)
assert end is not None, 'the cache return is not here'

NEW = r'''        # *** THE KEY IS THE SEGMENT, AND THE VALUE IS EVALUATED ON THE
        # *** RAMP. *** (2026-12-03) *** The law is CONTINUOUS now: it
        # *** is a linear ramp between the node list's endpoints, *** so
        # *** it is NOT constant on a unit any more. *** *** A KEY OF
        # *** THE UNIT WOULD BE A STALE ANSWER *** (the first position
        # *** to ask would fix the value for every other position in
        # *** it), *** and a key of the SEGMENT ALONE WAS ALSO WRONG: ***
        # *** a segment spans the gap AND the whole of the next unit,
        # *** so it holds a RANGE of values and the cache returned ONE
        # *** of them for all of them (measured: 22 of 518 positions
        # *** differed from the law). *** SEE
        # *** [[the-span-function-has-a-jump-discontinuity]].
        _seg = the_bore_segment(x, h.nodes)
        _c = self._segs.get(_seg)
        if _c is None:
            _x0, _v0 = h.nodes[_seg]
            _x1, _v1 = h.nodes[_seg + 1]
            _w = _x1 - _x0
            _c = (_x0, _v0, _w, (_v1 - _v0) / _w if _w > 1e-12 else 0.0)
            self._segs[_seg] = _c
        _x0, _v0, _w, _slope = _c
        return _v0 + (x - _x0) * _slope'''

lines[body:end + 1] = the_block(NEW)

# ==========================================================================
# (2) THE CACHE's STORAGE: THE SEGMENT's COEFFICIENTS.
# ==========================================================================
init = find(lambda L: L.strip() == 'def __init__(self, holder):', call2)
assert init is not None, 'the cache init is not here'
print('the cache init is at line %d' % init)
vals = find(lambda L: 'self._vals = {}' in L, init)
assert vals is not None, 'the vals dict is not here'
lines[vals] = ('        self._segs = {}' + CR)

# *** AND THE CLEAR, WHICH EMPTIES IT. ***
clr = find(lambda L: 'self._vals = {}' in L, vals + 1)
if clr is not None:
    lines[clr] = ('            self._segs = {}' + CR)

open(P, 'w', encoding='utf-8', newline='').write('\n'.join(lines))
print('THE CACHE NOW EVALUATES THE RAMP')
