from cache52 import *
root=R/'复核_v54'
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg);B={k:box(s) for k,s in P.items()}
 plan=json.loads((W/(cfg+'_plan43.json')).read_text('utf8'))
 for i in range(6):
  name='fixed_cover_upper_panel_%02d'%(i+1);n='cover_mount_m3_screw_'+str(25+i*3)
  u=V(*next(x['axis'] for row in plan for x in row['details'] if x['name']==name))
  v=P[n];head,body=sorted([f for f in v.Faces() if f.geomType()=='CYLINDER'],key=lambda f:-f._geomAdaptor().Cylinder().Radius())
  d=(body.Center()-head.Center()).normalized();p=head.Center()+d*1.5
  print(cfg,name,n,'轴向',u.dot(d),flush=True)
  if u.dot(d)<.999:continue
  base=cq.Solid.makeCylinder(1.91,4.1,p,d)
  peg=cq.Solid.makeCylinder(.98,3.5,p+d*4.0,d).fuse(cq.Solid.makeCone(.98,.60,.65,p+d*7.5,d))
  a=P[name].fuse(base,peg).clean()
  print('有效',a.isValid(),len(a.Solids()),'净增',a.Volume()-P[name].Volume(),flush=True)
  if not a.isValid() or len(a.Solids())!=1:continue
  sweep=cq.Solid.makeCylinder(.98,104,p-d*95.8,d).fuse(cq.Solid.makeCylinder(1.91,100,p-d*95.9,d))
  hits=[]
  for k,s in P.items():
   if k in (name,n) or not intersects(box(sweep),B[k]):continue
   gap=sweep.distance(s)
   if gap<.5:print(k,'间隙',gap,flush=True)
   if gap<.01:hits.append(k)
  if not hits:cq.exporters.export(a,str(root/(cfg+'上罩板%02d.step'%(i+1))))

  assert not hits
  P[name]=a
  del P[n]
 P['v25_bottom_lid_with_M28_recess']=cq.importers.importStep(str(R/'复核_v53/候选底盖_二极管侧挡.step')).val()
 assert sum(n.startswith('cover_mount') for n in P)==12
 asm=cq.Assembly(name=cfg)
 for k,v in P.items():asm.add(v,name=k)
 asm.save(str(root/(cfg+'试配总装.step')))
 print(cfg,len(P),flush=True)
