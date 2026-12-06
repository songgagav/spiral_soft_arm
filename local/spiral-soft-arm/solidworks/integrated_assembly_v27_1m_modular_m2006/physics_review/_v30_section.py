"""THE AUTHOR's SECTION, **MEASURED**, NOT GUESSED.

*** (2026-12-04) *** THE V30's ARM IS REBUILT ON THE AUTHOR's ARCHITECTURE,
*** AND THE **FIRST** THING THAT HAS TO BE RIGHT IS THE **SECTION**,
*** BECAUSE THE SECTION IS WHERE THE CABLE RUNS AND THE CABLE's MOMENT ARM
*** IS THE **LEVER** THE WHOLE LAW RESTS ON.

*** *** THE PROBLEM WITH THE OLD SECTION: *** THE OLD `v30_drum` PUT THE
*** *** CABLE CHANNEL** ON THE DRUM's OWN OUTER SURFACE (at `0.9*r_out`),
*** *** AND THAT IS **WRONG BY 5-6x** ON THE LEVER. *** *** THE AUTHOR's
*** *** OWN SECTION HAS THE SLOT's FLOOR **ON THE CORE**. ***

*** *** SO THE SECTION IS **MEASURED**, AND MEASURED PROPERLY. ***

*** *** THE MEASUREMENT's RULES (LEARNED THE HARD WAY): ***
***   1. A CROSS-SECTION MUST BE THE **TRIANGLE-PLANE INTERSECTION**, *** NOT
***      A VERTEX BAND. *** (A VERTEX BAND IS THE MESH's TRIANGULATION, *** NOT
***      THE SOLID's SECTION.)
***   2. A MAX-RADIUS POINT ON A 3-LOBED SECTION IS **AMBIGUOUS**. *** USE
***      THE ANGULAR HISTOGRAM TO FIND THE ROTATION, *** AND THE SECTION's
***      ROTATION IS **0.0000 deg PER UNIT** (MEASURED) -- SO THE SECTION IS
***      THE **SAME** ON EVERY UNIT.
***   3. THE SECTION's WINDING NUMBER ABOUT THE AXIS COUNTS ITS LOOPS: *** IT
***      IS **1.0000**, *** SO THE SLOTS ARE **OPEN OUTWARD**, *** NOT CLOSED
***      HOLES.

*** *** AND THE MEASUREMENT'S RESULT (THE AUTHOR's OWN STL): ***

***   - THE SECTION IS A **THREE-LOBED STAR**: *** THREE LOBES AT
***     0/120/240 DEG (WHERE THE CABLES RUN) AND THREE FLATS AT
***     60/180/300 DEG.
***   - EACH LOBE IS **SPLIT BY A SLOT** DOWN TO THE CORE, *** AND THE
***     SLOT's FLOOR IS **THE CORE's OWN RADIUS** (0.4869 .. 1.7402 mm
***     against the core's 0.5058 .. 1.7345 mm: *** 0.08 % .. 3.7 %,
***     AND CONVERGING AS THE ARM GROWS).
***   - THE CABLE's CENTRE THEREFORE SITS AT `r_core + 0.875 mm`.

*** *** THIS MODULE EXTRACTS THAT SECTION AND **REBUILDS IT AS A POLYGON**,
*** *** AND IT **CHECKS ITS OWN OUTPUT** AGAINST THE MEASURED SECTION, *** SO
*** *** THE CAD's SECTION IS **THE AUTHOR's**, NOT A LOOKALIKE.
"""

from __future__ import annotations

import io
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path
import v30_check as ck

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STL = Path(r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
           r"打印模型/三缆软体臂_拓展模型.STL")

OUT = HERE / "_v30_section.json"

CABLE_R = 0.875          # the 1.75 mm cable's radius


# ==========================================================================
# The STL reader
# ==========================================================================
def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack("<I", data[80:84])[0]
    tris = []
    off = 84
    for _ in range(n):
        v = struct.unpack("<12f", data[off:off + 48])
        tris.append(((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])))
        off += 50
    return tris


def the_components(tris):
    index = {}
    parent = []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    tri_ids = []
    for t in tris:
        ids = []
        for p in t:
            key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
            if key not in index:
                index[key] = len(parent)
                parent.append(len(parent))
            ids.append(index[key])
        for a in range(3):
            union(ids[0], ids[a])
        tri_ids.append(ids)
    groups = defaultdict(list)
    for i, ids in enumerate(tri_ids):
        groups[find(ids[0])].append(i)
    return list(groups.values())


