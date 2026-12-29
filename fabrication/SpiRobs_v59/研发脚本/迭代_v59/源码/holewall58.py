from model import *
from land import label
from numba import njit
from toolpaths import audit
import supportmatrix
from sliceplates import plates
HERE=TMP/'外侧孔试切/0.05'
@njit(cache=True)
def walls(v,faces,xs):
 out=np.full((len(xs),360),1.e3)
 for a,b,c in faces:
  x0,x1,x2=v[a,0],v[b,0],v[c,0]
  if max(x0,x1,x2)<xs[0] or min(x0,x1,x2)>xs[-1]:continue
  for j in range(len(xs)):
   p=xs[j]
   if p<min(x0,x1,x2) or p>max(x0,x1,x2):continue
   rows=np.zeros((3,2));n=0
   for k,t in ((a,b),(b,c),(c,a)):
    u=v[k,0];w=v[t,0]
    if (u<=p<w)or(w<=p<u):
     rows[n,:]=v[k,1:]+(v[t,1:]-v[k,1:])*(p-u)/(w-u);n+=1
   if n!=2:continue
   y,z=rows[0];dy,dz=rows[1]-rows[0]
   for m in range(360):
    phi=m*np.pi/180.
    uy=np.cos(phi);uz=np.sin(phi);det=uy*dz-uz*dy
    if abs(det)<1.e-10:continue
    d=(y*dz-z*dy)/det;t=(y*uz-z*uy)/det
    if d>1.72 and -.0000001<=t<=1.0000001 and out[j,m]>d:out[j,m]=d
 return out
def analyze(cfg,i):
 q=final(cfg);idx=3 if i==27 else 4;part=label(idx+1)
 old=q[part];new=cq.Shape.importBrep(str(HERE/(str(i)+'.brep')))
 z=read(TMP/'armfit'/cfg/'index.json')[label(idx)]['高度']
 cut=zrot(cyl(np.array([-24.,0.,z]),ex,1.7,48.),30.)
 # Restrict the chord to the new end segment. Check adjacent tendons against the drilled surface as well as the solid.
 hit={};bbs={k:box(v)for k,v in q.items()};bb=box(new)
 for k,v in q.items():
  if k==part or not overlap(bb,bbs[k],.01):continue
  loc=round(float(new.intersect(v).Volume(1e-6)),7)
  if loc>.0001:hit[k]=loc
 assert not hit,hit
 cable={k:round(cut.distance(v),5)for k,v in q.items()if k.startswith('continuous_tendon')}
 side=read(D/'P0复查'/(cfg+'配合圆柱面.json'))['臂销'+str(idx)]['圆柱面'][part]
 tracks=[]
 for obj,rad in [(old,1.65),(new,1.70)]:
  x=zrot(obj,-30).translate((0.,0.,-z));vv,ff=x.tessellate(.012,.09);vv=np.array([s.toTuple()for s in vv]);ff=np.array(ff,np.int32)
  for r,a,b,inside,w in side:
   if not inside or abs(r-1.65)>.01:continue
   xs=np.arange(a+.5,b-.5,.10)
   field=walls(vv,ff,xs)-rad
   valid=np.all(field<100,axis=1)
   ii=np.argwhere(valid)[:,0]
   debug(cfg,rad,a,b,len(ii),len(xs))
   assert len(ii)>0
   gap=field[ii];r0,j=np.unravel_index(np.argmin(gap),gap.shape)
   m0=np.arange(len(ii))
   margins={}
   for delta in [.5,1.,1.5]:
    mask=(m0>=round(delta/.10))&(m0<len(ii)-round(delta/.10))
    if mask.any():margins[str(delta)]=[round(float(xs[ii[mask][0]]),3),round(float(xs[ii[mask][-1]]),3),round(float(gap[mask].min()),5)]
   debug('margins',margins)
   tracks.append(dict(闭合区再向内避让与区间最薄=margins,孔径=rad*2,轴向扫描线=len(xs),周向闭合线=len(ii),最薄径向余量=round(float(gap.min()),5),轴向位置=round(float(xs[ii[r0]]),5),周向角度=int(j),最低分位=round(float(np.quantile(gap,.01)),5)))
 g=HERE/(str(i)+'.gcode');c=read(g.with_suffix('.json'));c.update(size=g.stat().st_size,sha=hashlib.sha256(g.read_bytes()).hexdigest());write(g.with_suffix('.json'),c)
 placement=audit(g,plates[i])
 cord=supportmatrix.assess(i,HERE)
 result=dict(基准说明='按非止退段中心沿 X 每 0.1 mm、周向每 1 度采样。两侧孔口各留 0.5 mm，首次出现全闭合的截面受斜出口影响，另列从闭合区向内避让后的数值。几何最短距离不代表拉脱力。',干涉=hit,孔到腱线距离=cable,孔壁采样=tracks,孔内与支撑=cord,复切首层=placement,与制作版比较=read(HERE/(str(i)+'孔.json')))
 debug(cfg,hit,cable,[(u['孔径'],u['最薄径向余量'],u['周向闭合线'])for u in tracks],placement['越界'],placement['左下区'])
 write(D/'试切复查'/(cfg+'末段横孔复查.json'),result)
if __name__=='__main__':
 for c,i in zip(CONFIGS,[27,24]):analyze(c,i)
