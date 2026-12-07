import sys
sys.path.insert(0, '..')
sys.path.insert(0, '.')
import math
import cadquery as cq
import v30_insert_boss_check as m
import root_cover

contract = m._the_contract('v27')
cover = root_cover.build_root_cover(contract)
holes = m._the_holes(cover)
hole = holes[0]
panel = cover.components[hole['the_panel']]
out = hole['the_direction']
origin = hole['the_origin']
inw = m._the_inward(hole)


def along(p):
    d = (p[0] - origin[0], p[1] - origin[1], p[2] - origin[2])
    return d[0] * inw[0] + d[1] * inw[1] + d[2] * inw[2]


def perp(p):
    d = (p[0] - origin[0], p[1] - origin[1], p[2] - origin[2])
    t = along(p)
    return math.sqrt(max(0.0, d[0]**2 + d[1]**2 + d[2]**2 - t * t))


print('the hole:', hole['the_panel'], tuple(round(v, 3) for v in origin))
print('the direction:', tuple(round(v, 4) for v in out))
print('the inward:', tuple(round(v, 4) for v in inw))
print('the reported boss depths:', cover.insert_boss_depths_mm)
print('the reported panel inner faces:', cover.nut_panel_inner_face_mm)
print('the reported bore starts:', cover.nut_bore_start_mm)
print()

print('=== THE FACES NEAR THE AXIS, WITH THEIR OWN AXIAL EXTENTS ===')
for face in panel.Faces():
    c = face.Center()
    if perp((c.x, c.y, c.z)) > 8.5:
        continue
    pts = []
    for vert in face.Vertices():
        pts.append((vert.X, vert.Y, vert.Z))
    for u in (0.0, 0.25, 0.5, 0.75, 1.0):
        try:
            p = face.positionAt(u, 0.5)
            pts.append((p.x, p.y, p.z))
        except Exception:
            pass
    tvals = [along(p) for p in pts]
    kind = face.geomType()
    extra = ''
    if kind == 'CYLINDER':
        cyl = face._geomAdaptor().Cylinder()
        extra = 'r=%.3f' % cyl.Radius()
    elif kind == 'PLANE':
        n = face.normalAt()
        extra = 'n=(%.2f,%.2f,%.2f)' % (n.x, n.y, n.z)
    print('  %-9s %-26s the span %8.3f .. %8.3f  (the length %6.3f)  the offset %6.3f'
          % (kind, extra, min(tvals), max(tvals), max(tvals) - min(tvals),
             perp((c.x, c.y, c.z))))

print()
print('=== THE PROFILES, IN THE SAME FRAME ===')
for label, radius, af in (("the nut's hexagon", None, cover.nut_across_flats_mm),
                           ("r=1.45 (the screw)", 1.45, None),
                           ("r=2.00", 2.00, None),
                           ("r=2.70", 2.70, None),
                           ("r=3.00", 3.00, None),
                           ("r=4.20", 4.20, None)):
    prof = m._the_profile(panel, hole, radius, across_flats_mm=af, reach_mm=24.0)
    bands = m._the_bands(prof)
    text = ''.join('.' if c else '#' for c in prof)
    print('  %-20s %s' % (label, text))
    print('  %-20s the bands: %s' % ('', [(round(a * 0.2, 2), round(b * 0.2, 2))
                                          for a, b in bands]))
