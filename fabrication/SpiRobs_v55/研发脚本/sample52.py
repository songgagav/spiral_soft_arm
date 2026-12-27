from cache52 import *
import trimesh,shutil
D=R/'试配_v52';O=D/'制作';src=R/'试配_v51/制作'
if not O.exists():shutil.copytree(src,O)
F=O/'首件试片';F.mkdir(exist_ok=True)
def add(sc,s,n,x,y):
 v,f=s.tessellate(.015,.08);m=trimesh.Trimesh([p.toTuple() for p in v],f);m.merge_vertices(digits_vertex=5);m.update_faces(m.nondegenerate_faces());print(n,m.is_volume,m.extents,flush=True)
 assert m.is_volume
 m.apply_translation([x,y,0]-m.bounds[0]);sc.add_geometry(m,geom_name=n,node_name=n)
rig=trimesh.Scene();soft=trimesh.Scene()
for j,cfg in enumerate(['M2006_544mm','M3508_1000mm']):
 p=load(cfg);s=cq.Shape.importBrep(str(R/'试配_v48'/(cfg+'_0.brep')))
 if j:s=s.rotate((0,0,0),(0,0,1),-92.230803).translate((.242645,97.228862,76.3)).rotate((0,0,0),(0,1,0),180)
 else:s=s.translate((-48,3.65,55))
 w=16 if j else 14
 q=s.fuse(cq.Solid.makeBox(w*2,2,54,V(-w,-4,-27))).clean()
 assert len(q.Solids())==1
 add(rig,q.rotate((0,0,0),(1,0,0),90),['C610','C620'][j],40+55*j,50)
 arm=p['arm_module_arm_segment_0'+str(j+4)];z=box(arm)[5]
 q=arm.intersect(cq.Solid.makeBox(42,42,46,V(-21,-21,z-45)))
 add(soft,q,cfg,70+50*j,90)
 for i,label in enumerate(['卡爪','孔座']):
  m=cq.importers.importStep(str(R/'试配_v47'/(cfg[:5]+label+'.step'))).val()
  add(rig,m.rotate((0,0,0),(1,0,0),180),cfg+label,40+(j*2+i)*35,135)
 s=p['fixed_output_shaft_01'];g=p['fixed_wet_spool_01']
 flat=cq.Solid.makeBox(1,7,6,V(114.15,-3.5,9.75)).intersect(cq.Solid.makeCylinder(5.05,7,V(110,-3.5,12.75),V(0,1,0)))
 print('D conflict',hit_volume(flat.translate((0,12,0)),s))
for n,s in [('刚性_电调与罩板','rig'),('TPU_两种梢端','soft')]:locals()[s].export(str(F/(n+'.3mf')))
