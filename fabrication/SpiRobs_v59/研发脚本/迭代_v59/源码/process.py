from mount import *
import bores
SEP=16.5
def caps():
 for x in [98.,122.]:
  for z in [-3.90,29.40]:
   yield (np.array([x,-66.5,z]),np.array([0.,1.,0.]),3.5,3.10)
 for x in [96.2,123.8]:
  for y in [-42.8,-15.2]:
   yield (np.array([x,y,39.]),np.array([0.,0.,-1.]),3.0,2.80)
def capboss(s):
 bosses=[];drills=[]
 for o,u,h,r in caps():
  bosses.append(cyl(o+u*h,u,r,10.25-h));drills.append(cyl(o+u*(h-.01),u,1.25,10.27-h))
 q=s.fuse(*bosses).cut(*drills)
 assert q.isValid() and len(q.Solids())==1
 return q
def group(s):
 return cq.Compound.makeCompound([rotated(s,i) for i in range(3)])
def candidate(cfg,P):
 change={}
 for f in (TMP/(cfg+'_rail')).glob('*.brep'):change[f.stem]=cq.Shape.importBrep(str(f))
 change['core_bridge_M3x10_screws']=group(screw([94,0,-14],[0,0,1],10))
 change['motor_plate_M3x10_screws']=group(screw([125,0,-115],[0,0,1],10))
 c=cage(P['output_cartridge_cage_01'],SEP)
 for i in range(3):
  a,b=[f'frame_sector_{i+1}_{t}' for t in ['upper','lower']]
  s=add_pilot(rotated(P[a],-i),94,-8,5.5,4.5)
  s=capboss(seat(s,SEP))
  change[a]=rotated(s,i)
  change[b]=rotated(add_pilot(rotated(P[b],-i),125,-110,6.5,5.5),i)
  change[f'output_cartridge_cage_{i+1:02d}']=rotated(c,i)
  for j,sign in enumerate([-1,1]):
   change[f'fixed_output_support_cartridge_screw_{i+1:02d}_{j+1:02d}']=rotated(screw([110,31,12.75+sign*SEP],[0,-1,0],10),i)
  debug('frame',cfg,i,'ready')
 return change
def readmodel(cfg):
 P=load(cfg)
 for f in (TMP/(cfg+'_mount')).glob('*.brep'):P[f.stem]=cq.Shape.importBrep(str(f))
 return P
def audit(cfg):
 P=load(cfg);change=candidate(cfg,P)
 loc=TMP/(cfg+'_mount');loc.mkdir(exist_ok=True)
 for n,v in change.items():
  assert v.isValid() and len(v.Solids())==len(P[n].Solids()),n
  v.exportBrep(str(loc/(n+'.brep')))
 Q={**P,**change};B={k:np.array(a['box']) for k,a in cache(cfg)['data'].items()}
 for n,v in change.items():B[n]=box(v)
 checks={}
 for n,v in change.items():
  brief=v
  if n.startswith('frame') or n.startswith(('motor_plate_split_','core_bridge_clamp_')):brief=v.cut(P[n])
  hits=sweepcheck(brief,{k:t for k,t in Q.items() if k!=n},B)
  checks[n]=dict(added_or_new=round(brief.Volume(),5),hits=hits)
  debug(n,checks[n])
 steps={}
 for i in range(3):
  def check(tag,shape,exclude=()):
   out=sweepcheck(rotated(shape,i),{k:v for k,v in Q.items() if not k.startswith(exclude)},B)
   steps[f'{i+1}_{tag}']=out
   debug(cfg,i,tag,out)
  # The service openings must pass the entire outside diameter, including tooth tips.
  for gear,o,d,t,r in [('in',[110,-29,27.0],[0,0,1],90,16.4),('out',[110,-55.5,12.75],[0,-1,0],110,16.4)]:
   obs={k:v for k,v in Q.items() if k.startswith(('frame_sector_','frame_top_bridge','frame_side_bridge','core_bridge','fixed_central_shell'))}
   key=f'{i+1}_gear_{gear}'
   steps[key]=sweepcheck(rotated(cyl(o,d,r,t),i),obs,B);debug(key,steps[key])
  skip=('fixed_cover_','fixed_oil_seal_outboard','fixed_bearing_outer','fixed_labyrinth_outboard','output_cartridge_cage','fixed_output_support_cartridge_screw','fixed_output_shaft','DIN471')
  # Solid swept envelopes from positive local Y to installed datums.
  check('筒体',cyl([110,4.7,12.75],[0,1,0],13.2,147),skip)
  check('筒肩',cyl([110,3.7,12.75],[0,1,0],10.7,147),skip)
  check('耳片',block(106.35,27.5,12.75-SEP-3.65,7.3,130,(SEP+3.65)*2),skip)
  for sign in [-1,1]:
   z=12.75+sign*SEP
   for tag,r,y,l in [('杆',1.20,21,135),('螺钉头',2.75,31,128),('批杆',1.75,34,100),('握持',22,134,60)]:
    check(tag+str(sign),cyl([110,y,z],[0,1,0],r,l),('fixed_cover_','fixed_output_support_cartridge_screw'))
 write(LOG/(cfg+'装配修订.json'),dict(change=checks,access=steps))
 bores.run(cfg+'_改',Q)
if __name__=='__main__':
 for cfg in CONFIGS:audit(cfg)
