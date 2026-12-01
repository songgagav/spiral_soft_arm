"""PATCH: THE GLOBAL GROOVE, INTO `v30_cad`.

*** (2026-12-01) *** THE V30 CUTS THE CABLE's CHANNEL PER DRUM, AND THE
*** PER-DRUM CUT STOPS AT THE DRUM's FACES -- so the rope has NO PATH
*** ACROSS A JOINT. *** The measured discontinuity was 12.22 mm at the
*** worst joint, against a 1.0 mm rope. *** See
*** [[the-v30-has-no-cable-path-across-the-joint]].

*** *** AND THE V29's ARCHITECTURE IS THE FIX: *** ONE GLOBAL GROOVE,
*** a single loft along the whole spine, cut from every part AFTERWARDS
*** -- and the contract's §5.6 makes the joint design depend on it: "the
*** cable's channel is ONE GLOBAL SLOT, cut after the collars, so the
*** collar's channel is not cut and the cable goes straight through the
*** joint". ***

*** `_v30_groove.py` builds that groove on the V30's CURVED spine (the
*** V29's tool lofts along a straight axis), and its path is BY
*** CONSTRUCTION the verified gap builder's path -- so the groove's path
*** across a gap is the path the gap's builder and the self-check
*** already agree on to 0.000000 mm. ***

*** *** SO THE PATCH IS TWO PARTS: *** the per-drum cut is KEPT (the
*** channel inside the drum is the moment arm's seat, and it is what
*** makes the drum's own bore), and the GLOBAL groove is cut from all
*** the drums afterwards -- so the two overlap in the drum and the
*** groove's extra reach covers the gap between them. *** The overlap
*** is the drum's own channel, and the assembly check measures the
*** difference between the two volumes to prove it.
"""
import io

P = "v30_cad.py"
src = io.open(P, "r", encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in src else "\n"


def rep(old, new):
    global src
    o = old.replace("\n", nl)
    n = new.replace("\n", nl)
    assert o in src, "NOT FOUND: " + old[:90]
    src = src.replace(o, n, 1)


# ---- 1. the import ----
rep("""import _v29_cad as cad""",
    """import _v29_cad as cad
import _v30_groove as _groove""")

# ---- 2. cut the global groove from every drum, after they are built ----
rep("""    vol = sum(s.Volume() for s in solids)
    print("     the total volume %10.1f mm^3  (%.2f g in TPU 85A)"
          % (vol, vol * 1.21e-3))
    print()""",
    """    # *** THE GLOBAL GROOVE, CUT FROM EVERY DRUM AFTERWARDS. ***
    # *** (2026-12-01) *** The per-drum cut above STOPS at the drum's
    # *** FACES, so the rope has no path across a joint -- the measured
    # *** discontinuity was 12.22 mm at the worst joint against a 1.0
    # *** mm rope. *** *** THE V29's ARCHITECTURE IS THE FIX: *** one
    # *** global slot along the whole spine, cut from every part
    # *** afterwards, which is what the contract's §5.6 describes. *** So
    # *** the groove is built once and cut from every drum here.
    # ***
    # *** *** AND THE CUT MUST BE GUARDED: *** a failed OCC boolean can
    # *** RETURN THE SOLID UNCHANGED, which reads as "no groove cut" and
    # *** a drum that still weighs what it weighed. *** See
    # *** [[a-failed-occt-boolean-is-not-zero]].
    print("  THE GLOBAL GROOVE (one slot along the whole spine)")
    print()
    the_groove_failures = []
    try:
        _g = _groove.the_groove(lay, spine)
        _g_v = _g.Volume()
        print("     the groove's volume %10.1f mm^3, %d solid(s)"
              % (_g_v, len(_g.Solids())))
    except Exception as e:
        _g = None
        _g_v = -1.0
        the_groove_failures.append("the groove's build: %s" % e)
        print("     *** THE GROOVE's BUILD FAILED: %s" % e)
    if _g is not None:
        for j, s in enumerate(solids):
            _before = s.Volume()
            try:
                _after = s.cut(_g)
                _v = _after.Volume()
                if _after is None or abs(_v - _before) < 1e-9:
                    the_groove_failures.append("the drum %d: the cut did "
                                               "not remove anything" % j)
                    print("     *** THE GROOVE's CUT DID NOTHING ON THE "
                          "DRUM %d" % j)
                    continue
                solids[j] = _after
            except Exception as e:
                the_groove_failures.append("the drum %d: %s" % (j, e))
                print("     *** THE GROOVE's CUT FAILED ON THE DRUM %d: %s"
                      % (j, e))
        print("     the groove cut from %d drums, %d failure(s)"
              % (len(solids) - len(the_groove_failures),
                 len(the_groove_failures)))
    print()

    vol = sum(s.Volume() for s in solids)
    print("     the total volume %10.1f mm^3  (%.2f g in TPU 95A)"
          % (vol, vol * 1.21e-3))
    print()""")

io.open(P, "w", encoding="utf-8", newline="").write(src)
print("patched v30_cad.py")
