from geom import *
from rails import sweepcheck
def block(x,y,z,X,Y,Z):return cq.Solid.makeBox(float(X),float(Y),float(Z),V(x,y,z))
def screw(o,axis,L,r=1.20):
 o=np.asarray(o);u=np.asarray(axis);return cyl(o-u*3,u,2.75,3).fuse(cyl(o,u,r,L)).clean()
def add_pilot(s,x,z,depth,old_depth):
 # Return a smooth bore for subsequent finishing, keeping the outside face and bottom stock.
 piece=cyl([x,0,z],[0,0,1],1.70,old_depth+.08)
 solid=s.fuse(piece).cut(cyl([x,0,z-.01],[0,0,1],1.25,depth+.01))
 assert len(solid.Solids())==len(s.Solids()) and solid.isValid()
 return solid
def cage(v,sep=16.50):
 # Replace the interrupted end flange with two tabs connected to a continuous annular shoulder.
 y=27.5
 a=v.cut(block(88,y,-10,44,8,48)).clean()
 # Original relief bores intruded 0.10 into the cylinder end, cap this gap.
 a=a.fuse(cyl([110,27.20,12.75],[0,1,0],13.20,3.80).cut(cyl([110,26,12.75],[0,1,0],11.01,6))).clean()
 for sign in [-1,1]:
  z=12.75+sign*sep
  ear=block(106.35,y,min(12.75+sign*11.35,z),7.3,3.5,sep-11.35).fuse(cyl([110,y,z],[0,1,0],3.65,3.5)).clean()
  a=a.fuse(ear).clean().cut(cyl([110,26,z],[0,1,0],1.70,6)).clean()
 assert a.isValid() and len(a.Solids())==1
 return a
def seat(s,sep=16.50):
 # Local material added only on the inward face of the fixed shoulder.
 a=s
 for sign in [-1,1]:
  z=12.75+sign*sep
  boss=block(105.8,19.0,z-4.4,8.4,8.50,8.8)
  boss=boss.cut(cyl([110,18,12.75],[0,1,0],13.4,12))
  a=a.fuse(boss).cut(cyl([110,27.51,z],[0,-1,0],1.25,7.71))
 a=a.cut(block(105.75,27.50,-9.25,8.5,12.0,11.25))
 assert len(a.Solids())==1 and a.isValid()
 return a
def newparts(P,sep=16.50):
 a=add_pilot(P['frame_sector_1_upper'],94,-8,5.50,4.50)
 b=add_pilot(P['frame_sector_1_lower'],125,-110,6.5,5.5)
 s=seat(a,sep)
 c=cage(P['output_cartridge_cage_01'],sep)
 return {'frame_sector_1_upper':s,'frame_sector_1_lower':b,'output_cartridge_cage_01':c,
 'fixed_output_support_cartridge_screw_01_01':screw([110,31,12.75-sep],[0,-1,0],10),
 'fixed_output_support_cartridge_screw_01_02':screw([110,31,12.75+sep],[0,-1,0],10)}
def trial(cfg):
 P=load(cfg);B={k:box(v) for k,v in P.items()}
 for sep in [16.50]:
  change=newparts(P,sep)
  skip=['core_bridge_M3x10_screws','motor_plate_M3x10_screws']
  Q={**P,**change};Bs={**B,**{k:box(v) for k,v in change.items()}}
  for n,v in change.items():
   brief=v
   if n.startswith('frame'):
    brief=v.cut(P[n]);debug(n,'delta+',brief.Volume(),'delta-',P[n].cut(v).Volume())
   debug(cfg,n,'solids',len(v.Solids()),'hits',sweepcheck(brief,{k:t for k,t in Q.items() if k!=n and k not in skip},Bs))
  for sign in [-1,1]:
   z=12.75+sign*sep
   probes={'bolt':cyl([110,31,z],[0,1,0],2.75,52),'driver':cyl([110,34,z],[0,1,0],1.75,100),'hand':cyl([110,134,z],[0,1,0],22,60)}
   for tag,q in probes.items():
    obstacles={k:t for k,t in Q.items() if ('cover' not in k and 'cartridge_screw' not in k and 'arm_module' not in k)}
    debug(sign,tag,sweepcheck(q,obstacles,Bs))
  for n in change:change[n].exportBrep(str(TMP/(cfg+n+'.brep')))
if __name__=='__main__':
 for cfg in CONFIGS:trial(cfg)
