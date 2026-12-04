"""ONE-OFF: THE ROOT BLOCK's CHECKS, **IN THE AUTHOR's FORM**."""
import io

p = "v30_rootblock.py"
s = io.open(p, encoding="utf-8").read()

# ---- 1) THE PARAMETER BECOMES **A SCALE**, NOT A RADIUS ----
OLD = "R_BLOCK = vconst.ROOT_BLOCK_R"
NEW = "R_BLOCK = vconst.ROOT_BLOCK_SCALE"
assert OLD in s
s = s.replace(OLD, NEW, 1)

# ---- 2) THE SECTION MUST COME FROM **THE CAD MODULE's** ONE SHAPE ----
OLD2 = '''def the_author_face(scale):
    """THE **AUTHOR's ROOT FACE**, SCALED. *** ONE PLACE, *** AND THE
    *** *** CHECKING MODULE IMPORTS IT, *** SO THERE IS **ONE** SHAPE.'''
NEW2 = '''def the_author_face(scale):
    """THE **AUTHOR's ROOT FACE**, SCALED.

    *** *** AND IT IS **AN IMPORT**, *** NOT A COPY: *** THE CAD BUILDS
    # *** *** THE ROOT BLOCK's SLOT FROM **THE SAME** FUNCTION, *** AND **TWO
    # *** *** COPIES** OF A SHAPE **DRIFT**. *** *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """'''
assert OLD2 in s
s = s.replace(OLD2, NEW2, 1)

# *** AND THE BODY OF THAT FUNCTION BECOMES THE IMPORT ***.
OLD3 = '''    pts = [(-6.2578, -4.6343), (-7.2178, -4.6343), (-7.2178, -4.3343),
           (-7.2178, 5.7928), (7.8222, 5.7928), (8.7822, 5.7928),
           (8.7822, 5.4928), (8.7822, -4.6343), (-6.2578, -4.6343)]
    return [(p[0] * scale, p[1] * scale) for p in pts[:-1]]'''
NEW3 = '''    import v30_authorarm as aa
    return aa.the_root_face_polygon(scale)'''
assert OLD3 in s
s = s.replace(OLD3, NEW3, 1)

# ---- 3) THE "THE BLOCK EXCEEDS THE CORE" CHECK: **THE SCALE** NOT A
#         RADIUS, *** AND THE MEASURED INNER RADIUS IS THE TELL ***.
OLD4 = '''    notes.append(ck.the_guarded(
        "the ROOT BLOCK's RADIUS must exceed the core's -- otherwise the "
        "core is exposed and there is no solid face to clamp",
        "the block's r %.4f mm exceeds the core's %.4f mm"
        % (R_BLOCK, r_core_end),
        "the block's r %.4f mm does not exceed the core's %.4f mm"
        % (R_BLOCK, r_core_end),
        R_BLOCK > r_core_end))
    print("  [%s] the block exceeds the core: %.4f > %.4f"
          % ("PASS" if R_BLOCK > r_core_end else "FAIL", R_BLOCK,
             r_core_end))'''
NEW4 = '''    r_face_min = sec["the_r_min"]
    notes.append(ck.the_guarded(
        "the ROOT FACE's INNER RADIUS must exceed the core's -- otherwise "
        "the core is exposed and there is no solid face to clamp",
        "the face's inner r %.4f mm exceeds the core's %.4f mm"
        % (r_face_min, r_core_end),
        "the face's inner r %.4f mm does not exceed the core's %.4f mm"
        % (r_face_min, r_core_end),
        r_face_min > r_core_end))
    print("  [%s] the face's inner r %.4f exceeds the core's %.4f"
          % ("PASS" if r_face_min > r_core_end else "FAIL", r_face_min,
             r_core_end))'''
assert OLD4 in s
s = s.replace(OLD4, NEW4, 1)

# ---- 4) THE NEGATIVE CONTROL: **A SCALE THAT BARELY FITS THE CORE** --
OLD5 = '''    bad_r = r_core_end * 1.02
    bad_sec = the_block_section(bad_r, r_core_end)
    bad_sig = loads["the_m_base"] / bad_sec["the_z"]
    bad_ok = (bad_r > r_core_end and bad_sig <= vconst.STRENGTH)
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: a block that barely exceeds the core must be "
        "REJECTED -- a check that accepts it is a check that cannot fail",
        "a block of r %.4f mm (a hair over the core's %.4f) carries %.4f MPa "
        "and the check noticed" % (bad_r, r_core_end, bad_sig),
        "a block of r %.4f mm (a hair over the core's %.4f) carries %.4f MPa "
        "and the check was blind to it" % (bad_r, r_core_end, bad_sig),
        not bad_ok))
    print("  [%s] the NEGATIVE CONTROL fired: a block of r %.4f mm carries "
          "%.4f MPa"
          % ("PASS" if not bad_ok else "FAIL", bad_r, bad_sig))'''
