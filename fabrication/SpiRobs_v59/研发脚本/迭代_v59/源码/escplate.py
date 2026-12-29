from escfit import *
OC=np.array([94.4,12.70,-87.50])
def p610():
 ref=baseboard()
 assert all(s.isValid() for s in ref.values())
 return cq.Compound.makeCompound(list(ref.values()))
def post(x0,y0,z0,dx,dy,h):
 return block(x0,y0,z0,dx,dy,h-z0)
def snaps():
 # Four edge seats under the two bare margins. Keep clear of the heat sink and pads.
 t=[]
 for side in (-1.,1.):
  for y in ([-5.,16.2] if side<0 else [-6.5,14.7]):
   x=10.20
   foot=post(x,y-2.5,-23,2.30,5.,-2.15)
   rim=post(11.42,y-2.5,-2.22,1.08,5.,.22)
   q=foot.fuse(rim).clean()
   t.append(q.mirror('YZ') if side<0 else q)
  sec=[(11.42,-23),(12.74,-23),(12.74,1.30),(11.64,1.30),(10.20,.00),(10.20,-.15),(11.42,-.15)]
  hook=cq.Workplane('XZ',origin=(0,7.3,0)).polyline(sec).close().extrude(4.8).val()
  t.append(hook.mirror('YZ') if side<0 else hook)
 # Shallow longitudinal stops beside both sets of leads. Neither stop presses the terminal.
 t.append(post(7.9,-23.75,-23.,3.,2.43,-.95))
 t.append(post(-5.30,24.33,-23.,2.8,2.30,-1.12))
 return t
def placed(s,i):return rotated(zrot(s,-19.1).translate(tuple(OC)),i)
def chamber(P):
 old=P['v24_central_electronics_canister']
 t=old.cut(cyl([0,0,-104],ez,63.,77.90))
 assert len(t.Solids())==1
 for i in range(3):
  t=t.cut(rotated(cyl([50,0,-76],ex,7.5,27),i))
 t=t.clean()
 assert len(t.Solids())==1 and t.isValid()
 return t
def proposal(P):
 q=p610();t=snaps();new={};keys=[]
 for i in range(3):
  n='motor_plate_split_'+('2' if i==0 else '1')
  old=new.get(n,P[n])
  new[n]=old.fuse(*[placed(v,i) for v in t])
  debug('plate',n,len(new[n].Solids()),new[n].isValid())
  if len(new[n].Solids())>1:
   for o in new[n].Solids():debug('bits',box(rotated(o,-i)).round(2))
  new[f'v27_C610_controller_{i+1:02d}_envelope']=placed(q,i)
 new['v24_central_electronics_canister']=chamber(P)
 return new
def checks(P,new):
 Q={**P,**new};Q={n:v for n,v in Q.items() if not n.startswith('electronics_radial_port_sleeve')}
 B={n:box(s) for n,s in Q.items()}
 rec={}
 for n,v in new.items():
  h=sweepcheck(v,{k:s for k,s in Q.items() if k!=n},B)
  rec[n]=h;debug(n,h)
  for k in h:debug(k,'overlap',[(box(s).round(3).tolist(),round(s.Volume(),4)) for s in v.intersect(Q[k]).Solids()][:11])
 for i in range(3):
  o=rotated(cyl([46,0,-76],ex,7.,65.),i)
  t={k:s for k,s in Q.items() if not k.startswith(('motor_', 'v27_C610'))}
  h=sweepcheck(o,t,B);debug('terminal before plate',i,h);rec[f'穿孔{1+i}']=h
  # Project the complete external module down towards the bench, avoiding the frame and shell.
  env=placed(block(-13.,-25.,-230.,26.,52.,234.),i)
  obs={k:s for k,s in Q.items() if not k.startswith(('motor_','v27_C610','removable_motor','fixed_cover','cover_mount'))}
  h=sweepcheck(env,obs,B);debug('plate insertion',i,h);rec[f'入框{1+i}']=h
  for j,shape in enumerate(snaps()):
   c=placed(shape,i);plate='motor_plate_split_'+('2' if i==0 else '1')
   strength=c.intersect(P[plate]).Volume()
   if strength<3.:debug('support check',j,strength)
  board=Q[f'v27_C610_controller_{i+1:02d}_envelope']
  debug('board',len(board.Solids()),board.isValid())
 return rec
def run():
 P=legacy_final(CONFIGS[0]);new=proposal(P)
 assert all(a.isValid() for a in new.values())
 rec=checks(P,new)
 root=TMP/'esc';root.mkdir(exist_ok=True)
 for n,v in new.items():v.exportBrep(str(root/(n+'.brep')))
 write(TMP/'escfit57.json',rec)
if __name__=='__main__':run()
