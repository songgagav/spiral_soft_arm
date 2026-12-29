from model import *
def lower_plates(P):
 cfg=CONFIGS[0];src=load(cfg,['motor_plate_split_1','motor_plate_split_2'])
 r,bz,fz,t,p,d,l,count=params(False)
 sh=arcshell(r+.65,r+4.35,bz-8.2,bz,54,196)
 sup,m=mount(False)
 full=sup.fuse(sh).clean()
 a={}
 for j in [1,2]:
  name=f'motor_plate_split_{j}';old=src[name]
  ids=[0] if j==2 else [1,2]
  for i in ids:old=rotated(remove_old(rotated(old,-i),False),i)
  main=old.cut(block(-145,-145,-140,290,290,32)).translate((0,0,-7))
  lug=P[name].intersect(block(-145,-145,-150,290,290,40.))
  debug('base',j,box(main),len(lug.Solids()))
  v=main.fuse(lug,*[rotated(full,i) for i in ids])
  debug('before',j,v.isValid(),len(v.Solids()))
  a[name]=v
 for n in ['motor_lap_screws','motor_lap_washers','motor_lap_nuts']:a[n]=P[n].translate((0,0,-7))
 return a
def run():
 cfg=CONFIGS[0];P=faced(cfg)
 a=lower_plates(P);d=TMP/'flat';d.mkdir(exist_ok=True)
 Q={**P,**a};B={k:box(s) for k,s in Q.items()}
 check={}
 for n,v in a.items():
  check[n]=sweepcheck(v,{k:t for k,t in Q.items() if k!=n},B)
  debug('hits',n,check[n])
  for k in check[n]:debug(k,[(box(t).round(4),t.Volume()) for t in v.intersect(Q[k]).Solids()])
  for s in v.Solids():
   feet=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.Center().z+115)<1e-4 and abs(f.normalAt().z)>.99999]
   debug('foot',n,round(sum(f.Area() for f in feet),1))
  v.exportBrep(str(d/(n+'.brep')))
 write(LOG/'M2006下移电机板.json',check)
if __name__=='__main__':run()
