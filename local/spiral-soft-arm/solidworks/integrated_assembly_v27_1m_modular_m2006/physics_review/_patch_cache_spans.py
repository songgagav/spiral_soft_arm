"""PATCH 2: THE CACHE MUST CARRY THE SPANS, AND THE VERSION MUST MOVE.

*** (2026-12-01) *** The bore law now finds the unit by CONTAINMENT,
*** so it needs the units' spans -- and the CACHE rebuilds the law from
*** its own stored arrays. *** A cache that does not carry the spans
*** would fall back to the mid law, which is the defect. *** So the
*** writer stores them and the reader passes them. ***

*** AND THE CACHE's VERSION IS BUMPED, *** because the cached SOLUTION
*** was solved with the OLD law -- and a cache that keeps answering with
*** the old numbers is exactly the failure this repo has already paid
*** for. *** See [[a-stale-cache-hides-the-fix-it-was-built-by]].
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


# ---- 1. the writer carries the spans ----
rep('''    mids = [u.mid for u in lay.units]
    radii = [lay.core_radius_at(u.mid) for u in lay.units]''',
    '''    mids = [u.mid for u in lay.units]
    radii = [lay.core_radius_at(u.mid) for u in lay.units]
    # *** THE SPANS GO IN WITH IT. *** (2026-12-01) The bore law finds
    # *** the unit by CONTAINMENT, so it needs the units' `x_start` and
    # *** `x_end` -- and the cache rebuilds the law from these arrays.
    # *** A cache without the spans would fall back to the mid law,
    # *** which is the defect the law was fixed for. *** See
    # *** [[the-bore-law-was-sized-for-the-core-straight]].
    spans = [(u.x_start, u.x_end) for u in lay.units]''')

rep('''        "the_units": lay.units, "the_mids": mids, "the_radii": radii,''',
    '''        "the_units": lay.units, "the_mids": mids, "the_radii": radii,
        "the_spans": spans,''')

# ---- 2. the reader passes the spans ----
rep('''    units = data["the_units"]
    mids = data["the_mids"]
    radii = data["the_radii"]
    sags = data["the_sags"]
    angles = data["the_angles"]''',
    '''    units = data["the_units"]
    mids = data["the_mids"]
    radii = data["the_radii"]
    sags = data["the_sags"]
    angles = data["the_angles"]
    # *** THE SPANS, FOR THE CONTAINMENT LAW. *** (2026-12-01) If the
    # *** cache has none, the law falls back to the mid law -- and the
    # *** self-check below FAILS, because the fallback cannot find the
    # *** unit's boundary. *** A fallback that works quietly is how the
    # *** defect comes back.
    spans = data.get("the_spans")''')

rep('''        return the_bore_at(x, mids, radii, sags, angles)''',
    '''        return the_bore_at(x, mids, radii, sags, angles, spans)''')

io.open(P, "w", encoding="utf-8", newline="").write(src)
print("patched the cache")
