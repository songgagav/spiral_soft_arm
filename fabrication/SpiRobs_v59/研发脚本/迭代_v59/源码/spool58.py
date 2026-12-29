from geom import *
def spool_compensation(d=.10,b=.05,offset=0.):
 # Printed Z is the axial direction Y. Extend only the top and bottom of the two horizontal bores.
 # Torque contact is in the transverse direction Z. Nominal width there remains 2.70 mm.
 X,Y,Z=np.eye(3)
 o=110.*X+12.75*Z
 def axial(y,r,w):return cyl(o+y*Y,Y,r,w)
 drum=axial(-3.5,12.,1.).fuse(axial(-2.5,10.,5.),axial(2.5,12.,1.)).cut(axial(-4.,5.05,8.))
 for z,r,h in [(0.,1.35,d),(6.8,.4,b)]:
  a=o+z*Z-15.*X+(offset*Y if z else 0.*Y)
  if h:
   path=cq.Workplane(cq.Plane(origin=V(*a),xDir=V(*Y),normal=V(*X))).slot2D(2*r+2*h,2*r).extrude(30.).val()
  else:path=cyl(a,X,r,30.)
  drum=drum.cut(path)
 drum=drum.clean()
 assert drum.isValid() and len(drum.Solids())==1
 return drum
if __name__=='__main__':
 from objectrules import *
 from packplates import Plate,turned,mesh
 import windingprint as wp
 gpath=plates[0]
 cases=[(.0,0.),(.06,0.),(.08,.04),(.1,.04),(.12,.04),(.14,.06),(.16,.06)]
 for d,b in cases:
  tag=f'comp{round(d*100)}_{round(b*100)}'
  pth=TMP/(tag+'_test');pth.mkdir(exist_ok=True)
  f=pth/gpath.name
  q=Plate(Path(),f.stem);q.path=f
  s=spool_compensation(d,b)
  for i in range(3):
   q.put('光筒线盘 %02d'%(i+1),turned(mesh(rotated(s,i),'盘'),az=-120*i,x=90),132+i*39,218)
  q.export()
  plates[0]=f
  for xy in [.95,.75,.55]:
   label=tag+'_'+str(round(100*xy))
   opts=dict(support_material_xy_spacing=xy,support_material_enforce_layers=0,support_material_spacing=1.,support_material_threshold=15,dont_support_bridges=1)
   reg=TMP/label
   if not (reg/'rows.json').exists():
    f2=configure(0,[('光筒线盘',opts)],reg);g=reg/'0.gcode'
    a=subprocess.run([str(exe)]+read(dest/'0.json')['settings']+['--output',str(g),str(f2)],capture_output=True)
    assert a.returncode==0,a.stderr
    wp.test(reg)
    plates[0]=gpath
    t=spans(reg,0);write(reg/'rows.json',t)
    plates[0]=f
   t=read(reg/'rows.json')
   v=read(LOG/(label+'线盘与导向逐层.json'))
   items=[y[o]for y in v.values()for o in ['穿线孔','承力销孔']]
   debug('SELECT',label,round(s.Volume(),3),max(t[x+'最长空段'][0]for x in ['桥接','悬垂']),sum(v1.get('支撑',{}).get('疑点线段',0)for v1 in items),min(y['承力销孔']['本体']['矩形料道余量']for y in v.values()),min(y['穿线孔']['本体']['矩形料道余量']for y in v.values()))
 plates[0]=gpath
