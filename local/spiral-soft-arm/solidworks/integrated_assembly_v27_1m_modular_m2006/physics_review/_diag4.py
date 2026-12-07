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


def along(point):
    d = (point[0] - origin[0], point[1] - origin[1], point[2] - origin[2])
    return d[0] * inw[0] + d[1] * inw[1] + d[2] * inw[2]


def perp(point):
    d = (point[0] - origin[0], point[1] - origin[1], point[2] - origin[2])
    t = along(point)
    return math.sqrt(max(0.0, d[0]**2 + d[1]**2 + d[2]**2 - t * t))


print('the hole:', hole['the_panel'], tuple(round(v, 2) for v in origin))
print('the direction:', tuple(round(v, 3) for v in out))
print('the inward:', tuple(round(v, 3) for v in inw))
print()
print('=== EVERY FACE WITHIN 8 mm OF THE AXIS ===')
for face in panel.Faces():
    c = face.Center()
    if perp((c.x, c.y, c.z)) > 8.0:
        continue
    bb = face.BoundingBox()
    ts = []
    for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax):
        ts.append(along((v, 0, 0)) if False else None)
    # the axial span of the face's own points
    tvals = []
    for u0, u1, v0, v1 in face.Vertices() and [] or []:
        pass
    pts = []
    for vert in face.Vertices():
        pts.append((vert.X, vert.Y, vert.Z))
    for u in (0.0, 0.25, 0.5, 0.75, 1.0):
        try:
            p = face.positionAt(u, 0.5)
            pts.append((p.x, p.y, p.z))
        except Exception:
            pass
    for p in pts:
        tvals.append(along(p))
    extra = ''
    if face.geomType() == 'CYLINDER':
        cyl = face._geomAdaptor().Cylinder()
        extra = 'r=%.3f' % cyl.Radius()
    elif face.geomType() == 'PLANE':
        n = face.normalAt()
        extra = 'n=(%.2f,%.2f,%.2f)' % (n.x, n.y, n.z)
    elif face.geomType() == 'CONE':
        extra = 'cone'
    print('  %-10s %-34s the axial span %7.3f .. %7.3f   the offset %6.3f'
          % (face.geomType(), extra, min(tvals), max(tvals), perp((c.x, c.y, c.z))))

print()
print('=== THE MATERIAL END, PROBED AT SEVERAL RADII ===')
for radius in (1.0, 1.6, 1.8, 2.5, 2.9, 3.5, 4.0, 4.5, 5.0):
    t = None
    # probe inward from far outside
    start = -8.0
    for i in range(400):
        tt = start + i * 0.05
        p = (origin[0] + inw[0] * tt, origin[1] + inw[1] * tt, origin[2] + inw[2] * tt)
        disc = cq.Solid.makeCylinder(radius, 0.045,
                                     cq.Vector(p[0] - inw[0] * 0.0225,
                                               p[1] - inw[1] * 0.0225,
                                               p[2] - inw[2] * 0.0225),
                                     cq.Vector(*inw))
        if panel.intersect(disc).Volume() > 0.002:
            t = tt
            break
    print('  r=%4.2f  the material starts at %8.3f' % (radius, t if t is not None else -1))
