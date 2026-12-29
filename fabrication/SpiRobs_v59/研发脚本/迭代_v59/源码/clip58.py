from escplate import *
def c610():
 cfg=CONFIGS[0];Q=final(cfg);q=p610();B={n:box(v) for n,v in Q.items()}
 parts=snaps()
 res={}
 # The four seats slope outwards above z=-2.15. A board descending vertically
 # first passes the two deflected snap lips and then stops at the seats.
 for j,v in enumerate(parts):
  sign=(-1 if j==2 else 1)
  h=0. if j not in [2,5] else 1.16
  shift=v.translate((h*sign,0.,0.))
  rec=dict(静态净距=v.distance(q),移开后间隙=shift.distance(q),入座穿透=shift.intersect(q).Volume())
  if h:
   envelope=block(-14.1 if sign<0 else 11.36,2.5,-5.,2.74,4.8,6.4)
   fixed=Q['motor_plate_split_2'].cut(placed(v,0))
   rec['释放背隙穿透']=placed(envelope,0).intersect(fixed).Volume()
  res[f'座{j}']=rec;debug(j,rec)
 for tag,u in [('向上',ez),('向下',-ez),('前',-ey),('后',ey),('左',-ex),('右',ex)]:
  vol=[round(t.intersect(q.translate(tuple(.80*u))).Volume(),5) for t in parts]
  res['约束'+tag]=vol;debug(tag,vol)
 # Rotation of flexible contacts requires a physical trial. Nominal simplified cantilever estimate.
 E=[900.,1500.,2200.];L=[17.,21.];delta=1.16;b=4.80;t=1.32
 res['弹性估算']=[dict(E=e,有效长=l,名义端力N=e*b*t**3*delta/(4*l**3),最大表面应变=1.5*t*delta/l**2) for e in E for l in L]
 for i in range(3):
  # Pressure applied to the insulated board edge on a separate plate before motor installation.
  bench={k:v for k,v in Q.items() if k.startswith(('motor_plate_split',))}
  for j,s in enumerate((-1,1)):
   t1=placed(cyl([s*10,5.,1.55],ez,6.,70.),i)
   t2=placed(cyl([s*14.9,5.,-.5],ez,1.4,96.),i)
   for tag,o in [('压板边',t1),('释放卡舌',t2)]:
    res[f'{tag}{i}_{j}']=sweepcheck(o,bench,B)

  for j in [2,5]:
   sign=-1 if j==2 else 1
   slide=placed(parts[j],i)
   host=Q['motor_plate_split_2' if i==0 else 'motor_plate_split_1']
   ref=host.cut(placed(parts[2],i),placed(parts[5],i))
   if j==2:
    q1=Q[f'v27_C610_controller_0{i+1}_envelope']
    # Shift to the installed frame on the bench and project in the direction of removal.
    from entry import blockages
    def view(k):
     v,f=[q1,ref,slide][int(k)].tessellate(.025,.09)
     return np.array([p.toTuple()for p in v]),np.array(f,np.int32)
    res[f'卡舌让开后线路板{i}']=blockages(view,'0',['1'],-ez,.045)
   ht=1.16
   outer=placed(parts[j].translate((sign*ht,0.,0)),i)
   target=Q[f'v27_C610_controller_0{i+1}_envelope']
   res[f'外拨卡舌后挂钩{i}_{j}']=dict(板边净距=outer.distance(target),穿透=outer.intersect(target).Volume())
 write(LOG/'C610扣入与止退.json',res)
from c620 import *
def real(P,i,shape):return clip_to(shape,True,i,P)
def c620test():
 cfg=CONFIGS[1];P=legacy_final(cfg)
 raw=raw620()
 blocklocal=cq.Compound.makeCompound(list(raw.values()))
 Q=final(cfg);X={};test={}
 for i in range(3):
  host='motor_plate_split_'+('2' if i==0 else '1')
  n=f'v30_C620_controller_{i+1:02d}_envelope'
  loc=lambda s:real(P,i,s)
  # Switch must remain free through the entire slot, with no inadvertent actuation.
  notch=loc(block(13.08,5.35,-26.0,2.,2.70,28.))
  backcut=loc(block(-3.50,-2.5,-26.,7.,.59,14.))
  before=P[host];v=Q[host]
  assert v.isValid() and len(v.Solids())==1
  Q[host]=v;X[host]=v
  ctrl=loc(blocklocal)
  if not ctrl.isValid():ctrl=ctrl.fix()
  debug('board',i,ctrl.isValid(),len(ctrl.Solids()))
  assert ctrl.isValid()
  Q[n]=ctrl;X[n]=ctrl
  test[f'轨道改动{i}']=dict(切除体积=before.Volume()-v.Volume(),原穿透=loc(raw[13]).intersect(before).Volume(),改后净距=loc(raw[13]).distance(v))
  hook=loc(block(-3.02,-1.17,-27.72,6.04,1.92,23.72));slide=v.cut(hook)
  # Rectangular housing, switch, power lead, socket and phase ends. Independent swept prisms.
  probes=[block(-12.9,0,-154.,25.8,11.5,178.70),block(11.73,6.15,-151.,1.5,1.10,151.20)]
  probes+=[block(-5.25,2.15,-154.,10.5,2.50,185.7)]
  for j,b in enumerate(probes):
   test[f'退扣插入{i}_{j}']=sweepcheck(loc(b),{'导轨':slide})
  for dz in [-1,1]:
   test[f'止退{i}_{dz}']=loc(blocklocal.translate((0,0,dz))).intersect(v).Volume()
  # Euler–Bernoulli cantilever deflection band from the fixed heel z=-4 to the ramp.
  l=23.7;dz=1.23;ov=0.;t=0.95;back=[]
  for j in range(24):
   d0=l*j/24.;d1=l*(j+1)/24.;x=d1/l;dy=dz*x*x*(3.-x)*.5
   if dy<.01:continue
   v0=loc(block(-3.,-1.15-dy,-4.-d1,6.,dy,d1-d0))
   h=v0.intersect(slide).Volume();ov+=h
   if h>.0001:back.append([round(d0,1),round(dy,3)])
  test[f'舌背{i}']=dict(退量=dz,穿透=ov,受限=back)
  # Power terminal and CAN clearance on frame side, motor phase end away from frame.
  test[f'供电与相线端{i}']=sweepcheck(ctrl,{k:s for k,s in Q.items() if k!=n and k.startswith(('fixed_central','frame_sector','motor','removable_motor','v24_central','fixed_cover','fixed_shaft','v30_merge','drive_seal'))})
  debug('local',i,[(k,v) for k,v in test.items() if v and str(i) in k][-6:])

  test[f'小变形参数{i}']=[dict(E=e,单舌端力N=e*6.*t**3*dz/(4*l**3),最大表面应变=1.5*t*dz/l**2)for e in [900.,1500.,2200.]]
 write(LOG/'C620退扣与开关.json',test)
if __name__=='__main__':c610();c620test()
