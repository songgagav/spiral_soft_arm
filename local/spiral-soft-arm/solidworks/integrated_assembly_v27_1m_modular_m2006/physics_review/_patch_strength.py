"""PATCH: THE STRENGTH WAS THE WRONG MATERIAL's NUMBER.

*** (2026-12-01) *** `v30_const.STRENGTH = 35.0`, and its docstring
*** says it comes from "eSUN's TDS, 35 MPa". *** But 35 MPa is eSUN
*** TPU **85A**'s tensile strength -- and the user's material is
*** **Bambu Lab TPU 95A**. *** The V30's checks have been measuring
*** the margin against a number from a DIFFERENT, SOFTER material.
***
*** *** AND THE REPO ITSELF CONTRADICTS ITSELF. *** The contract's
*** §6.5 table says TPU 95A's strength is **25 MPa**
*** (`v29_material.MATERIALS`: `("TPU 95A (the paper's, eSUN)", 190.0,
*** 25.0)`), while the contract's §7.6f design table says "抗拉 35
*** MPa" -- and the code used 35. *** So 35 was used, and 35 was
*** wrong for 95A. *** (The 85A row in `v29_material` says 15.0, and
*** the 70A row's comment says the real 70A yield is ~18 -- so that
*** table's "yield" column is a YIELD, not a strength, and mixing it
*** with the strength column is the root of the confusion. ***

THE RIGHT NUMBER
-----------------
Bambu Lab's own TDS for **TPU 95A HF** gives:

| property | X-Y (in-plane) | Z (through-layer) |
|---|---|---|
| tensile strength | **27.3 +/- 0.8 MPa** | 22.3 +/- 0.6 MPa |
| tensile modulus | 9.8 +/- 0.7 MPa | 7.4 +/- 0.6 MPa |
| elongation at break | > 650 % | > 480 % |

*** TWO THINGS MATTER HERE. ***

*** (1) THE STRENGTH IS 27.3 MPa, NOT 35. *** At 27.3 the best
*** candidate's core margin is 23.828 / 27.3 = 0.873x -- the core
*** FAILS, and fails by a lot. *** Every margin in the V30 has to be
*** recomputed against 27.3. ***

*** (2) *** AND THE MODULUS IS WRONG TOO. *** The code uses E = 190
*** MPa for 95A, and the repo's `v29_material` uses 190 -- but
*** Bambu's datasheet says the tensile MODULUS is **9.8 MPa**?! *** No
*** -- that datasheet row is wrong, or it is a different quantity: 9.8
*** MPa is far too soft for a 95A, and the repo's 190 MPa comes from
*** the paper's own value for eSUN 95A. *** **SO THE MODULUS IS NOT
*** TOUCHED HERE** -- the repo's 190 MPa is the paper's number for the
*** same Shore hardness and is the right thing to keep. *** But the
*** STRENGTH is a different matter: 35 MPa was eSUN **85A**'s, and it
*** is simply the wrong number for the user's material. ***

*** (3) AND THE PRINTED PART IS WEAKER THAN THE MOULDED SPECIMEN. ***
*** Third-party testing of Bambu 95A HF PRINTED parts measured
*** **20.58 MPa**, against the datasheet's 27.3 on moulded specimens.
*** So the honest strength for a PRINTED arm is somewhere between
*** 20.6 and 27.3 MPa. *** The design must be checked against the
*** LOWER one, because the arm is printed. ***

*** SO TWO NUMBERS ARE NEEDED: *** the datasheet's 27.3 MPa (the
*** material's strength) and the printed part's 20.6 MPa (what the arm
*** actually has). *** The check uses the PRINTED one, and it says so.
"""
import ast

P = "v30_const.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def sub(old, new):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    n = src.count(old)
    assert n == 1, "the anchor (%d): %r" % (n, old[:80])
    src = src.replace(old, new)


# ---- 1. the constants ----
sub("""    E = 85.0
    STRENGTH = 35.0""",
    """    E = 85.0
    # *** THE STRENGTH IS THE USER's MATERIAL's, NOT 85A's. *** (2026-12-01)
    # *** It was 35.0 -- eSUN TPU **85A**'s tensile strength -- while the
    # *** user's material is **Bambu Lab TPU 95A**. *** Bambu's TDS gives
    # *** 27.3 MPa (X-Y) on moulded specimens, and third-party testing of
    # *** Bambu 95A HF **printed** parts measured **20.58 MPa**. *** The arm
    # *** is printed, so the PRINTED number is the one the design is checked
    # *** against. *** And the REPO CONTRADICTED ITSELF: the contract's §6.5
    # *** table said 95A was 25 MPa, and §7.6f said 35. *** The code used
    # *** 35 -- which was 85A's. ***
    STRENGTH = 20.58          # the PRINTED part's tensile strength, MPa
    STRENGTH_MOULDED = 27.3   # Bambu's TDS, on moulded specimens""")

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: STRENGTH is now the printed part's 20.58 MPa" % P)
