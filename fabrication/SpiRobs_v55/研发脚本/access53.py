from cache52 import *
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg);P['v25_bottom_lid_with_M28_recess']=cq.Shape.importBrep(str(out.parent/'lid.brep'))
 B={n:box(t) for n,t in P.items()}
 for n in P:
  if 'controller_0' in n or n.startswith(('m28','tip_tendon','v24_ideal','continuous_tendon_01','arm_module_arm_segment_0','pad_')):print(cfg,n,B[n].round(2),flush=True)
 for n in P:
  if 'controller_0' not in n:continue
  v=P[n];seen=set()
  for z in range(0,151,2):
   a=(0,0,z*(-1 if '610' in n else 1));b=B[n]+np.tile(a,2)
   for k,w in P.items():
    if k==n or k in seen or not intersects(b,B[k]):continue
    vol=v.translate(a).intersect(w).Volume()
    if vol>.01:print('阻挡',cfg,n,k,z,round(vol,3),flush=True);seen.add(k)
  print('完成',cfg,n,flush=True)