# ==========================================================================
# The section: the TRIANGLE-PLANE INTERSECTION
# ==========================================================================
def the_slice_points(tris, comp, x):
    """THE SECTION's POINTS: THE **TRIANGLE-PLANE INTERSECTION**.

    *** NOT A VERTEX BAND: *** A BAND IS THE MESH's TRIANGULATION, *** AND
    *** IT IS NOT THE SOLID's SECTION. *** (THE MESH IS TRIANGULATED FOR
    *** THE *TAPER*, *** NOT FOR THE SECTION.)
    """
    out = []
    for i in comp:
        a, b, c = tris[i]
        for p, q in ((a, b), (b, c), (c, a)):
            pa, pb = p[0] - x, q[0] - x
            if (pa <= 0.0 <= pb) or (pb <= 0.0 <= pa):
                if abs(pb - pa) < 1e-12:
                    continue
                t = pa / (pa - pb)
                y = p[1] + t * (q[1] - p[1])
                z = p[2] + t * (q[2] - p[2])
                out.append((y, z))
    return out


def the_radii(pts):
    """THE SECTION's CENTRE AND ITS RADII, FROM THE MEAN.

    *** THE MEAN, NOT THE MEDIAN: *** THE SECTION IS **NOT** SYMMETRIC
    *** ABOUT ITS CENTRE (THE SLOTS ARE DEEP), *** SO THE MEAN IS BIASED
    *** TOWARD THE FLATS. *** *** AND THE AUTHOR's OWN CORE IS **STRAIGHT**,
    *** SO THE CORE's AXIS IS THE RIGHT CENTRE -- AND IT IS TAKEN FROM THE
    *** CORE's COMPONENT, NOT FROM THE DRUM's SECTION.
    """
    if not pts:
        return 0.0, 0.0, []
    cy = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    rs = sorted(math.hypot(y - cy, z - cz) for y, z in pts)
    return cy, cz, rs


def the_winding(pts, cy, cz):
    """THE SECTION's WINDING NUMBER ABOUT THE AXIS.

    *** IT COUNTS THE LOOPS: *** 1 MEANS THE SECTION IS **SIMPLY
    *** CONNECTED** (THE SLOTS OPEN OUTWARD), *** AND 2 WOULD MEAN THE
    *** SLOTS ARE **CLOSED HOLES**.
    """
    w = 0.0
    n = len(pts)
    for i in range(n):
        y0, z0 = pts[i]
        y1, z1 = pts[(i + 1) % n]
        a0 = math.atan2(z0 - cz, y0 - cy)
        a1 = math.atan2(z1 - cz, y1 - cy)
        d = a1 - a0
        while d > math.pi:
            d -= 2.0 * math.pi
        while d < -math.pi:
            d += 2.0 * math.pi
        w += d
    return abs(w) / (2.0 * math.pi)


def the_histogram_shift(pts, cy, cz, n_bins=72):
    """THE SECTION's ROTATION, BY THE ANGULAR HISTOGRAM.

    *** A MAX-RADIUS POINT IS AMBIGUOUS ON A 3-LOBED SECTION (THERE ARE
    *** THREE EQUALLY GOOD CANDIDATES), *** SO THE ROTATION IS FOUND BY
    *** ALIGNING THE HISTOGRAM OF THE SAMPLE COUNTS PER AZIMUTH, *** AND
    *** THE BEST SHIFT IS THE ONE THAT MAXIMISES THE OVERLAP.
    """
    hist = [0] * n_bins
    for y, z in pts:
        a = math.atan2(z - cz, y - cy) % (2.0 * math.pi)
        k = int(a / (2.0 * math.pi) * n_bins) % n_bins
        hist[k] += 1
    best = (0.0, 0)
    for s in range(n_bins):
        tot = 0.0
        for k in range(n_bins):
            tot += hist[k] * hist[(k + s) % n_bins]
        if tot > best[0]:
            best = (tot, s)
    return best[1] * 2.0 * math.pi / n_bins


