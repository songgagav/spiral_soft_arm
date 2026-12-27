from cache52 import *
D=R/'试配_v52';O=D/'制作';lid='v25_bottom_lid_with_M28_recess'
s=cq.Shape.importBrep(str(D/'lid.brep'))
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg);B={n:box(t) for n,t in P.items()};delta=s.cut(P[lid]);print('new volume',delta.Volume(),flush=True)
 for n,v in P.items():
  if n==lid:continue
  u=(0,1,0) if n.startswith('v24_bms') else (0,-1,0) if n.startswith('v24_pd') else (1,0,0) if n.startswith('v24_ideal') else (0,0,1)
  for t in ([0] if n.startswith(('pad_','m28_','v25_M28')) else [0,.5,2,5,10,20,40,60,80,100,140,180]):
   a=np.array(u)*t
   if intersects(shift(B[n],a),box(delta)) and hit_volume(v.translate(tuple(a)),delta)>.001:print(cfg,'hit',n,t,flush=True);break
 P[lid]=s;A=cq.Assembly(name=cfg)
 for n,v in P.items():A.add(v,name=n)
 A.save(str(O/'总装'/(cfg+'.step')))
 print('save',cfg,len(P),flush=True)
cq.exporters.export(s,str(next((O/'零件模型').rglob('底盖与电气载架一体件.step'))))
