from cache52 import *
s=cq.importers.importStep(str(R/'复核_v53/候选底盖_二极管侧挡.step')).val()
assert s.isValid() and len(s.Solids())==1
t=cq.Solid.makeBox(1.4,3,3.5,V(16.3,-32,-217.5))
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg)
 print(cfg,'新增侧挡静态重叠',[(n,hit_volume(t,v)) for n,v in P.items() if not n.startswith('v25_bottom') and intersects(box(t),box(v)) and hit_volume(t,v)>.001])
 a=P['v24_ideal_diode_envelope']
 print('向外抽出最小间隙',min(t.distance(a.translate((i,0,0))) for i in range(51)))
 for n,v in P.items():
  if n.startswith('cover_mount_m3_screw_') and n[-2:] in ['25','27','30']:
   print(n,[(round(f._geomAdaptor().Cylinder().Radius(),3),round(f.Area(),3)) for f in v.Faces() if f.geomType()=='CYLINDER'])