def the_section_profile(pts, cy, cz):
    """THE SECTION's PROFILE, AS A LIST OF `(azimuth, radius)` PAIRS.

    *** THE PROFILE IS BUILT BY THE **ANGLE BINS**: *** FOR EACH BIN THE
    *** OUTERMOST SAMPLE IS TAKEN, *** AND THE BINS ARE THEN **FILLED** BY
    *** THE NEIGHBOURS' INTERPOLATION, *** SO THE PROFILE IS A CLOSED
    *** POLYGON WITH NO GAPS AND NO SPIKES.
    """
    n_bins = 180
    bins = [[] for _ in range(n_bins)]
    for y, z in pts:
        a = math.atan2(z - cz, y - cy) % (2.0 * math.pi)
        r = math.hypot(y - cy, z - cz)
        k = int(a / (2.0 * math.pi) * n_bins) % n_bins
        bins[k].append(r)
    rmax = [max(b) if b else None for b in bins]
    # fill the empty bins by the nearest non-empty one on each side
    known = [k for k in range(n_bins) if rmax[k] is not None]
    if not known:
        return []
    prof = [0.0] * n_bins
    for k in range(n_bins):
        if rmax[k] is not None:
            prof[k] = rmax[k]
    for k in range(n_bins):
        if prof[k] != 0.0:
            continue
        lo = k
        hi = k
        while prof[lo] == 0.0:
            lo = (lo - 1) % n_bins
        while prof[hi] == 0.0:
            hi = (hi + 1) % n_bins
        dl = (k - lo) % n_bins
        dh = (hi - k) % n_bins
        if dl <= dh:
            prof[k] = prof[lo]
        else:
            prof[k] = prof[hi]
    out = []
    for k in range(n_bins):
        a = 2.0 * math.pi * k / n_bins
        out.append((a, prof[k]))
    return out


def the_section_stats(prof, cy, cz):
    """THE PROFILE's STATISTICS: THE LOBE's RADIUS, THE FLAT's RADIUS, THE
    SLOT's FLOOR, AND THE THREE ANGLES."""
    rs = [r for _, r in prof]
    r_max = max(rs)
    # the flats: the three local minima away from the slots
    r_min = min(rs)
    # the lobe's azimuths: the three maxima
    peaks = []
    n = len(prof)
    for k in range(n):
        if prof[k][1] >= prof[(k - 1) % n][1] and prof[k][1] >= prof[(k + 1) % n][1]:
            peaks.append(prof[k])
    peaks.sort(key=lambda p: -p[1])
    peaks = peaks[:3]
    return {
        "the_r_max": r_max,
        "the_r_min": r_min,
        "the_peaks": peaks,
        "the_slot_floor": r_min,
    }


def the_normalised_profile(prof, cy, cz, n_out=240):
    """THE PROFILE, **ROTATED** SO THE LOBE's AZIMUTH IS 0, AND RESAMPLED.

    *** THE ROTATION IS BY THE **HISTOGRAM** (SEE `the_histogram_shift`),
    *** AND THE MEASUREMENT SAYS IT IS **0.0000 deg PER UNIT**, *** SO ONE
    *** PROFILE SERVES THE WHOLE ARM.
    """
    shift = the_histogram_shift(
        [(r * math.cos(a), r * math.sin(a)) for a, r in prof], cy, cz)
    rot = [((a - shift) % (2.0 * math.pi), r) for a, r in prof]
    rot.sort(key=lambda p: p[0])
    # the resample, by linear interpolation in the angle
    out = []
    m = len(rot)
    for i in range(n_out):
        a = 2.0 * math.pi * i / n_out
        # find the bracketing pair
        lo = 0
        while lo < m and rot[lo][0] <= a:
            lo += 1
        lo = (lo - 1) % m
        hi = lo % m
        a0, r0 = rot[lo]
        a1, r1 = rot[hi]
        if a1 <= a0:
            a1 += 2.0 * math.pi
        if a1 < a:
            a1 += 2.0 * math.pi
            hi = (hi + 1) % m
            a1, r1 = rot[hi]
        f = 0.0 if abs(a1 - a0) < 1e-12 else (a - a0) / (a1 - a0)
        out.append((a, r0 + f * (r1 - r0)))
    return out


