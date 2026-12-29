from servicecase import *
ANGLES=[45.,150.,289.]
def slot(t):
 b=block(55.,-8.,-235.,23.,16.,36.)
 b=b.fillet(3.,[e for e in b.Edges() if e.Center().z>-199.5 and e.Length()>22.5])
 return zrot(b,t)
def shell58(P,finish=True):
 # The plugs stay outside when the lid is lifted. Open-ended notches run out on the last layer.
 env=cyl([0,0,-222.1],ez,68.,201.1).fuse(cyl([0,0,-21.],ez,71.5,13.))
 env=env.fuse(cq.Solid.makeCone(75.,68.,7.,V(0,0,-222.),V(0,0,1)),cyl([0,0,-230],ez,75.,8.))
 env=env.cut(cyl([0,0,-234],ez,63.,221.)).clean()
 for p in BASES:env=env.cut(cyl(p+3.9*ez,ez,1.25,7.80))
 for p in CAP:
  env=env.fuse(cyl(p-12.3*ez,ez,5.2,4.45))
  env=env.cut(cyl(p-11.4*ez,ez,1.25,8.5))
 for p in PIERS:env=env.cut(cyl(p-.1*ez,ez,1.70,5.2))
 for i in range(1,5):
  b=box(P[f'v24_21700_cell_{i}']);c=(b[:3]+b[3:])/2;c[2]=-26.30
  env=env.fuse(cyl(c,ez,9.45,13.5).cut(cyl(c-ez,ez,7.15,15.5)))
 env=env.clean()
 for t in ANGLES:
  env=env.cut(slot(t))
  if finish:
   es=[]
   for e in env.Edges():
    p=vector(-t,np.array(e.Center().toTuple()))
    if p[2]<-199. and p[2]>-215. and abs(abs(p[1])-8.)<.05 and 9<e.Length()<16:es.append(e)
   debug('round',t,len(es))
   if es:env=env.fillet(.85,es)
 assert env.isValid() and len(env.Solids())==1
 return env
def trial58():
 p=before_case(CONFIGS[0]);x=opened_lid(p)
 x[SHELL]=shell58(p)
 root=TMP/'case58';root.mkdir(exist_ok=True)
 b={k:box(v)for k,v in {**p,**x}.items()};rec={}
 for n,s in x.items():
  assert s.isValid() and len(s.Solids())==1
  debug(n,round(s.Volume(),3),len(s.Solids()),len(s.Shells()))
  s.exportBrep(str(root/(n+'.brep')))
 for cfg in CONFIGS:
  q={**before_case(cfg),**x};b={k:box(v)for k,v in q.items()};rec[cfg]={}
  for n,s in x.items():
   hits=sweepcheck(s,{k:v for k,v in q.items()if n!=k},b)
   rec[cfg][n]=dict(体积=s.Volume(),重叠=hits);debug(cfg,n,hits)
  for i,t in enumerate(ANGLES):
   for typ,v,r,z in [('电源',3.,2.7,-211.5),('信号',-3.4,1.5,(-218.0 if i==1 else -210.5))]:
    w=zrot(cyl([48.,v,z],ex,r,38.),t);d=sweepcheck(w,q,b)
    debug(i,typ,d,round(w.distance(x[SHELL]),2))
    rec[cfg][typ+str(i+1)]={'仓口净距':w.distance(x[SHELL]),'轴线直通':d}
 write(P0/'移仓与开槽.json',rec)
if __name__=='__main__':trial58()
