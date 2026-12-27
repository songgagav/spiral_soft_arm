from cache52 import *
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg);P['v25_bottom_lid_with_M28_recess']=cq.Shape.importBrep(str(out.parent/'lid.brep'))
 B={n:box(t) for n,t in P.items()}
 t=P['arm_module_arm_segment_0'+('4' if '2006' in cfg else '5')]
 for j in '123':
  a=P['tip_tendon_exit_0'+j];b=P['continuous_tendon_0'+j]
  print(cfg,j,'末段穿透',hit_volume(a,t),'间隙',a.distance(t),'接续距离',a.distance(b),flush=True)
 for k,x in json.loads((R/'首件优化_v44/线束'/(cfg+'_路径坐标.json')).read_text('utf8')).items():
  if 'points' not in x:continue
  w=cq.Wire.makePolygon([V(*p) for p in x['points']]);r=x['radius'];bb=box(w)+np.r_[-np.ones(3),np.ones(3)]*(r+1)
  hits=[]
  for n,s in P.items():
   if not intersects(bb,B[n]):continue
   gap=w.distance(s)-r
   if gap<.25:hits.append((n,round(gap,3)))
  print(cfg,k,r,hits,flush=True)
