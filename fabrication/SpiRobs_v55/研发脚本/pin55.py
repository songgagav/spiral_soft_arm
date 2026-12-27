from cache52 import *
root=R/'复核_v55'
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg);plan=json.loads((W/(cfg+'_plan43.json')).read_text('utf8'))
 early={n for row in plan[:41] for n in row['parts']}
 for i in range(3):
  j='_%02d'%(i+1)
  def tool(x,h,r):return cq.Solid.makeCylinder(r,h,V(110+x,0,12.75),V(1,0,0)).rotate((0,0,0),(0,0,1),120*i)
  for side,t in [('进销',tool(-9,90,1.255)),('背托',tool(-60,50,2)),('顶针',tool(-65,56,1.05))]:
   for n,v in P.items():
    if n not in early or n=='fixed_output_shaft'+j or not intersects(box(t),box(v)):continue
    vol=hit_volume(t,v)
    if vol>.001: print(cfg,j,side,n,round(vol,4),flush=True)
  print(cfg,j,'穿销检查结束',flush=True)
