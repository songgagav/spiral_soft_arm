from cache52 import *
P=load('M2006_544mm')
for n,v in P.items():
 if n.startswith('cover_mount') or n.startswith('fixed_cover_upper_panel_01'):print(n,box(v).round(2))
for n in ['cover_mount_m3_screw_25','cover_mount_m3_screw_26']:
 v=P[n];head,body=sorted([f for f in v.Faces() if f.geomType()=='CYLINDER'],key=lambda f:-f._geomAdaptor().Cylinder().Radius())
 d=(body.Center()-head.Center()).normalized();p=head.Center()+d*1.5
 print(p,d)
 for r in [1.1,1.5,2.1]:
  probe=cq.Solid.makeCylinder(r,16,p-d*2,d)
  for k,s in P.items():
   if k==n or not intersects(box(probe),box(s)):continue
   for piece in probe.intersect(s).Solids():
    ts=[(a.Center()-p).dot(d) for a in piece.Vertices()]
    print(r,k,round(min(ts),3),round(max(ts),3))
