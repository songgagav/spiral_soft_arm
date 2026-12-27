from cache52 import *
root=R/'复核_v55'
def tube(r,b,y,h):
 o=V(110,y,12.75);d=V(0,1,0)
 return cq.Solid.makeCylinder(r,h,o,d).cut(cq.Solid.makeCylinder(b,h+2,o-d,d))
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg)
 for i in range(6):
  P['fixed_cover_upper_panel_%02d'%(i+1)]=cq.importers.importStep(str(R/'复核_v54'/(cfg+'上罩板%02d.step'%(i+1)))).val()
  del P['cover_mount_m3_screw_'+str(25+3*i)]
 P['v25_bottom_lid_with_M28_recess']=cq.importers.importStep(str(R/'复核_v54/候选底盖_二极管侧挡.step')).val()
 plan=json.loads((W/(cfg+'_plan43.json')).read_text('utf8'))
 early={n for row in plan[:42] for n in row['parts']}
 for i in range(3):
  def rot(s):return s.rotate((0,0,0),(0,0,1),120*i)
  j='_%02d'%(i+1);shaft='fixed_output_shaft'+j;cage='output_cartridge_cage'+j
  for k in ['a','b']:del P['retainer_half_'+k+j]
  for key,tool in [(shaft,tube(5.5,4.8,3.65,1.1)),(cage,tube(8.8,7.8,3.5,1.5))]:
   old=P[key];a=old.cut(rot(tool)).clean()
   print(cfg,key,'去除体积',round(old.Volume()-a.Volume(),5),flush=True)
   assert a.isValid() and len(a.Solids())==1 and old.Volume()-a.Volume()>.1
   P[key]=a
  def cross(r,h):return rot(cq.Solid.makeCylinder(r,h,V(110-h/2,0,12.75),V(1,0,0)))
  a=P[shaft]
  axis=rot(cq.Solid.makeCylinder(5,4,V(110,-2,12.75),V(0,1,0)))
  b=a.fuse(cross(1.49,11).intersect(axis)).cut(cross(1.25,12)).clean()
  assert b.isValid() and len(b.Solids())==1 and 7<b.Volume()-a.Volume()<9
  P[shaft]=b
  pin=cross(1.25,18)
  P['fixed_spool_drive_pin'+j]=pin
  print('销轴重叠',hit_volume(pin,b),'线盘间隙',pin.distance(P['fixed_wet_spool'+j]),flush=True)
  ring=rot(tube(8.1,4.8,3.7,1));P['DIN471_10_clearance_only'+j]=ring
  for tag,q in [('挡圈',ring),('展开安装',rot(tube(8.5,5.05,3.7,47))),('钳尖外包络',rot(tube(9.5,5.25,4.7,30))),('钳身外包络',rot(cq.Solid.makeCylinder(13,65,V(110,34.7,12.75),V(0,1,0))))]:
   for n,s in P.items():
    if tag!='挡圈' and n not in early and not n.startswith('frame_sector'):continue
    if s is ring or n==shaft or not intersects(box(q),box(s)):continue
    vol=hit_volume(q,s)
    if vol>.0001:print('冲突',j,tag,n,round(vol,4),flush=True)
  print(j,'挡圈至轴筒/线盘/外封',*[round(ring.distance(P[k+j]),4) for k in ['output_cartridge_cage','fixed_wet_spool','fixed_oil_seal_outboard']],flush=True)
  if cfg.startswith('M2006') and i==0:
   for n,t in [('输出轴',P[shaft]),('外轴筒',P[cage]),('挡圈安装空间_不可加工',ring)]:cq.exporters.export(t,str(root/(n+'.step')))
 asm=cq.Assembly(name=cfg)
 for k,v in P.items():asm.add(v,name=k)
 asm.save(str(root/(cfg+'试配总装.step')))
