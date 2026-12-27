from cache52 import *
from scipy.spatial import ConvexHull
root=R/'复核_v54'
for f in (R/'复核_v53').glob('*候选路径.json'):
 cfg=f.name.split('候选')[0];P=load(cfg)
 wires=[(k,cq.Wire.makePolygon([V(*p) for p in x['points']]),x['radius']) for k,x in json.loads(f.read_text('utf8')).items() if 'points' in x]
 for k,s in P.items():
  if 'controller_0' not in k:continue
  pts=np.array([x.Center().toTuple() for x in s.Vertices()])
  pts=np.vstack([pts,pts+[0,0,-55 if '610' in k else 55]])
  faces=[cq.Face.makeFromWires(cq.Wire.makePolygon([V(*pts[i]) for i in tri],close=True)) for tri in ConvexHull(pts).simplices]
  sweep=cq.Solid.makeSolid(cq.Shell.makeShell(faces));assert sweep.isValid()
  print(cfg,k,[(n,round(sweep.distance(w)-r,3)) for n,w,r in wires if sweep.distance(w)<r+.25],flush=True)
for f in root.glob('*总装.step'):
 a=cq.Assembly.load(str(f))
 print(f,len(a.children),sum(c.name.startswith('cover_mount') for c in a.children),flush=True)
