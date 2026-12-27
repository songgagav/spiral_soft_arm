from cache52 import *
P=load('M2006_544mm')
for n in ['output_cartridge_cage_01','drive_seal_carrier_01','fixed_bearing_outer_01']:
 print(n,[(round(f._geomAdaptor().Cylinder().Radius(),3),box(f).round(2).tolist()) for f in P[n].Faces() if f.geomType()=='CYLINDER'][:10])
for s in ['fixed_spool_drive_pin_01','retainer_half_a_01']:
 for n,v in P.items():
  if n==s or not intersects(box(P[s])+np.array([-2]*3+[2]*3),box(v)):continue
  print(s,n,round(v.distance(P[s]),4))