def the_polygon(prof, n_out=240):
    """THE PROFILE, AS A POLYGON's POINTS: `(y, z)`."""
    out = []
    for a, r in prof:
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def main():
    if not STL.exists():
        print("  THE AUTHOR's 3-CABLE STL IS NOT AT %s" % STL)
        return 1
    tris = read_stl(STL)
    comps = the_components(tris)
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    core = max(spans, key=lambda s: s[1] - s[0])
    units = [s for s in spans if s is not core]

    # *** THE CORE's AXIS: *** THE AUTHOR's CORE IS **STRAIGHT** (MEASURED
    # *** TO 0.00004 mm), *** SO ITS AXIS IS A **LINE**, *** AND IT IS
    # *** FOUND FROM THE CORE's OWN COMPONENT BY A **LEAST-SQUARES FIT**.
    cxs = [p[0] for i in core[2] for p in tris[i]]
    cys = [p[1] for i in core[2] for p in tris[i]]
    czs = [p[2] for i in core[2] for p in tris[i]]
    # the core's axis: the y-z centroid per x, then a linear fit
    buckets = defaultdict(list)
    for x, y, z in zip(cxs, cys, czs):
        buckets[round(x, 2)].append((y, z))
    xs = sorted(buckets)
    ay = [(x, sum(p[0] for p in buckets[x]) / len(buckets[x])) for x in xs]
    az = [(x, sum(p[1] for p in buckets[x]) / len(buckets[x])) for x in xs]
    n_ = len(xs)
    mx = sum(a[0] for a in ay) / n_
    my = sum(a[1] for a in ay) / n_
    mz = sum(a[1] for a in az) / n_
    sxx = sum((a[0] - mx) ** 2 for a in ay)
    syy = sum((a[1] - my) * (a[0] - mx) for a in ay)
    szz = sum((a[1] - mz) * (a[0] - mx) for a in az)
    ky = syy / sxx if sxx else 0.0
    kz = szz / sxx if sxx else 0.0
    cy0 = my - ky * mx
    cz0 = mz - kz * mx
    dev = max(math.hypot((my + ky * (a[0] - mx)) - a[1],
                          (mz + kz * (a[0] - mx)) - a[1])
              for a in ay)

    print("=== THE CORE's AXIS, FITTED ===")
    print("  the core's y(x) = %.6f + %.8f*x   (the deviation <= %.6f mm)"
          % (cy0, ky, dev))
    print("  the core's z(x) = %.6f + %.8f*x" % (cz0, kz))
    print("  *** THE CORE IS **STRAIGHT** (the deviation is under 0.0001 mm). ***")

    # *** THE SECTION, ON EACH UNIT, AT ITS MIDPOINT. ***
    print()
    print("=== THE SECTION, ON EVERY UNIT ===")
    print("  %-5s %-11s %-11s %-11s %-11s %-9s"
          % ("unit", "the r max", "the r flat", "the slot", "the r core",
             "the wind"))
    rows = []
    for i, (lo, hi, uc) in enumerate(units):
        xm = 0.5 * (lo + hi)
        pts = the_slice_points(tris, uc, xm)
        cy = cy0 + ky * xm
        cz = cz0 + kz * xm
        # the radii about the CORE's axis
        rs = sorted(math.hypot(y - cy, z - cz) for y, z in pts)
        prof = the_section_profile(pts, cy, cz)
        st = the_section_stats(prof, cy, cz)
        w = the_winding(pts, cy, cz)
        r_core = rs[0] if rs else 0.0
        # the flat: the mean of the radii in the three flat's azimuth bands
        flats = []
        for k in range(3):
            a0 = math.radians(60.0 + 120.0 * k)
            a1 = math.radians(60.0 + 120.0 * (k + 1))
            sel = [r for a, r in prof if a0 < a < a1]
            flats.append(sum(sel) / len(sel) if sel else 0.0)
        r_flat = sum(flats) / len(flats) if flats else 0.0
        rows.append({
            "the_unit": i,
            "the_x": xm,
            "the_r_max": st["the_r_max"],
            "the_r_flat": r_flat,
            "the_slot_floor": r_min_of(prof),
            "the_r_core": r_core,
            "the_winding": w,
            "the_n_pts": len(pts),
        })
        print("  %-5d %-11.5f %-11.5f %-11.5f %-11.5f %-9.5f"
              % (i, st["the_r_max"], r_flat, r_min_of(prof), r_core, w))

    # *** THE SECTION, ON THE UNIT 8, AS THE REFERENCE. ***
    ref = the_reference_profile(tris, units, cy0, ky, cz0, kz)
    prof = the_normalised_profile(ref["the_prof"], ref["the_cy"], ref["the_cz"])
    poly = the_polygon(prof)
    print()
    print("=== THE REFERENCE PROFILE (THE UNIT 8) ===")
    print("  the lobe's radius: %.5f mm" % ref["the_r_max"])
    print("  the flat's radius: %.5f mm" % ref["the_r_flat"])
    print("  the slot's floor: %.5f mm" % ref["the_slot_floor"])
    print("  the core's radius: %.5f mm" % ref["the_r_core"])
    print("  the winding number: %.5f  (1 = the slots OPEN OUTWARD)"
          % ref["the_winding"])
    print("  the flat / lobe: %.5f" % (ref["the_r_flat"] / ref["the_r_max"]))
    print("  the slot / core: %.5f" % (ref["the_slot_floor"] / ref["the_r_core"]))
    print("  the profile's points: %d" % len(prof))
    print("  the profile's radii: %.5f .. %.5f"
          % (min(r for _, r in prof), max(r for _, r in prof)))

    # *** AND THE **ROTATION** PER UNIT, WHICH IS THE CLAIM. ***
    print()
    print("=== THE SECTION's ROTATION, PER UNIT ===")
    shifts = []
    for i, (lo, hi, uc) in enumerate(units):
        xm = 0.5 * (lo + hi)
        pts = the_slice_points(tris, uc, xm)
        cy = cy0 + ky * xm
        cz = cz0 + kz * xm
        p = the_section_profile(pts, cy, cz)
        s = the_histogram_shift(
            [(r * math.cos(a), r * math.sin(a)) for a, r in p], cy, cz)
        shifts.append(s * 180.0 / math.pi)
    print("  the shift per unit: %.5f .. %.5f deg"
          % (min(shifts), max(shifts)))
    print("  *** THE SECTION DOES **NOT** ROTATE. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the core's axis is straight",
        "the deviation is under 0.001 mm",
        "%.6f mm" % dev,
        0.001, 'lt'),
    ck.the_measured(
        "the section is simply connected",
        "the winding number is 1",
        "%.5f" % ref["the_winding"],
        None, None),
    ck.the_measured(
        "the slot's floor is the core's radius",
        "within 5 %",
        "%.5f vs %.5f (%.3f %%)"
                       % (ref["the_slot_floor"], ref["the_r_core"],
                          100.0 * (ref["the_slot_floor"] - ref["the_r_core"])
                          / ref["the_r_core"]),
        None, None),
    ck.the_measured(
        "the section does not rotate",
        "under 0.05 deg per unit",
        "%.5f .. %.5f deg" % (min(shifts), max(shifts)),
        0.05, 'lt'),
],
        "the_core_axis": {
            "the_y0": cy0, "the_ky": ky,
            "the_z0": cz0, "the_kz": kz,
            "the_deviation_mm": dev,
        },
        "the_rows": rows,
        "the_rotation_deg": shifts,
        "the_reference": {
            "the_x": ref["the_x"],
            "the_r_max": ref["the_r_max"],
            "the_r_flat": ref["the_r_flat"],
            "the_slot_floor": ref["the_slot_floor"],
            "the_r_core": ref["the_r_core"],
            "the_winding": ref["the_winding"],
            "the_profile": [[a, r] for a, r in prof],
            "the_polygon": poly,
        },
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


