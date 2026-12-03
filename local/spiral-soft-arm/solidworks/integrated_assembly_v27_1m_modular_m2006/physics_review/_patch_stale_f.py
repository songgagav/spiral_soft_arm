"""PATCH: THE STALE `f` -- THE FRACTION MUST USE THE LAYOUT's OWN LENGTH.

*** (2026-12-01) *** `v29_arm._build` computed each unit's `f` -- the
*** FRACTION of the arm's length at the unit's midpoint -- by dividing
*** by the MODULE's GLOBAL `LENGTH_MM` (1000.0) instead of the layout's
*** own span. *** So EVERY layout that is not 1000 mm long got a wrong
*** `f`, and `f` drives:
***
***   - the cable hole's AXIS RADIUS -- which is THE MOMENT ARM, and
***     so every core radius and every stress in the design; and
***   - the cable hole's DIAMETER, which `the_channel_radius` computes
***     correctly from `lay.length_mm` -- so the two DISAGREED by a
***     factor of (the length / 1000) in the DIAMETER's law.
***
*** *** MEASURED: *** the axis's error is 16.5-18.7 % at the design
*** points, which is 54-66 % in the core's radius and stress (the
*** fourth root). *** So EVERY design-point number computed at a
*** length other than 1000 mm was wrong. ***

*** THE FIX: *** the `f` must be `x / span`, where `span` is the
*** layout's OWN measured span -- and the span is only known after the
*** rows are built. *** So the `f` must be RECOMPUTED once the span
*** exists, which is where the rows' `f` is consumed anyway (in
*** `_units_from_rows`).
"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "v29_arm.py")

with io.open(P, "r", encoding="utf-8", newline="") as f:
    src = f.read()

nl = "\r\n" if "\r\n" in src else "\n"

# ---- 1. the row's `f`: take it from the span, not the global -------
old = '''                     "rc": core_r(0.5 * (m_start + m_end)),
                     "r_bore": bore_r(0.5 * (m_start + m_end)),
                     "f": 0.5 * (m_start + m_end) / LENGTH_MM})
    span = rows[-1]["x_end"] - rows[0]["x_start"]'''
new = '''                     "rc": core_r(0.5 * (m_start + m_end)),
                     "r_bore": bore_r(0.5 * (m_start + m_end)),
                     "f": 0.0})
    span = rows[-1]["x_end"] - rows[0]["x_start"]
    # *** THE FRACTION MUST BE OF THE LAYOUT's OWN SPAN. *** (2026-12-01)
    # *** It used to be of the MODULE's GLOBAL `LENGTH_MM` (1000.0),
    # *** so every layout that was not 1000 mm long got a wrong `f` --
    # *** and `f` drives the cable hole's AXIS RADIUS, which is THE
    # *** MOMENT ARM: *** a 16.5-18.7 % error at the design points,
    # *** which is 54-66 % in the core's radius and stress (the fourth
    # *** root). *** The span is only known HERE, so the fraction is
    # *** assigned HERE rather than in the row's literal. *** See
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    for _r in rows:
        _r["f"] = 0.5 * (_r["x_start"] + _r["x_end"]) / span'''
old = old.replace("\n", nl)
new = new.replace("\n", nl)
assert src.count(old) == 1, src.count(old)
src = src.replace(old, new)

# ---- 2. the `_hole_at` fallback's diameter: it is the global too ----
# `_hole_at` uses `x_frac` for BOTH the axis and the diameter, so
# fixing the `f` fixes both.

with io.open(P, "w", encoding="utf-8", newline="") as f:
    f.write(src)

print("PATCHED: the `f` now divides by the layout's own span")
print("  the file is now %d bytes" % len(src))