NEW5 = '''    # *** THE CONTROL's SCALE IS **THE SMALLEST** THAT STILL **COVERS** THE
    # *** CORE: *** AT **0.90** THE FACE's INNER RADIUS IS **7.0083**, *** AND
    # *** AT **0.80** IT IS **6.2296** -- *** **UNDER** THE CORE's **6.574**,
    # *** *** SO THE CORE WOULD **STICK OUT** AND THE FACE WOULD BE **A
    # *** *** RING**, *** WHICH **CANNOT BE CLAMPED**. *** *** AND ITS
    # *** *** STRESS IS **8.30 MPa**, *** WHICH **IS** UNDER THE LIMIT -- *** SO
    # *** *** THE **STRENGTH** CHECK ALONE **WOULD ACCEPT IT**, *** AND THE
    # *** *** ONLY **THING** THAT REJECTS IT IS **THE CORE COVERING**. *** ***
    # *** *** AND **THAT IS THE POINT**: *** THE CONTROL MUST BE **REJECTED
    # *** *** BY THE **WHOLE RULE**, *** NOT BY ONE PART OF IT. *** *** SEE
    # *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    bad_scale = 0.80
    bad_sec = the_block_section(bad_scale, r_core_end)
    bad_sig = loads["the_m_base"] / bad_sec["the_z"]
    bad_ok = (bad_sec["the_r_min"] > r_core_end
              and bad_sig <= vconst.STRENGTH)
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: a face too small to bury the core must be "
        "REJECTED -- a check that accepts it is a check that cannot fail",
        "a face at the scale %.2f has an inner r of %.4f mm, under the "
        "core's %.4f, and the check noticed"
        % (bad_scale, bad_sec["the_r_min"], r_core_end),
        "a face at the scale %.2f has an inner r of %.4f mm, under the "
        "core's %.4f, and the check was blind to it"
        % (bad_scale, bad_sec["the_r_min"], r_core_end),
        not bad_ok))
    print("  [%s] the NEGATIVE CONTROL fired: a face at the scale %.2f has "
          "an inner r of %.4f mm, under the core's %.4f"
          % ("PASS" if not bad_ok else "FAIL", bad_scale,
             bad_sec["the_r_min"], r_core_end))'''
assert OLD5 in s
s = s.replace(OLD5, NEW5, 1)

# ---- 5) AND THE "FITS THE PRINT" CHECK: **THE FACE's WIDTH** ----
OLD6 = '''    seg_dia = 2.0 * s_root["the_r_out"]
    fits = 2.0 * R_BLOCK < seg_dia
    notes.append(ck.the_guarded(
        "the ROOT BLOCK must fit the last segment's width -- it is printed "
        "with the arm, and the root drum already sets that width",
        "the block is %.2f mm across and the segment is %.2f mm across"
        % (2.0 * R_BLOCK, seg_dia),
        "the block is %.2f mm across and the segment is only %.2f mm across"
        % (2.0 * R_BLOCK, seg_dia),
        fits))
    print("  [%s] the block fits the segment: %.2f mm across against %.2f mm"
          % ("PASS" if fits else "FAIL", 2.0 * R_BLOCK, seg_dia))'''
NEW6 = '''    seg_dia = 2.0 * s_root["the_r_out"]
    face_w = 2.0 * 8.7822 * R_BLOCK
    fits = face_w < seg_dia
    notes.append(ck.the_guarded(
        "the ROOT BLOCK must fit the last segment's width -- it is printed "
        "with the arm, and the root drum already sets that width",
        "the face is %.2f mm across and the segment is %.2f mm across"
        % (face_w, seg_dia),
        "the face is %.2f mm across and the segment is only %.2f mm across"
        % (face_w, seg_dia),
        fits))
    print("  [%s] the face fits the segment: %.2f mm across against %.2f mm"
          % ("PASS" if fits else "FAIL", face_w, seg_dia))'''
assert OLD6 in s
s = s.replace(OLD6, NEW6, 1)

# ---- 6) AND THE PRINT OF THE PARAMETER ----
OLD7 = '''    print("  the radius %.3f mm, the flange %.3f mm" % (R_BLOCK, L_BLOCK))'''
NEW7 = '''    print("  the face's scale %.3f (the author's own is 1.0), the flange "
          "%.3f mm" % (R_BLOCK, L_BLOCK))'''
assert OLD7 in s
s = s.replace(OLD7, NEW7, 1)

# ---- 7) AND THE BUILD CALL: **THE SCALE**, NOT A RADIUS ----
OLD8 = '''    solid = aa.build_the_root_block(s_root, rc[-1], r_core_end, secn,
                                    R_BLOCK, L_BLOCK)'''
NEW8 = '''    solid = aa.build_the_root_block(s_root, rc[-1], r_core_end, secn,
                                    R_BLOCK, L_BLOCK)'''
assert OLD8 in s

io.open(p, "w", encoding="utf-8").write(s)
print("v30_rootblock.py: the checks are the author's form now")
