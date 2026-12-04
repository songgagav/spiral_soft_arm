"""IS THE CORE CONNECTED TO THE DRUMS AT ALL?

THE QUESTION
------------
The core sits in each drum's bore with a 0.02 mm CLEARANCE. The bore is
cut the whole length of every drum, and the cavity (the hollow) is cut
only in the drum's MIDDLE. So the drum's material is:
  * an annulus from r_bore outward at the drum's ENDS,
  * a shell + web + bosses + ribs in the MIDDLE.

And the core's radius is r_bore - 0.02 everywhere.

*** SO THE CORE AND EVERY DRUM ARE SEPARATE SOLIDS WITH A 0.02 mm
GAP ALL THE WAY ALONG. ***

If that is true, then:
  * the cables pull the drum's SHELL,
  * the shell is connected to nothing but the neighbouring drums
    (through the gaps, which are 1.67 .. 4.27 mm of AIR),
  * and the CORE -- the whole bending member the core law is written
    about -- IS NOT IN THE LOAD PATH AT ALL.

That would be a far more serious defect than the seams being too stiff.

THE TEST
--------
Build the core and two neighbouring drums and measure the volume of
their BOOLEAN INTERSECTION. It must be non-zero for the arm to work
at all.
"""
import sys, math
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import cadquery as cq
import v29_arm, v29_core, v29_print_segments as ps
import _v29_cad as cad

lay = v29_arm.solve_with_core(verbose=False)
core = cad.build_core(lay)

print("=" * 78)
print("IS THE CORE CONNECTED TO THE DRUMS?")
print("=" * 78)
print()

rows, _, _ = v29_core.the_report(lay)
print("  THE BORE vs THE CORE, at three units")
for j in (0, 20, 41):
    u = lay.unit(j)
    rb = lay.bore_radius_at(u.mid)
    rc = rows[j]["the_core_r_mm"]
    print("     unit %2d:  r_core %.4f   r_bore %.4f   gap %.4f mm"
          % (j, rc, rb, rb - rc))
print()

print("  THE BOOLEAN: the core's volume inside each of three drums")
print("     %-6s %14s %14s %10s" % ("unit", "the drum mm^3",
                                   "the overlap mm^3", "verdict"))
for j in (0, 20, 41):
    drum = cad.build_drum(lay, j).val()
    inter = drum.intersect(core)
    v = 0.0
    try:
        v = sum(s.Volume() for s in inter.Solids())
    except Exception:
        v = 0.0
    print("     %-6d %14.1f %14.4f %10s"
          % (j, drum.Volume(), v, "BONDED" if v > 1e-6 else "NOT BONDED"))
print()

# and the drums to each other: do two neighbouring drums touch?
print("  THE BOOLEAN: two neighbouring drums")
for j in (20, 21):
    a = cad.build_drum(lay, j).val()
    b = cad.build_drum(lay, j + 1).val()
    try:
        v = sum(s.Volume() for s in a.intersect(b).Solids())
    except Exception:
        v = 0.0
    print("     units %d and %d: overlap %.4f mm^3" % (j, j + 1, v))
