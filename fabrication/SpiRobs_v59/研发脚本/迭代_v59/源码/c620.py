from escfit import *
def reorient(v):
 return v.rotate((0,0,0),(1,0,1),180.).translate((0,5.4,1.7))
def raw620():
 m=oem('C620');q=m.Solids()
 body={i:reorient(v) for i,v in enumerate(q[1:18],1)}
 fixed=q[0].fix()
 debug('power housing',fixed.isValid(),len(fixed.Solids()),box(fixed))
 if not fixed.isValid():fixed=block(-30.7,-5.3,-4,8.50,8,8)
 body[0]=reorient(fixed)
 # Exact short ends of the three phase wires. The loose length is represented separately.
 for i,s in enumerate(q[18:21]):body[i+18]=reorient(s.intersect(block(10,-8,-10,20,22,20)))
 p=cq.Solid.makeSolid(m.Shells()[24]);debug('pigtail',p.isValid(),box(p).round(2))
 if p.isValid():body[21]=reorient(p.intersect(block(-35,-6,-8,4.3,13,16)))
 for k in list(body):
  if not body[k].isValid():
   debug('bad',k,box(body[k]),len(body[k].Solids()))
   body[k]=body[k].fix()
 assert all(t.isValid() for t in body.values())
 return body
def run():
 cfg=CONFIGS[1];P=legacy_final(cfg)
 v=raw620();q=cq.Compound.makeCompound(list(v.values()))
 debug('body',len(q.Solids()),q.isValid(),box(q).round(2))
 host=P['motor_plate_split_2']
 def loc(t):return clip_to(t,True,0,P)
 def hits(t,ob):return sweepcheck(t,ob)
 bench={'plate':host,'motor':P['removable_motor_01'],'frame':P['frame_sector_1_upper']}
 for i,s in v.items():
  h=hits(loc(s),bench)
  if h:
   debug(i,h,box(s).round(2))
   for n in h:debug(n,[(box(o).round(3).tolist(),o.Volume()) for o in loc(s).intersect(bench[n]).Solids()][:5])
 hook=loc(block(-3.01,-1.20,-27.8,6.02,2.0,22))
 body=host.cut(hook)
 debug('latch contact',[(side,round(loc(q.translate(tuple(side))).intersect(host).Volume(),3)) for side in [(0,0,-1.),(0,0,1.)]])
 for dz in (1.,6.,12.,17.,24.,30.,36.,44.,51.,57.):
  h=loc(q.translate((0,0,-dz))).intersect(body).Volume()
  if h>.00001:debug('in',dz,h)
 q.exportBrep(str(TMP/'real620.brep'))
if __name__=='__main__':run()
