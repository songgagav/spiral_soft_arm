from packplates import *
import manifold3d as md
def path_map(f):
 sc=tm.load(f,force='scene')
 return {n:sc.geometry[n].copy().apply_transform(tr) for tr,n in (sc.graph[node] for node in sc.graph.nodes_geometry)}
def audit(f):
 mm=path_map(f);cs={}
 for k,v in mm.items():
  gd=md.Manifold(md.Mesh(np.asarray(v.vertices,dtype=np.float32),np.asarray(v.faces,dtype=np.uint32)))
  if gd.is_empty():debug('topology',f.name,k,gd.status())
  cs[k]=gd.project().simplify(.005)
 ban=md.CrossSection.square((20,25))
 rows={};pairs=[]
 for n,g in cs.items():
  m=mm[n];b=m.bounds
  pad=5.0 if '机械臂模块' not in str(f) else 3.
  rows[n]=dict(vol=round(float(m.volume),4),valid=bool(m.is_volume and not g.is_empty()),box=b.round(3).tolist(),margin=margin(m),margin_xy=round(min(float(b[0,0]),float(b[0,1]),256-float(b[1,0]),256-float(b[1,1])),3),keepout=round(float((g.offset(pad)^ban).area()),4))
  if rows[n]['margin']<1.98 or rows[n]['margin_xy']<pad+.3 or rows[n]['keepout']>.01 or not rows[n]['valid'] or abs(b[0,2])>.02:debug(f.name,n,'warning',rows[n])
 for (a,v),(b,w) in itertools.combinations(cs.items(),2):
  if not (v.offset(18.)^w).is_empty():
   lo=0.;hi=18.
   for _ in range(11):
    h=(lo+hi)/2
    if (v.offset(h)^w).is_empty():lo=h
    else:hi=h
   if lo<10.:debug('space',f.name,a,b,round(lo,2),'overlap',round((v^w).area(),3))
   pairs.append([a,b,round(lo,3)])
 return dict(objects=rows,pairs=pairs)
def check():
 out={}
 for f in sorted(OUT.rglob('*.3mf')):
  out[str(f.relative_to(OUT))]=audit(f)
  write(LOG/'打印盘初筛.json',out)
 debug(len(out),'plates',sum(len(o['objects']) for o in out.values()),'objects')
if __name__=='__main__':check()
