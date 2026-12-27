from cache52 import *
exec(Path('assembly_arm_base_review/plate43.py').read_text('utf-8-sig').split('for f in src.rglob')[0].replace('return q','return T'))
src=R/'试配_v52/制作/打印盘';root=R/'复核_v55/制作/打印盘'
for cfg,files in [('M2006_544mm',[5,6]),('M3508_1000mm',[1,6,7,8])]:
 P=load(cfg)
 for i in files+([0] if '2006' in cfg else []):
  f=src/'02_电机模块'/cfg[:5]/('刚性_%02d.3mf'%i) if i else src/'01_通用/刚性_05.3mf'
  sc=trimesh.load(f,force='scene');scene=trimesh.Scene();print(f,flush=True)
  for node in sc.graph.nodes_geometry:
   tr,n=sc.graph[node];m=sc.geometry[n].copy().apply_transform(tr)
   if '上罩板' in n or '底盖' in n:
    key='fixed_cover_upper_panel_'+n[-2:] if i else 'v25_bottom_lid_with_M28_recess'
    old=P[key] if i else cq.Shape.importBrep(str(R/'试配_v52/lid.brep'))
    t=align(mesh(old),m)
    new=R/'复核_v54'/((cfg+'上罩板'+n[-2:]+'.step') if i else '候选底盖_二极管侧挡.step')
    m=mesh(cq.importers.importStep(str(new)).val()).apply_transform(t)
    print(n,m.bounds.round(2),flush=True);assert abs(m.bounds[0,2])<.1
    m.apply_translation([0,0,-m.bounds[0,2]])
   scene.add_geometry(m,geom_name=n,node_name=n)
  for a,b in itertools.combinations(scene.geometry.values(),2):
   if np.all(a.bounds[1]>b.bounds[0]) and np.all(a.bounds[0]<b.bounds[1]):
    assert a.intersection(b,engine='manifold',check_volume=False).volume<.001
  assert scene.bounds[0,:2].min()>1 and scene.bounds[1].max()<255
  path=root/f.relative_to(src);path.parent.mkdir(exist_ok=True,parents=True);scene.export(str(path))
