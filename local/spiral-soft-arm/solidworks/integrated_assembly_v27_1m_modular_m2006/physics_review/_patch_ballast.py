import io

P = 'v30_ballast_reweigh.py'
src = io.open(P, encoding='utf-8', newline='').read()

OLD = '    base = json.loads(BASE_FILE.read_text(encoding="utf-8"))'
NEW = ('    # *** AND THE BASELINE GOES THROUGH THE GUARD TOO. *** The V29\'s\n'
       '    # *** CAD right above is guarded, but the BASELINE -- the V29\'s\n'
       '    # *** OWN arm\'s mass -- was read with a bare `read_text`. *** So\n'
       '    # *** one of the two numbers in the comparison was protected and\n'
       '    # *** the other was not, and the unprotected one is the one the\n'
       '    # *** whole module exists to compare against. *** A guard that\n'
       '    # *** covers one read and not the next leaves the module holding\n'
       '    # *** two different V29s. *** See\n'
       '    # *** [[the-v29-cad-artefact-was-stale-and-nobody-checked]].\n'
       '    base = vfresh.the_load("_v29_ballast.py")')

assert src.count(OLD) == 2, src.count(OLD)
src = src.replace(OLD, NEW)
io.open(P, 'w', encoding='utf-8', newline='').write(src)
print('both baseline reads now go through the guard')
