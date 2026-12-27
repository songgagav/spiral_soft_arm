from cache52 import *
root=R/'复核_v53'
s=cq.Shape.importBrep(str(out.parent/'lid.brep'))
P=load('M2006_544mm');B={n:box(v) for n,v in P.items()}
routes=[(k,cq.Wire.makePolygon([V(*p) for p in x['points']]),x['radius']) for f in root.glob('*候选路径.json') for k,x in json.loads(f.read_text('utf8')).items() if 'points' in x]
for y in [-32,-35,-29,-38,-26]:
 t=cq.Solid.makeBox(1.4,3,3.5,V(16.3,y,-217.5))
 h=[n for n,v in P.items() if not n.startswith('v25_bottom') and intersects(box(t),B[n]) and hit_volume(t,v)>.001]
 w=[k for k,p,r in routes if t.distance(p)<r+.25]
 a=s.fuse(t).clean();print(y,len(a.Solids()),h,w,a.Volume()-s.Volume(),flush=True)
 if not h and not w and len(a.Solids())==1 and a.isValid() and a.Volume()-s.Volume()>5:
  cq.exporters.export(a,str(root/'候选底盖_二极管侧挡.step'));break
