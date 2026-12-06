import re

# *** THE JOINT DICT THAT `the_joints` RETURNS CARRIES
# *** `the_spigot_r_root_mm`, NOT `the_spigot_r_mm` -- *** the latter is
# *** in the INNER dict from the joint's own builder. *** AND THE SPIGOT's
# *** RADIUS AT ITS ROOT IS THE WIDEST PART OF THE NECK, *** so it is the
# *** right cap.
for p, old, new in (
    ('_band_partial.py',
     'r_seat_max=jd.get("the_spigot_r_mm"),',
     'r_seat_max=jd.get("the_spigot_r_root_mm"),'),
    ('v30_seat_cad.py',
     'r_seat_max=joint.get("the_spigot_r_mm"))',
     'r_seat_max=joint.get("the_spigot_r_root_mm"))'),
):
    s = open(p, encoding='utf-8', newline='').read()
    assert old in s, (p, old)
    s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(s)
    print(p, 'the spigot radius key is fixed')
