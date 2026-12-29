from holewall58 import *
from entry import mesh as bodymesh
from scipy.spatial import cKDTree
T=TMP/'横孔一体补强';T.mkdir(exist_ok=True)
def add(cfg,a=2.72,clear=1.70):
 i=27 if cfg==CONFIGS[0]else 24;idx=3 if i==27 else 4
 q=final(cfg);m=label(idx+1);j=label(idx);pin='arm_dovetail_lock_%02d'%idx
 zz=read(TMP/'armfit'/cfg/'index.json')[j]['高度']
 obj=q[m];z=np.array([0.,0.,zz]);bore=zrot(cyl(z-24*ex,ex,clear,48.),30.)
 spans=[(-14.50,-6.50),(8.40,14.50)]if idx==3 else[(-12.05,-6.5),(8.35,12.05)]
 # Continuous outer wall in the narrow end of each concave ear. No separate collars.
 added=[]
 for u,v in spans:
  lump=cyl(z+u*ex,ex,a,v-u)
  cap=zrot(lump,30.)
  added.append(cap)
 new=obj.fuse(*added).cut(bore).clean()
 assert len(new.Solids())==1 and new.isValid()
 delta=new.Volume(1.e-6)-obj.Volume(1.e-6)
 debug(cfg,delta)
 closest={};pts={};bb=box(new)
 for k,r in q.items():
  if k==m or not overlap(bb,box(r),.8):continue
  c=new.intersect(r).Volume(1.e-6);debug('intersect',k,round(c,6))
  closest[k]=c
 for k in [j]+['continuous_tendon_%02d'%h for h in [1,2,3]]:
  r=q[k]
  pts[k]=[round(cap.distance(r),5)for cap in added]
  debug('dist',k,pts[k])
 for k in [j]:
  r=q[k]
  for d in [0.,.1,.5,1.,2.,4.,6.,8.,10.,12.]:
   h=sum(a.translate((0.,0.,d)).intersect(r).Volume() for a in added)
   if h>.0001:debug('approach',k,d,h)
 assert max(closest.values())<1.e-5
 temp=zrot(new,-30.).translate((0,0,-zz));v,f=temp.tessellate(.012,.085);v=np.array([r.toTuple()for r in v]);f=np.array(f,np.int32)
 data=[]
 for l,r in spans:
  xs=np.arange(l+.08,r-.06,.05)
  g=walls(v,f,xs)-clear
  rec=dict(范围=[l,r],最薄径向余量=round(float(g.min()),5),开口截面=int(np.sum(np.any(g>100.,axis=1))),轴向位置=round(float(xs[np.argmin(g)//360]),4))
  data.append(rec);debug(rec)
 new.exportBrep(str(T/(str(i)+'.brep')))
 for k,cap in enumerate(added):cap.exportBrep(str(T/(str(i)+'_r'+str(k)+'.brep')))
 write(T/(str(i)+'.json'),dict(孔半径=clear,外弧半径=a,体积增量=delta,装配交叠=closest,到邻件最小距离=pts,周向余量=data,高度=zz))
if __name__=='__main__':
 for c in CONFIGS:add(c)
