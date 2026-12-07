import sys
sys.path.insert(0, '..')
sys.path.insert(0, 'physics_review')
import v30_insert_boss_check as m

result = m.the_verification('v27')
print('the findings:', result['the_findings'][:2])

import model_contract as mct
import root_cover
contract = m._the_contract('v27')
cover = root_cover.build_root_cover(contract)
holes = m._the_holes(cover)
print('the holes found:', len(holes))
hole = holes[0]
print('the origin:', tuple(round(v, 3) for v in hole['the_origin']))
print('the direction:', tuple(round(v, 4) for v in hole['the_direction']))
out = m._the_inward(hole)
print('the inward:', tuple(round(v, 4) for v in out))

panel = cover.components[hole['the_panel']]
for radius in (1.0, 1.45, 1.7, 2.3, 3.0):
    hits = m._the_probe(panel, hole, radius, 16.0, 0.0)
    text = ''.join('#' if h else '.' for h in hits)
    print('  r=%.2f  %s' % (radius, text))

found = m._the_coaxial_cylinders(panel, hole, cover.insert_boss_bore_diameter_mm / 2.0)
print('the press hole faces:', found)
print('the counterbore floor:', cover.insert_counterbore_floor_mm)
