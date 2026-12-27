from pathlib import Path
import trimesh
for f in Path('复核_v55/制作').rglob('刚性_06.3mf'):
 sc=trimesh.load(f);s=trimesh.Scene()
 for n,m in sc.geometry.items():
  a,b=(dict(zip(['01','05','04','03','02'],[(0,24),(24,5),(0,42),(0,36),(0,30)])) if 'M2006' in str(f) else {'01':(5,2),'02':(0,19),'03':(8,0)})[n[:2]]
  m.apply_translation([a,b,0]);s.add_geometry(m,geom_name=n,node_name=n)
 print(f,s.bounds);s.export(str(f))