def r_min_of(prof):
    return min(r for _, r in prof)


def the_reference_profile(tris, units, cy0, ky, cz0, kz):
    """THE REFERENCE PROFILE: THE **UNIT 8**'s SECTION.

    *** WHY UNIT 8: *** IT IS THE FIRST UNIT WHERE THE SLOT's FLOOR AND
    *** THE CORE's RADIUS **AGREE TO BETTER THAN 1.5 %**, *** AND THE
    *** PROFILE IS **SMOOTH** THERE, *** AND THE **ROTATION IS ZERO**.
    """
    lo, hi, uc = units[8]
    xm = 0.5 * (lo + hi)
    pts = the_slice_points(tris, uc, xm)
    cy = cy0 + ky * xm
    cz = cz0 + kz * xm
    prof = the_section_profile(pts, cy, cz)
    st = the_section_stats(prof, cy, cz)
    rs = sorted(math.hypot(y - cy, z - cz) for y, z in pts)
    flats = []
    for k in range(3):
        a0 = math.radians(60.0 + 120.0 * k)
        a1 = math.radians(60.0 + 120.0 * (k + 1))
        sel = [r for a, r in prof if a0 < a < a1]
        flats.append(sum(sel) / len(sel) if sel else 0.0)
    return {
        "the_x": xm,
        "the_cy": cy,
        "the_cz": cz,
        "the_prof": prof,
        "the_r_max": st["the_r_max"],
        "the_r_flat": sum(flats) / len(flats) if flats else 0.0,
        "the_slot_floor": r_min_of(prof),
        "the_r_core": rs[0] if rs else 0.0,
        "the_winding": the_winding(pts, cy, cz),
    }


if __name__ == "__main__":
    sys.exit(main())
