from packplates import *
from land import modes,label
def fresh(cfg,i):
 q=cq.Shape.importBrep(str(TMP/'armfit'/cfg/(label(i)+'自由.brep')))
 v,f=q.tessellate(.025,.10);m=tm.Trimesh(np.array([p.toTuple()for p in v]),f)
 m.update_faces(m.nondegenerate_faces(height=1e-7));m.remove_unreferenced_vertices()
 if not m.is_volume:m.fill_holes()
 turn={CONFIGS[0]:{1:195,3:15},CONFIGS[1]:{1:75,2:240,3:240,4:240}}[cfg][i]
 x=turned(m,az=turn)
 debug(cfg,i,len(x.faces),x.is_volume,x.bounds.round(3),round(x.volume/q.Volume(1.e-6),6))
 if m.is_volume and abs(x.volume/q.Volume(1.e-6)-1)<.002:
  np.savez_compressed(TMP/'armfit'/cfg/f'{i}.npz',v=x.vertices,f=x.faces,vol=q.Volume(1.e-6))
 return x
def armset(cfg,items):
 for i in modes(cfg):
  src=TMP/'armfit'/cfg/f'{i}.npz'
  old=items[i]
  with np.load(src)as a:
   q=tm.Trimesh(a['v'],a['f'],process=False);ratio=q.volume/float(a['vol'])
  assert q.is_volume and abs(ratio-1)<.002 and max(abs(q.extents-old.extents))<.2,(i,ratio,q.extents,old.extents)
  items[i]=q
 return items
if __name__=='__main__':
 for cfg in CONFIGS:
  for i in modes(cfg):fresh(cfg,i)
