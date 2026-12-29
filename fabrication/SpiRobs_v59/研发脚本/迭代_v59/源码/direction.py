from entry import *
from itertools import product
cfg=CONFIGS[0]
M=lambda k:mesh(cfg,k)
ls=build(cfg);l={s['code']:s for s in ls}
for code in ['B02','H04','J03','J05','F06','F07','F08','F09','F10','F11','F12']:
 s=l[code]
 group=s['now'] if code!='B02' else s['now'][:1]
 if code=='H04':group=group[1:]
 poss=[[-1,0,0],[1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1],axis(30),axis(210)]
 if code.startswith('F'):poss+=list(product([-1,0,1],[-1,0,1],[-1,1]))
 for k in group:
  ok=[]
  for u in poss:
   h=blockages(M,k,s['prev'],u,.13)
   if not h:ok.append(np.round(u,3).tolist())
  print(code,k,ok,flush=True)
from model import *
from simplify import screw_axis
for c in CONFIGS:
 Q=final(c)
 for n,s in Q.items():
  if n.startswith('cover_mount'):print(n,*(v.round(4) for v in screw_axis(s)))
 for k in ['fixed_output_shaft_01','output_shaft_inner_sleeve_01','drive_seal_carrier_01','fixed_shaft_01']:
  print(k,sorted(set((round(t._geomAdaptor().Cylinder().Radius(),4),round(box(t)[1],3),round(box(t)[4],3)) for t in Q[k].Faces() if t.geomType()=='CYLINDER'))[:16])
