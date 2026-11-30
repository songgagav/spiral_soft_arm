"""PATCH: THE STRENGTH's NAMING AND ITS BASIS.

*** (2026-12-01) *** The first strength patch wrote
*** `STRENGTH_MOULDED = 27.3` and called 27.3 "Bambu's TDS value, on
*** MOULDED specimens". *** THAT IS WRONG. *** Bambu's own TDS for
*** TPU 95A HF gives 27.3 MPa (X-Y, ISO 527) on **PRINTED** test
*** specimens -- 100 % infill, 140 mm/s, 230 degC nozzle, dried 12 h
*** at 70 degC before testing. *** There is no moulded-specimen number
*** in the datasheet at all. *** So the two numbers are:
***
*** | | where | how the specimen was made |
*** |---|---|---|
*** | `STRENGTH` = 20.58 | third-party measurement | printed, 134/200/250 mm/s |
*** | `STRENGTH_TDS` = 27.3 | Bambu's own TDS | printed, 100 % infill, 140 mm/s |
***
*** *** BOTH ARE PRINTED PARTS. *** The 20.58 is lower because that
*** specimen was printed faster and not dried first -- TPU is
*** hygroscopic, and moisture is worth several MPa. *** So the design
*** number is the LOWER one, and the gap between them is "carefully
*** dried" vs "as-printed", NOT "moulded" vs "printed". ***
***
*** AND THE MEASURED MODULUS ON THE SAME SPECIMENS WAS **3.56
*** MPa** -- against the datasheet's 9.8 MPa and the repo's 190 MPa.
*** *** THE REPO's 190 IS DELIBERATE AND IS NOT TOUCHED: *** it is the
*** paper's own value for eSUN 95A at the same Shore hardness, and the
*** contract's §7.6 fixes E = 190 as the user's decision. *** But the
*** discrepancy is worth recording: *** 3.56 MPa measured is an order
*** of magnitude below 190, and if it were right the whole arm would
*** be far too soft to hold itself. *** The measured 3.56 is a SECANT
*** modulus at a large strain on a soft elastomer, not the
*** small-strain modulus the beam law uses. *** The law's E is a
*** SMALL-STRAIN value and 190 stands. ***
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
    assert n == 1, "the anchor (%d): %r" % (n, old[:90])
    src = src.replace(old, new)


# ---- the docstring's quoted example ----
sub("    # *** 27.3 MPa (X-Y) on moulded specimens, and third-party testing of\n"
    "    # *** Bambu 95A HF **printed** parts measured **20.58 MPa**. *** The arm\n"
    "    # *** is printed, so the PRINTED number is the one the design is checked\n"
    "    # *** against. ***",
    "    # *** 27.3 MPa (X-Y, ISO 527) on **PRINTED** specimens -- Bambu's own\n"
    "    # *** TDS -- and third-party testing of Bambu 95A HF printed parts\n"
    "    # *** measured **20.58 MPa**. *** BOTH ARE PRINTED PARTS. *** The\n"
    "    # *** lower one is lower because that specimen was printed faster and\n"
    "    # *** not dried first (TPU is hygroscopic, and moisture is worth\n"
    "    # *** several MPa). *** So the design is checked against the LOWER\n"
    "    # *** one. ***")

sub("    STRENGTH = 20.58          # the PRINTED part's tensile strength, MPa\n"
    "    STRENGTH_MOULDED = 27.3   # Bambu's TDS, on moulded specimens",
    "    STRENGTH = 20.58          # the measured PRINTED part's strength, MPa\n"
    "    STRENGTH_TDS = 27.3       # Bambu's own TDS, on PRINTED specimens")

# ---- the module-level constant block ----
sub("#: *** ISO 527) on MOULDED specimens, and third-party testing of Bambu\n"
    "#: *** 95A HF **PRINTED** parts measured **20.58 MPa**. *** The arm is\n"
    "#: *** PRINTED, so the PRINTED number is the one the design is checked\n"
    "#: *** against. ***",
    "#: *** ISO 527) on **PRINTED** specimens, and third-party testing of\n"
    "#: *** Bambu 95A HF printed parts measured **20.58 MPa**. *** BOTH ARE\n"
    "#: *** PRINTED PARTS -- the lower one was printed faster and not dried\n"
    "#: *** first (TPU is hygroscopic). *** So the design is checked against\n"
    "#: *** the LOWER one. ***")

sub("STRENGTH = 20.58\n"
    "#: Bambu's TDS value, on MOULDED specimens -- the material's strength\n"
    "STRENGTH_MOULDED = 27.3",
    "STRENGTH = 20.58\n"
    "#: Bambu's own TDS value, on PRINTED specimens -- the material's number\n"
    "STRENGTH_TDS = 27.3")

# ---- the check ----
sub("    # *** moulded specimen's, so neither can drift silently.",
    "    # *** TDS specimen's, so neither can drift silently.")

sub("        \"binds (and it is BELOW the moulded specimen's)\",\n"
    "        \"%.4f MPa (the printed part) and %.4f MPa (the moulded \"\n"
    "        \"specimen)\" % (STRENGTH, STRENGTH_MOULDED),\n"
    "        \"%.4f MPa and %.4f MPa\" % (STRENGTH, STRENGTH_MOULDED),\n"
    "        abs(STRENGTH - 20.58) < 1e-9\n"
    "        and abs(STRENGTH_MOULDED - 27.3) < 1e-9\n"
    "        and STRENGTH < STRENGTH_MOULDED)",
    "        \"binds (and it is BELOW the TDS specimen's)\",\n"
    "        \"%.4f MPa (the measured part) and %.4f MPa (the TDS \"\n"
    "        \"specimen)\" % (STRENGTH, STRENGTH_TDS),\n"
    "        \"%.4f MPa and %.4f MPa\" % (STRENGTH, STRENGTH_TDS),\n"
    "        abs(STRENGTH - 20.58) < 1e-9\n"
    "        and abs(STRENGTH_TDS - 27.3) < 1e-9\n"
    "        and STRENGTH < STRENGTH_TDS)")

src = src.replace("`STRENGTH_MOULDED`", "`STRENGTH_TDS`")

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s: the strength's naming and basis are corrected" % P)
