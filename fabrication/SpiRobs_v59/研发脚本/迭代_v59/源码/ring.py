from cabinet import *
BRACKET='core_bridge_clamp_halves'
GUARD='fixed_root_guard_hex'
def construct(p):
 root=p[ROOT];g=p[GUARD]
 ring=cyl([0,0,-14],ez,75.50,6).cut(cyl([0,0,-21.1],ez,72.15,13.2))
 x={};s1=[];s2=[]
 for i in range(3):
  theta=120*i+60
  a=vector(theta,[80.,0.,-3.60])
  b=vector(theta,[100.,-5.25,3.50])
  ring=ring.fuse(rotated(block(74.,-4.30,-14.,24.,8.60,6.),i))
  ring=ring.cut(rotated(cyl([94,0,-15.],ez,1.7,9.),i))
  # Close the obsolete tooling holes in the receiving plate.
  root=root.fuse(cyl(a-4.4*ez,ez,2.85,8.))
  g=g.fuse(zrot(cyl([100.,0,0],ez,1.85,32.),theta),zrot(block(95.5,-10,0.,9.0,5.0,32.),theta))
  g=g.cut(cyl(b-4.*ez,ez,1.7,5.),cyl(b,ez,3.40,30.))
  s2.append(screw(b,-ez,10))
  frame=f'frame_sector_{i+1}_upper'
  x[frame]=p[frame].cut(cyl(b-10.9*ez,ez,1.25,7.6))
 # Some of the old receiver slots also act as the nut reliefs. The bearing must remain flush.
 for j in range(6):
  a=vector(30+60*j,[80.,0.,-14.1])
  ring=ring.cut(cyl(a,ez,5.05,6.20))
 x.update({ROOT:root.fuse(ring).clean(),GUARD:g.clean(),'guard_to_frame_M3x10':union(s2)})
 return x
def cleanQ(P,X):
 return {n:s for n,s in {**P,**X}.items() if n not in [BRACKET,'core_clamp_M3_nuts','core_clamp_M3x14_screws']}
def trial():
 for cfg in CONFIGS:
  p=chamber_final(cfg);x=construct(p);Q=cleanQ(p,x)
  loc=TMP/(cfg+'_receiver');loc.mkdir(exist_ok=True)
  b={k:box(v) for k,v in Q.items()}
  checks={}
  for n,t in x.items():
   debug(cfg,n,t.isValid(),len(t.Solids()),round(t.Volume(),2))
   assert t.isValid()
   if 'M3x10' not in n:assert len(t.Solids())==1
   t.exportBrep(str(loc/(n+'.brep')))
   h=sweepcheck(t,{k:v for k,v in Q.items() if k!=n},b)
   checks[n]=h
   if h:debug(n,h)
   for k in h:debug(k,[(box(z).round(2).tolist(),round(z.Volume(),4)) for z in t.intersect(Q[k]).Solids()][:4])
  for i in range(3):
   a=vector(60+120*i,[80.,0.,-3.60]);b1=vector(60+120*i,[100.,-5.25,3.50])
   for j,o in [(1,b1)]:
    obs={k:v for k,v in Q.items() if not k.startswith(('guard_to_frame_','receiver_to_ring_','fixed_cover','cover_mount')) and (j==1 or not k.startswith(('arm_module','root_top','root_base','fixed_tendon','continuous_tendon',GUARD)))}
    for tag,r,z,ht in [('头',2.75,0.,90.),('杆',1.75,3.,100.),('握',22.,103.,65.)]:
     h=sweepcheck(cyl(o+z*ez,ez,r,ht),obs,b)
     checks[f'驱动柄{i}_{j}_{tag}']=h
     if h:debug(i,j,tag,h)
  write(LOG/(cfg+'臂根闭环与护罩.json'),checks)
if __name__=='__main__':trial()
