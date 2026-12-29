from drive import *
OR=np.array([110.,-29.,0.])
def yaw(s,ang):return s.rotate(tuple(OR),tuple(OR+ez),ang)
def arcshell(ri,ro,z0,z1,a,b):
 c=OR+ez*z0
 return yaw(cq.Solid.makeCylinder(ro,z1-z0,V(*c),V(*ez),b-a).cut(cyl(c-ez,ez,ri,z1-z0+2)),a)
def angular_screw(o,u,d,L):
 r=3.5 if d==4 else 2.75
 return cyl(o-u*d,u,r,d).fuse(cyl(o,u,1.6 if d==4 else 1.20,L)).clean()
def params(big):
 return (21.,-135.6,-64.5,5.,17.5,4,12,4) if big else (12.2,-102.,-54.2,3.0,9.5,3,6,3)
def boltlocs(big,clock=70):
 r,bz,fz,t,p,d,l,count=params(big)
 for i in range(count):yield OR+vector(clock+360*i/count,p*ex)+ez*(fz+t)
def mount(big,clock=70):
 r,bz,fz,t,p,d,l,count=params(big)
 ri=r+.65
 shell=[]
 for a,b in ([(69,97),(145,198)] if big else [(54,196)]):
  wall=arcshell(ri,ri+3.70,bz-1.2,fz+t,a,b)
  shell.append(wall)
 q=cyl(OR+ez*fz,ez,ri+.1,t)
 q=q.cut(cyl(OR+ez*(fz-.5),ez,12.95 if big else 6.80,t+1))
 screws=[]
 for pt in boltlocs(big,clock):
  q=q.cut(cyl(pt+ez,-ez,2.20 if big else 1.70,t+2))
  screws.append(angular_screw(pt,-ez,d,l))
 if big:q=q.cut(yaw(block(131.0,-55.,fz-1.,9.,52.,t+2.),-30.))
 m=q.fuse(*shell).clean()
 debug('mount',len(m.Solids()),m.isValid())
 return m,cq.Compound.makeCompound(screws)
def remove_old(v,big):
 r,bz,fz,t,p,d,l,count=params(big)
 a=math.degrees(math.atan2(-29,110))
 cut1=cyl(OR+ez*bz,ez,r+3.245,16.25)
 cut2=yaw(block(110-r-7.10,-34.1,bz,6.85,10.2,16.25),a)
 cut3=cyl(OR+ez*(bz-9),ez,r+.65,45.)
 # Cable mouths open to the edge of the plate. The loom enters from below with its motor.
 entry=yaw(block(73,-38.2 if not big else -35.9,bz-10,26.,18.4 if not big else 16.6,44.),70)
 w=v.cut(cut1,cut2,cut3,entry)
 parts=[p for p in w.Solids() if p.Volume()>30]
 # Detached remnants from the old rear collar must never be printed.
 assert len(parts)==1 and w.Volume()-parts[0].Volume()<30.1
 return parts[0]
def motor(big,orig,clock=70):
 r,bz,fz,t,p,d,l,count=params(big)
 # Reference outer profile, tapped bores and real output end.
 end=orig.intersect(cyl(OR+ez*(-62.7 if big else -54.4),ez,7.0,28))
 a=cyl(OR+bz*ez,ez,r,fz-bz)
 if big:
  a=a.fuse(cyl(OR+fz*ez,ez,12.5,2.0))
  a=a.fuse(cyl(OR+(fz+2)*ez,ez,8.35,1.0))
 for pt in boltlocs(big,clock):
  a=a.cut(cyl(pt,-ez,1.65 if big else 1.25,t+(10.0 if big else 4.0)))
 m=a.fuse(end).clean()
 assert m.isValid() and len(m.Solids())==1
 return m
def shaft_variant(P,big):
 shaft=P['fixed_shaft_01']
 return shaft if big else shaft.cut(block(95,-41,-54.,30,24,6.50))
def branch(big,clock=70):
 # Conservative solids for native lead root and pigtail. Beyond 11 mm from the connector, flexible wires are swept separately.
 if big:
  b=[block(86.24,-34.65,-109.9,6.9,14.8,4.15),block(92.1,-46.32,-110.15,12.4,12.62,4.4),block(76.0,-33.35,-109.25,16.,11.55,2.9)]
 else:
  b=[block(87.86,-36.75,-86.94,10.1,13.38,7.16),block(91.0,-40.,-84.40,9.2,22.,1.8),block(78.,-34.4,-87.5,12.,9.1,6.27)]
 q=[yaw(v,clock) for v in b]
 return cq.Compound.makeCompound(q)
def trial(cfg,clock=70):
 big=cfg==CONFIGS[1]
 P=driven(cfg);v=load(cfg,['motor_plate_split_2'])['motor_plate_split_2']
 m,mf=front(cfg);mot=motor(big,mf,clock);coup=shaft_variant(P,big)
 mount0,bolts=mount(big,clock)
 old=remove_old(v,big)
 debug('afterremove',len(old.Solids()),[(round(s.Volume(),1),box(s).round(1).tolist()) for s in old.Solids() if s.Volume()<2000])
 br=branch(big,clock).cut(cyl(OR-148*ez,ez,21.0 if big else 12.2,80.))
 plate=old.fuse(mount0)
 debug('afteradd',plate.isValid(),len(plate.Solids()),[(round(s.Volume(),1),box(s).round(1).tolist()) for s in plate.Solids() if s.Volume()<2000])
 Q={k:v for k,v in P.items() if not k.startswith(('motor_plate_split_2','motor_clamp','removable_motor_01','fixed_shaft_01'))}
 Q.update(dict(plate=plate,mot=mot,bolts=bolts,br=br,coup=coup))
 B={k:np.array(a['box']) for k,a in cache(cfg)['data'].items()}
 for n,v in Q.items():
  if n not in B or n.startswith(('frame_','core_','motor_','fixed_cover','output_cartridge','fixed_output_support','cover_mount','removable_motor','fixed_shaft')):B[n]=box(v)
 for k in ['mot','bolts','br','coup','plate']:
  q=Q[k] if k!='plate' else mount0
  hits=sweepcheck(q,{n:v for n,v in Q.items() if n!=k},B)
  debug('static',k,hits)
  for n in hits:debug(n,[box(s).round(2).tolist() for s in q.intersect(Q[n]).Solids()][:3])
 for n,q in [('mot',mot),('wire',br)]:
  for step in [1,4,10,15,20,24,30,38,44,55,62,72,80,100]:
   h=sweepcheck(q.translate((0,0,-step)),{k:v for k,v in Q.items() if k=='plate' or k.startswith('v30_C620')},B)
   if h:debug('insert',n,step,h)
 for i,o in enumerate(boltlocs(big,clock)):
  tests={'head':cyl(o,ez,3.5 if big else 2.75,100),'tool':cyl(o+ez*(4 if big else 3),ez,2.25 if big else 1.75,100),'hand':cyl(o+ez*103,ez,22,60)}
  debug('tools',i,[sweepcheck(x,{k:v for k,v in Q.items() if k=='plate' or k.startswith('v30_C620')},B) for x in tests.values()])
 for o,s in [('plate',plate),('motor',mot),('mount',mount0),('br',br)]:s.exportBrep(str(TMP/(cfg+'_trial_'+o+'.brep')))
if __name__=='__main__':
 for cfg in CONFIGS:trial(cfg)
