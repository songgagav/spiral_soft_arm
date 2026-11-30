src = open('v30_const.py', 'rb').read().decode('utf-8')
lines = [
    "    # *** 27.3 MPa (X-Y) on moulded specimens, and third-party testing of",
    "    # *** Bambu 95A HF **PRINTED** parts measured **20.58 MPa**. *** The arm",
    "    # *** is printed, so the PRINTED number is the one the design is checked",
    "    # *** against. ***",
]
for k, L in enumerate(lines):
    print(k, "in the file:", L in src, repr(L[:50]))

# what is actually there?
i = src.index('# *** 27.3 MPa (X-Y) on moulded')
seg = src[i:i + 400].split("\n")
for k, L in enumerate(seg[:6]):
    print("FILE", k, repr(L))
