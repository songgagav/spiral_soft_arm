import io

P = "v30_feasibility.py"
with io.open(P, encoding="utf-8", newline="") as f:
    s = f.read()
# the file is now consistent CRLF
nl = "\r\n"
lines = s.split(nl)

start = next(i for i, l in enumerate(lines) if l.strip() == "real = []")
end = next(i for i, l in enumerate(lines)
           if '"the_face": r_face, "the_ok": ok})' in l)
assert start < end, (start, end)
print("replacing lines %d..%d" % (start + 1, end + 1))

NEW = '''    # *** THE BORE MUST BE THE LAYOUT's OWN, SAG INCLUDED. *** This
    # *** loop used `the_bore_radius(r_core, 0.0, 0.0)` -- **THE SAG
    # *** WAS ZERO** -- so it tested a bore that is 0.37 mm too small at
    # *** the tip and **14.10 mm too small at the root**. *** The
    # *** verdict it reached ("42 of 42") happened to be RIGHT, but it
    # *** was reached by testing a WEAKER REQUIREMENT than the one the
    # *** machine actually has. *** A check that passes for the wrong
    # *** reason is a check that will not catch the next defect. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** AND THE FACE MUST BE THE ONE THE CAD BUILDS. *** The old code
    # *** used `min(u.outer_radius(0), u.outer_radius(L))` -- the
    # *** LAYOUT's PROFILE at the drum's two ends. *** But the CAD builds
    # *** the drum's hub out to `r_face = r_bore + the_wall`, and the
    # *** hub's floor is the smaller of `r_face` and the SECTION's own
    # *** radius -- so the face the CAD actually has is not the
    # *** layout's profile. *** Measuring the profile instead of the
    # *** part measures the wrong thing.
    sags = vl.the_sags(lay)
    angles = vl.the_angles(lay)
    real = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        rb = vd.the_bore_radius(lay.core_radius_at(u.mid), sags[j],
                                angles[j])
        need = rb + v29_arm.END_WALL
        # the face the CAD BUILDS: the bore plus the drum's own wall
        r_face = rb + vd.the_wall(u.r_out_max)
        ok = need <= r_face + 1e-9
        real.append({"j": j, "r_bore": rb, "r_end_needed": need,
                     "r_face": r_face, "the_ok": ok})'''.split("\n")

lines[start:end + 1] = NEW

with io.open(P, "w", encoding="utf-8", newline="") as f:
    f.write(nl.join(lines))
print("ok, %d lines replaced" % (end - start + 1))
