"""PATCH: THE GAP's CHANNEL MUST FOLLOW THE CHANNEL's RADIUS LAW ALONG
THE GAP.

*** (2026-12-01) *** The gap's channel held `r_c` at the gap's TIP-ward
*** face for the WHOLE gap, but `r_c` -- the channel's distance from
*** the drum's axis -- GROWS along the arm (it is the drum's own size
*** scaled). *** So the channel's axis at the gap's root-ward end was
*** off by exactly `r_c(root) - r_c(tip)`: *** 1.77578 mm at the joint
*** 27 -- the residual matched the difference to the last digit. ***

*** THE FIX: *** `r_c` is evaluated at the arc length REACHED SO FAR
*** along the gap, and the offset follows it. *** The gap's channel is
*** therefore a SPIRAL-SURFACE offset of the arc, not a circle of a
*** fixed radius -- which is exactly what the drum's channel is
*** doing inside the drum (the CAD's `_cut_the_channel` evaluates the
*** law at every station). ***

*** AND THE CHECK MUST MEASURE IT: *** the gap's ends must meet the
*** adjoining drums' channels, and now they will -- because the law is
*** the SAME law, evaluated at the same arc lengths.
"""
import ast

P = "_v30_gap_channel.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def sub(old, new, cnt=1):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == cnt, "the anchor (%d): %r" % (n, old[:100])
    src = src.replace(old, new)


# ---- the gap's axis: r_c varies along the gap ----
sub('''def the_gap_axis(lay, spine, j, azimuth_deg, n_stations=25):
    """The cable's axis across the gap j, in the SPINE's frame.

    *** FROM `t = a1` (drum j's curved part's end) TO `t = theta`
    *** (drum j+1's tip face). ***
    """
    sp = spine.spans[j]
    th = spine.TH
    a1 = sp["a1"]
    a = math.radians(azimuth_deg)
    x_face = lay.unit(j).x_start + lay.unit(j).length
    r_c = v29_arm.the_channel_axis(lay, x_face)
    off_in = r_c * math.cos(a)
    off_out = r_c * math.sin(a)

    pts = []
    for k in range(n_stations):
        t = a1 + (th - a1) * k / (n_stations - 1.0)
        pts.append(_the_point(sp, t, off_in, off_out))
    return pts''',
    '''def the_gap_axis(lay, spine, j, azimuth_deg, n_stations=25):
    """The cable's axis across the gap j, in the SPINE's frame.

    *** FROM `t = a1` (drum j's curved part's end) TO `t = theta`
    *** (drum j+1's tip face). ***

    *** AND `r_c` VARIES ALONG THE GAP. *** (2026-12-01) The channel's
    *** distance from the drum's axis GROWS along the arm -- it is the
    *** drum's own size scaled -- so holding it at the gap's
    *** tip-ward value put the gap's root-ward end out by exactly
    *** `r_c(root) - r_c(tip)`: *** 1.77578 mm at the joint 27. *** So
    *** the offset is evaluated at the arc length REACHED SO FAR, and
    *** the gap's channel is a SPIRAL-SURFACE offset of the arc. ***
    *** *** THAT IS WHAT THE DRUM's OWN CHANNEL DOES *** -- the CAD's
    *** `_cut_the_channel` evaluates the law at every station -- so
    *** this is the same law, continued across the gap. ***
    """
    sp = spine.spans[j]
    th = spine.TH
    a1 = sp["a1"]
    a = math.radians(azimuth_deg)
    x_tip = lay.unit(j).x_start + lay.unit(j).length
    x_root = lay.unit(j + 1).x_start

    pts = []
    for k in range(n_stations):
        t = a1 + (th - a1) * k / (n_stations - 1.0)
        # the arc length reached so far, in the layout's x
        frac = k / (n_stations - 1.0)
        x = x_tip + frac * (x_root - x_tip)
        r_c = v29_arm.the_channel_axis(lay, x)
        pts.append(_the_point(sp, t, r_c * math.cos(a), r_c * math.sin(a)))
    return pts''')

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: the gap's channel follows the radius law" % P)
