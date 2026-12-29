from model import *
from scipy.spatial import ConvexHull
import trimesh as tm
def sole(x,y,z,lower):
 direction=1 if lower else -1
 thick=-direction
 w=16.;l=5.60 if lower else 8.75
 # A short return stiffens the panel edge at the split. Ramped ends need no secondary fasteners.
 plan=cq.Plane(origin=V(x-w/2,y,z),xDir=V(0,1,0),normal=V(1,0,0))
 pts=[(-.55,0),(l-.55,0),(l, .55),(l,1.35),(.1,3.55),(-.55,3.55)]
 q=cq.Workplane(plan).polyline([(a*direction,b*thick) for a,b in pts]).close().extrude(w).val()
 return q
def panels(cfg,P):
 big=cfg==CONFIGS[1];new={}
 for i in range(1,7):
  angle=60*(i-2)
  for lower in [False,True]:
   n='fixed_cover_'+('lower' if lower else 'upper')+f'_panel_{i:02d}'
   v=zrot(P[n],-angle)
   Z=box(v)[5 if lower else 2]
   Y=137.8961+(10 if big else 0)+(1.2 if lower else 0)
   extras=[sole(x,Y,Z,lower) for x in [-57.,57.]]
   s=v.fuse(*extras)
   assert len(s.Solids())==1 and s.isValid(),n
   new[n]=zrot(s,angle)
 return new
def inspect(cfg):
 P=prepanel(cfg);Q=panels(cfg,P)
 allq={**P,**Q};B={k:box(s) for k,s in allq.items()};results={}
 for n,v in Q.items():
  lower='lower' in n
  d=vector(60*(int(n[-2:])-2),ey)
  extra=v.cut(P[n])
  bench={k:q for k,q in allq.items() if k!=n}
  rec=dict(delta=extra.Volume(),hits=sweepcheck(extra,bench,B))
  rec['path']={str(z):h for z in [1.,2.,4.,7.,10.,16.,25.,40.,65.,110.] if (h:=sweepcheck(extra.translate(tuple(z*d)),bench,B))}
  vs,fs=v.tessellate(.025,.08);m=tm.Trimesh([p.toTuple() for p in vs],fs)
  z=m.bounds[1 if lower else 0,2];cnt=m.vertices[np.abs(m.vertices[:,2]-z)<.2,:2];e=ConvexHull(cnt).equations
  rec.update(mesh=bool(m.is_volume),margin=float(-(e[:,:2]@m.center_mass[:2]+e[:,2]).max()))
  results[n]=rec;debug(n,rec)
  p=TMP/(cfg+'_panel');p.mkdir(exist_ok=True);v.exportBrep(str(p/(n+'.brep')))
 write(LOG/(cfg+'罩板贴床边.json'),results)
if __name__=='__main__':
 for c in CONFIGS:inspect(c)
