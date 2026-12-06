"""PATCH: THE HARD-CODED UNIT INDEX 41, IN FIVE PLACES.

*** (2026-12-01) *** `v30_layout.py` referred to the unit 41 in five
*** places -- the root's bore, the root's sag, the negative control and
*** the artefact. *** The V30's layout has **30 units**, so
*** `lay.unit(41)` raises IndexError and the module CRASHES before it
*** reaches a single check. ***

*** *** THE SAME CLASS OF BUG AS `the_report_indexes` *** -- a literal
*** index from the V29's 42-unit design, left in the V30's code. *** It
*** was found by the crash, not by a check, because the crash happens
*** while BUILDING the check's inputs. *** See
*** [[the-report-indexes-were-hard-coded]].

*** THE FIX: *** the root's index is `lay.unit_count - 1`, everywhere.
"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "v30_layout.py")

with io.open(P, "r", encoding="utf-8", newline="") as f:
    src = f.read()

nl = "\r\n" if "\r\n" in src else "\n"

# ---- 1. the two prints in `main` ------------------------------------
old = '''    print("     the local law (the V29): p = %.6f, the root's bore %8.4f"
          % (lay_v29.p, lay_v29.bore_radius_at(lay_v29.unit(41).mid)))
    print("     the accumulated law:  p = %.6f, the root's bore %8.4f"
          % (lay.p, lay.bore_radius_at(lay.unit(41).mid)))'''
new = '''    # *** THE ROOT's INDEX IS DERIVED, NOT LITERAL. *** (2026-12-01)
    # *** It was the unit 41 -- the V29's 42-unit design's root -- and
    # *** the V30's layout has 30 units, so `lay.unit(41)` raised
    # *** IndexError and the module CRASHED before it reached a single
    # *** check. *** The crash was the only thing that found it.
    _root_i = lay.unit_count - 1
    print("     the local law (the V29): p = %.6f, the root's bore %8.4f"
          % (lay_v29.p, lay_v29.bore_radius_at(
              lay_v29.unit(lay_v29.unit_count - 1).mid)))
    print("     the accumulated law:  p = %.6f, the root's bore %8.4f"
          % (lay.p, lay.bore_radius_at(lay.unit(_root_i).mid)))'''
assert src.count(old.replace("\n", nl)) == 1
src = src.replace(old.replace("\n", nl), new.replace("\n", nl))

# ---- 2. the negative control ----------------------------------------
old = '''    ctrl = (lay.bore_radius_at(lay.unit(41).mid)
            - lay.core_radius_at(lay.unit(41).mid) - sags[41] - 0.30)'''
new = '''    _root_i = lay.unit_count - 1
    ctrl = (lay.bore_radius_at(lay.unit(_root_i).mid)
            - lay.core_radius_at(lay.unit(_root_i).mid)
            - sags[_root_i] - 0.30)'''
assert src.count(old.replace("\n", nl)) == 1
src = src.replace(old.replace("\n", nl), new.replace("\n", nl))

# ---- 3. the artefact --------------------------------------------------
old = '''           "the_root_bore": lay.bore_radius_at(lay.unit(41).mid),
           "the_root_sag": sags[41], "the_fits": fits,'''
new = '''           "the_root_bore": lay.bore_radius_at(
               lay.unit(lay.unit_count - 1).mid),
           "the_root_sag": sags[lay.unit_count - 1], "the_fits": fits,'''
assert src.count(old.replace("\n", nl)) == 1
src = src.replace(old.replace("\n", nl), new.replace("\n", nl))

with io.open(P, "w", encoding="utf-8", newline="") as f:
    f.write(src)

print("PATCHED: the unit 41 -> lay.unit_count - 1, in three places")
print("  the file is now %d bytes" % len(src))
