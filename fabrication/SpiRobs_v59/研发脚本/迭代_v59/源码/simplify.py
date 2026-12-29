from bridges import *
from bores import rings
def thicken(v):
 # Preserve the M5 nut support plane and tip cavity, close unused recess below the cavity.
 for a in [30.,210.]:
  for sg in [-1,1]:
   q=block(74.70,.60 if sg==1 else -5.,-21.,8.65,4.40,10.7)
   q=q.cut(cyl([80,-5.2,-16.50],ey,1.65,10.4))
   v=v.fuse(zrot(q,a))
 assert v.isValid() and len(v.Solids())==2
 return v
def screw_axis(v):
 c=[]
 for o,u,r,V in rings(v):
  c.append((r,o+u*((V@u).mean()-o@u)))
 c.sort(key=lambda x:-x[0])
 u=c[1][1]-c[0][1];u=u/np.linalg.norm(u)
 return c[0][1]+1.5*u,u
def covers(P):
 changes={}
 for i in range(6):
  cover=f'fixed_cover_upper_panel_{i+1:02d}'
  b='cover_mount_m3_screw_'+str(27+3*i)
  a=P[cover];o,u=screw_axis(P[b])
  if i%2==0:
   # Upper face at z=8 has room for a recessed head. The same tip location keeps the available thread depth.
   v=a.cut(cyl(o-86*u,u,3.5,90.0))
   seat=o+4*u
  else:
   # Fill the old 2 mm counterbore, adding a continuous external bearing face for the same bolt.
   v=a.fuse(cyl(o-2*u,u,4.08,2.15)).cut(cyl(o-2.2*u,u,1.70,4.0))
   seat=o-2*u
  assert v.isValid() and len(v.Solids())==1,cover
  changes[cover]=v
  changes[b]=screw(seat,u,10.,1.24)
 return changes
def run(cfg):
 P=linked(cfg)
 ch=covers(P);ch['core_bridge_clamp_halves']=thicken(P['core_bridge_clamp_halves'])
 Q={**P,**ch};B={k:np.array(a['box']) for k,a in cache(cfg)['data'].items()}
 out=TMP/(cfg+'_simple');out.mkdir(exist_ok=True)
 for n,v in Q.items():
  if n.startswith(('frame_','core_','motor_','fixed_cover','output_cartridge','fixed_output_support','cover_mount')):B[n]=box(v)
 info={}
 for n,v in ch.items():
  q=v if n.startswith('cover_mount') else v.cut(P[n])
  hits=sweepcheck(q,{k:t for k,t in Q.items() if k!=n},B) if q.Volume()>.0001 else {}
  info[n]={'hits':hits,'vol':q.Volume(),'delta':v.Volume()-P[n].Volume()}
  if n.startswith('cover_mount'):
   o,u=screw_axis(v)
   p={k:t for k,t in Q.items() if k!=n}
   tests={'head':cyl(o-120*u,u,2.75,120),'shank':cyl(o-80*u,u,1.24,90),'driver':cyl(o-103*u,u,1.75,100),'hand':cyl(o-163*u,u,22,60)}
   info[n]['tool']={k:h for k,s in tests.items() if (h:=sweepcheck(s,p,B))}
   panel=Q['fixed_cover_upper_panel_%02d'%((int(n[-2:])-27)//3+1)]
   ann=cyl(o,u,2.75,.12).cut(cyl(o-.1*u,u,1.7,.4))
   info[n]['head_percent']=round(100*panel.intersect(ann).Volume()/ann.Volume(),4)
  debug(cfg,n,info[n])
  v.exportBrep(str(out/(n+'.brep')))
 c='core_bridge_clamp_halves';v=ch[c]
 for a in [30.,210.]:
  for sg in [-1,1]:
   q=zrot(cyl([80,sg*.6,-16.5],ey*sg,2.75,4.4).cut(cyl([80,sg*.5,-16.5],ey*sg,1.65,4.6)),a)
   ratio=[round(t.intersect(q).Volume()/q.Volume(),4) for t in [P[c],v]]
   info['ear'+str(a)+'_'+str(sg)]=ratio;debug('ear',a,sg,ratio)
 halves=v.Solids()
 for i,m in enumerate(halves):
  d=np.array([-.5,3**.5/2,0]);d*=-np.sign(np.array(m.Center().toTuple())@d)
  obs={'shell':P['fixed_central_shell'],'other':halves[1-i]}
  info['approach'+str(i)]={str(l):h for l in [0,.3,1,2,3,4,6,8,10,12,16,20,25,30,40,50,60,70,90,110,130,150] if (h:=sweepcheck(m.translate(tuple(-d*l)),obs))}
  debug('half',i,info['approach'+str(i)])
 write(LOG/(cfg+'罩板与夹耳.json'),info)
def simplified(cfg):
 P=linked(cfg)
 for f in (TMP/(cfg+'_simple')).glob('*.brep'):P[f.stem]=cq.Shape.importBrep(str(f))
 return P
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
