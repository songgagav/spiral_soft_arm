import sys
sys.path.insert(0, '..')
sys.path.insert(0, '.')
import v30_insert_boss_check as m

result = m.the_verification('v27')
print('the findings:', result['the_findings'][:1])

import root_cover
contract = m._the_contract('v27')
cover = root_cover.build_root_cover(contract)
holes = m._the_holes(cover)

hole = holes[0]
panel = cover.components[hole['the_panel']]
print('the hole:', hole['the_panel'], tuple(round(v, 2) for v in hole['the_origin']))
print('the boss OD:', cover.insert_boss_outer_diameter_mm)
print('the bore AF:', cover.nut_pocket_across_flats_mm)
print('the shoulder:', cover.nut_shoulder_thickness_mm)
print('the counterbore floor:', cover.insert_counterbore_floor_mm)

for label, af, radius in (("the nut's hexagon", cover.nut_across_flats_mm, None),
                           ("a small circle", None, 1.0),
                           ("a mid circle", None, 2.0),
                           ("a wide circle", None, 4.0)):
    prof = m._the_profile(panel, hole, radius, across_flats_mm=af, reach_mm=22.0)
    text = ''.join('.' if c else '#' for c in prof)
    print('  %-16s %s' % (label, text))
print('  (each character is %.2f mm, 0 is the hole mouth, inward to the right)' % m.THE_STEP_MM)

# THE HEX BORE'S OWN FACES, IF ANY
found = m._the_coaxial_cylinders(panel, hole, 1.7) if hasattr(m, '_the_coaxial_cylinders') else []
print('the coaxial r1.7 cylinders:', found)
