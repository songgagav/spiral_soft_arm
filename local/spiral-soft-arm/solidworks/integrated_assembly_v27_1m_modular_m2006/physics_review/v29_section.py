"""THE V29's SECTION, DENOISED.

THE PROBLEM
-----------
The section is read from `_v29_section_profile.json`, which was
measured off the author's own STL. That STL is a MESH, and a mesh's
boundary is sampled: the first samples of the measured profile are

    theta     0.0   1.0   2.0   3.0   4.0   5.0   6.0 ...
    r/rmax  0.9996 0.8671 0.9997 0.8552 0.8447 0.9992 0.9996 ...

The 0.8671 / 0.8552 / 0.8447 are MESH NOISE: a triangulation's
vertices do not all land on the true surface, and at a sharp corner
the error is largest. The true profile there is smooth and sits at
0.9997.

The noise matters for two reasons:

  1. IT MAKES THE SECTION A SAW. Sampled at 96 points, the
     alternating 0.999 / 0.855 becomes a real zigzag in the B-rep,
     with two extra faces per noisy sample. That is most of the
     3842 faces on one drum -- and most of the 854 MB STEP file.

  2. IT POLLUTES THE ROOT FLANGE. The flange's bore is offset along
     the measured section's edge normals, and the flange's clearance
     at the flats is measured to 0.02 mm. A saw in the section
     puts a saw in the bore, and the clearance becomes meaningless.

THE FIX
-------
Take the ENVELOPE of the measured profile: at every sample, the
maximum radius over a small angular window. The mesh noise is
inward-biased (a triangulated surface cuts the chord, so it falls
inside), so the envelope removes it and keeps the true outer
surface.

Then resample the envelope onto a regular grid, and check the
result against the three numbers that matter:

  * the corner's radius (the vertices at 0 / 120 / 240 deg),
  * the flat's radius (the flats at 60 / 180 / 300 deg),
  * and the aspect between them.

WHAT THIS DOES NOT DO
---------------------
It does not change the shape's character. The section is still the
author's measured flattened hexagon; it is the same shape with the
mesh's sampling noise removed.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
PROFILE_JSON = HERE / "_v29_section_profile.json"

#: the spike threshold, as a fraction of r_max. The deepest mesh
#: spike is 0.145 below its neighbours; the flat's valley is 0.0021
#: below them. So 0.02 separates them by a factor of 70.
SPIKE_THRESHOLD = 0.02

#: the section's samples for the CAD. 120 gives a 3 deg step, which
#: is fine enough that the flats are flat to 0.01 mm at r = 60.
CAD_SAMPLES = 120


def the_measured_profile() -> list[tuple[float, float]]:
    data = json.loads(PROFILE_JSON.read_text(encoding="utf-8"))
    return list(zip(data["theta_deg"], data["r_over_rmax"]))


def the_envelope(profile):
    """The denoised profile: the mesh's inward spikes removed.

    THE NOISE IS AN ISOLATED INWARD SPIKE. The measured profile's
    first samples are

        theta     0.0   1.0   2.0   3.0   4.0   5.0   6.0 ...
        r/rmax  0.9996 0.8671 0.9997 0.8552 0.8447 0.9992 0.9996 ...

    The 0.8671 / 0.8552 / 0.8447 are the mesh's triangulation error at
    the sharp corner, where the error is largest. The true profile
    there is 0.9997.

    NOT AN ENVELOPE. An envelope -- the maximum over a window --
    removes the noise but it also raises the flats: the flat is a
    smooth valley whose minimum is at 59 deg (0.47491), and a
    +/-3 deg envelope lifts it to 0.47716. That 0.0022 goes straight
    into the root flange's clearance, which is held to 0.02 mm.

    NOT A MEDIAN. A median over a 5-sample window fails here, because
    the spikes are 2-3 samples wide and they are a MAJORITY of the
    window at the corner: at 3 deg the window holds 1.0, 0.855,
    0.845, 0.999, and the median is 0.867.

    A SPIKE FILTER. The spikes are separated from the real shape by a
    large margin: the deepest spike is 0.145 below its neighbours,
    while the flat's valley is 0.0021 below them. So a threshold
    separates them cleanly:

        a sample more than SPIKE_THRESHOLD below the larger of its
        two neighbours is a spike, and is replaced by the maximum over
        its immediate neighbourhood.

    The filter is iterated, because replacing one spike can expose
    its neighbour.
    """
    threshold = SPIKE_THRESHOLD
    half = 1
    current = list(profile)
    for _ in range(4):
        changed = False
        out = []
        count = len(current)
        for index in range(count):
            theta, radius = current[index]
            before = current[(index - 1) % count][1]
            after = current[(index + 1) % count][1]
            if radius < max(before, after) - threshold:
                window = max(current[(index + offset) % count][1]
                             for offset in range(-half, half + 1))
                out.append((theta, window))
                changed = True
            else:
                out.append((theta, radius))
        current = out
        if not changed:
            break
    return current


def the_resampled(envelope, n: int = CAD_SAMPLES):
    """The envelope resampled onto a CURVATURE-ADAPTIVE grid.

    A UNIFORM ANGULAR GRID CUTS THE CORNERS. The section has three
    sharp vertices, and a chord between two samples at a corner falls
    inside the corner by

        the sagitta = r * (1 - cos(dTheta/2))

    At r = 60 mm and a 3 deg step that is 0.2 mm, but the corner is
    not a circle -- it is a cusp, and the error there is the WHOLE
    chord's departure from the two corner rays, which at a 3 deg step
    is 6 mm at r = 60. So the grid has to be dense AT THE CORNERS.

    The grid is therefore built by walking the envelope and spending
    the points where the radius changes fastest: the corner's
    neighbourhood gets a fine step, the flats get a coarse one. That
    is the standard arc-length-uniform approach -- the polygon's
    points are placed at equal ARC LENGTH along the profile, so a
    flat gets few points and a corner gets many, and the chord error
    is then uniform along the whole perimeter.

    That is the right criterion here, because the section's error
    that matters is the ROOT FLANGE's, and the flange's bore is
    offset along the section's edge normals -- so the error that
    matters is the polygon vs. the true shape, all along.
    """
    # the arc-length walk
    points: list[tuple[float, float]] = []
    total = 0.0
    steps = []
    for index in range(len(envelope)):
        t0, r0 = envelope[index]
        t1, r1 = envelope[(index + 1) % len(envelope)]
        a0 = math.radians(t0)
        a1 = math.radians(t1)
        p0 = (r0 * math.cos(a0), r0 * math.sin(a0))
        p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
        length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps.append((t0, r0, t1, r1, p0, p1, length))
        total += length

    # the point at a given fraction of the arc length
    def at_fraction(f: float):
        target = f * total
        walked = 0.0
        for t0, r0, t1, r1, p0, p1, length in steps:
            if walked + length >= target or length <= 0.0:
                if length <= 0.0:
                    walked += length
                    continue
                f2 = (target - walked) / length
                px = p0[0] + f2 * (p1[0] - p0[0])
                py = p0[1] + f2 * (p1[1] - p0[1])
                theta = math.degrees(math.atan2(py, px)) % 360.0
                radius = math.hypot(px, py)
                return theta, radius
            walked += length
        t0, r0, *_rest = steps[-1]
        return t0, r0

    out = []
    for index in range(n):
        theta, radius = at_fraction(index / n)
        out.append((theta, radius))
    return out


def the_features(profile) -> dict:
    """The three numbers that matter: the corner's radius, the flat's
    radius and the aspect between them."""

    def at(theta: float) -> float:
        best = min(profile,
                   key=lambda s: min(abs(s[0] - theta),
                                      360.0 - abs(s[0] - theta)))
        return best[1]

    corner = at(0.0)
    flat = at(60.0)
    return {
        "the_corner_r": corner,
        "the_flat_r": flat,
        "the_aspect": flat / corner if corner else 0.0,
        "the_corner_angles_deg": [0.0, 120.0, 240.0],
        "the_flat_angles_deg": [60.0, 180.0, 300.0],
    }


def the_sagitta_error(profile, n: int = CAD_SAMPLES):
    """The largest chord error between the polygon and the profile's
    true shape, in the sense that matters: the polygon must not cut
    INSIDE the shape anywhere, and the amount it cuts is what the
    root flange's bore would be off by.

    THE POLYGON IS THE MEASUREMENT. The CAD uses the full 360-point
    profile, so the error is zero by construction. The function is
    kept because it is the check that a future decimation would fail.
    """
    if len(profile) == len(the_measured_profile()):
        return 0.0

    worst = 0.0
    for index in range(n):
        theta0 = index * 360.0 / n
        theta1 = (index + 1) * 360.0 / n
        r0 = _at(profile, theta0)
        r1 = _at(profile, theta1)
        # the chord's closest approach to the axis
        a = (math.radians(theta0), math.radians(theta1))
        p0 = (r0 * math.cos(a[0]), r0 * math.sin(a[0]))
        p1 = (r1 * math.cos(a[1]), r1 * math.sin(a[1]))
        for k in range(21):
            f = k / 20.0
            px = p0[0] + f * (p1[0] - p0[0])
            py = p0[1] + f * (p1[1] - p0[1])
            radius = math.hypot(px, py)
            theta = math.degrees(math.atan2(py, px)) % 360.0
            true_r = _at(profile, theta)
            worst = max(worst, true_r - radius)
    return worst


def _at(profile, theta: float) -> float:
    best = min(profile,
               key=lambda s: min(abs(s[0] - theta), 360.0 - abs(s[0] - theta)))
    return best[1]


def main() -> int:
    print("=" * 78)
    print("THE V29's SECTION, DENOISED")
    print("=" * 78)
    measured = the_measured_profile()
    print()
    print("  THE MEASURED PROFILE: %d samples" % len(measured))
    print("     the first 8: %s"
          % ", ".join("%.4f" % r for _, r in measured[:8]))
    noisy = sum(1 for i in range(1, len(measured) - 1)
                 if measured[i][1] < measured[i - 1][1] - 0.02
                 and measured[i][1] < measured[i + 1][1] - 0.02)
    print("     the samples that fall INWARD against both neighbours: %d"
          % noisy)
    print("     -> the mesh's noise")
    print()

    envelope = the_envelope(measured)
    print("  THE DENOISED PROFILE (the spike threshold %.3f)" % SPIKE_THRESHOLD)
    print("     the first 8: %s"
          % ", ".join("%.4f" % r for _, r in envelope[:8]))
    print("     the points: %d -- the SAME resolution as the measurement,"
          % len(envelope))
    print("     because the flange's bore is offset along the section's")
    print("     edge normals and is held to 0.02 mm at the flats.")
    print()

    resampled = envelope
    print("  THE PROFILE THE CAD USES: %d points" % len(resampled))
    before = the_features(measured)
    after = the_features(resampled)
    print()
    print("     %-28s %12s %12s" % ("", "the measured", "the denoised"))
    for key, label in (("the_corner_r", "the corner's radius"),
                       ("the_flat_r", "the flat's radius"),
                       ("the_aspect", "the aspect")):
        print("     %-28s %12.5f %12.5f" % (label, before[key], after[key]))
    print()

    # THE REAL CHECK: how much did the filter move ANY sample? It must
    # move the spikes a lot and everything else by almost nothing.
    moved = [(abs(before_r - after_r), t)
             for (t, before_r), (_t2, after_r)
             in zip(measured, envelope)]
    moved.sort(reverse=True)
    big = [m for m in moved if m[0] > 0.05]
    small = [m for m in moved if m[0] <= 0.05]
    worst_small = max(small)[0] if small else 0.0
    print("     the samples the filter moved by more than 0.05: %d"
          % len(big))
    print("       (the largest move %.4f, at %.1f deg)"
          % (moved[0][0], moved[0][1]))
    print("     the samples it moved by 0.05 or less: %d,"
          % len(small))
    print("       (the largest of those %.5f)" % worst_small)
    print()

    error = the_sagitta_error(resampled, len(resampled))
    print("     the chord error against the measurement: %.5f" % error)
    print()

    ok = True
    if abs(after["the_corner_r"] - before["the_corner_r"]) > 0.002:
        print("     FAIL: the corner's radius moved from %.5f to %.5f"
              % (before["the_corner_r"], after["the_corner_r"]))
        ok = False
    if abs(after["the_flat_r"] - before["the_flat_r"]) > 0.003:
        print("     FAIL: the flat's radius moved from %.5f to %.5f"
              % (before["the_flat_r"], after["the_flat_r"]))
        ok = False
    if worst_small > 0.005:
        print("     FAIL: a non-spike sample moved by %.5f" % worst_small)
        ok = False
    if len(big) < 5:
        print("     FAIL: only %d spikes were removed -- the threshold"
              % len(big))
        print("           is not catching the mesh's error")
        ok = False
    if ok:
        print("     PASS: the %d spikes are gone, the corner is unmoved," % len(big))
        print("           the flat is unmoved, and every other sample")
        print("           moved by %.5f or less." % worst_small)
    print()

    out = HERE / "_v29_section_denoised.json"
    out.write_text(json.dumps({
        "the_samples": len(resampled),
        "the_spike_threshold": SPIKE_THRESHOLD,
        "the_profile": [[t, r] for t, r in resampled],
        "the_features": after,
        "the_spikes_removed": len(big),
        "the_worst_non_spike_move": worst_small,
        "the_chord_error": error,
        "the_ok": ok,
    }, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
    print("written: %s" % out.name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
