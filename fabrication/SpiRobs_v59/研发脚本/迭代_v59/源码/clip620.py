from c620 import *
def real(P,i,shape):return clip_to(shape,True,i,P)
def prepare():
 cfg=CONFIGS[1];P=legacy_final(cfg)
 raw=raw620()
 blocklocal=cq.Compound.makeCompound(list(raw.values()))
 Q=P.copy();X={};test={}
 for i in range(3):
  host='motor_plate_split_'+('2' if i==0 else '1')
  n=f'v30_C620_controller_{i+1:02d}_envelope'
  loc=lambda s:real(P,i,s)
  # Switch must remain free through the entire slot, with no inadvertent actuation.
  notch=loc(block(13.08,5.35,-26.0,2.,2.70,28.))
  backcut=loc(block(-3.50,-2.5,-26.,7.,.59,14.))
  before=Q[host];v=before.cut(notch,backcut)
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
 root=TMP/'esc620';root.mkdir(exist_ok=True)
 for n,v in X.items():v.exportBrep(str(root/(n+'.brep')))
 write(LOG/'C620退扣与开关.json',test)
if __name__=='__main__':prepare()
