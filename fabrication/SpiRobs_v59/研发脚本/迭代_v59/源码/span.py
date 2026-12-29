from sliceplates import *
from numba import njit
from scipy.spatial import ConvexHull
import trimesh as tm
@njit(cache=True)
def val(a,k):
 sign=1.
 if a[k]==45:sign=-1.;k+=1
 v=0.;div=1.;dec=False
 while k<a.size:
  m=a[k];k+=1
  if 48<=m<=57:
   v=10.*v+(m-48)
   if dec:div*=10
  elif m==46:dec=True
  else:break
 return sign*v/div,k
@njit(cache=True)
def scan(a,limit):
 # Grid pitch 0.20 mm. Track the two most recent distinct Z values of deposited material.
 ztop=np.zeros((1290,1290),np.int32)
 zprev=ztop.copy()
 worst=np.zeros((3,10));gap=0.;nt=0;x0=0.;y0=0.;nz=0;check=False
 last=-1;last_type=-1;slen=0.;free=0.;wide=0
 j=0;z=0.;x=0.;y=0.;e=0.;l=0;typ=0
 stats=np.zeros((6,4));b=np.array([999.,999.,-999.,-999.,0.,999.]);ban=0;side=0;pt=0
 first=np.zeros((120000,6))
 while j<a.size-15:
  k=j
  while j<a.size and a[j]!=10:j+=1
  r=j;j+=1
  if a[k]==59:
   if a[k+1]==76 and a[k+2]==65 and a[k+3]==89:l+=1
   if a[k+1]==84 and a[k+2]==89 and a[k+3]==80:
    t=a[k+6];typ=0
    if t==83 and a[k+7]==117:typ=1
    if t==83 and a[k+7]==107:typ=2
    if t==66:typ=3
    if t==79:typ=4
    if t==67:typ=5
   continue
  if a[k]!=71:continue
  if a[k+1]==57 and a[k+2]==50:
   if a[k+4]==69:e,_=val(a,k+5)
   continue
  if a[k+1]!=49 or a[k+2]!=32:continue
  xx=x;yy=y;ee=e;k+=3
  while k<r:
   m=a[k];k+=1
   if m==88:xx,k=val(a,k)
   elif m==89:yy,k=val(a,k)
   elif m==69:ee,k=val(a,k)
   elif m==90:z,k=val(a,k)
   elif m==59:break
  if l>=1 and ee>e and (xx!=x or yy!=y):
   d=math.hypot(xx-x,yy-y)
   nz=int(round(z*1000))
   t=1 if typ==3 else 2 if typ==4 else 0
   if nz!=last or t!=last_type:gap=0.
   last=nz;last_type=t
   count=int(d/.15)+1
   if t>0:slen+=d
   for h in range(count):
    px=x+(xx-x)*((h+.5)/count);py=y+(yy-y)*((h+.5)/count)
    ix=round(px*5)+4;iy=round(py*5)+4
    if t>0:
     found=False
     # Within one line width in XY and <=0.46/0.66 mm below the current nozzle.
     for u in range(ix-2,ix+3):
      for v in range(iy-2,iy+3):
       if (u-ix)**2+(v-iy)**2>4:continue
       mark=ztop[u,v]
       if mark==nz:mark=zprev[u,v]
       if nz-mark<=limit:
        found=True
        break
      if found:break
     if found:gap=0.
     else:
      free+=d/count
      if gap==0.:x0=px;y0=py
      gap+=d/count
      if gap>10. and gap-d/count<=10.:wide+=1
      if gap>worst[t,0]:
       worst[t,0]=gap;worst[t,1]=z;worst[t,2]=x0;worst[t,3]=y0;worst[t,4]=px;worst[t,5]=py
    if ztop[ix,iy]!=nz:
     zprev[ix,iy]=ztop[ix,iy];ztop[ix,iy]=nz
  else:
   if x!=xx or y!=yy:gap=0.
  x=xx;y=yy;e=ee
 return worst,slen,free,wide
def check(base,i):
 g=base/f'{i}.gcode'
 raw=np.fromfile(g,dtype=np.uint8)
 limit=660 if b'; thick_bridges = 1' in raw[-18000:].tobytes() else 460
 worst,slen,free,wide=scan(raw,limit)
 return dict(盘=str(plates[i].relative_to(SRC)),采样步长上限=.15,下层高度差上限=limit/1000,桥接最长空段=worst[1,:6].round(3).tolist(),悬垂最长空段=worst[2,:6].round(3).tolist(),桥接及悬垂长度=round(slen,2),下方无落料长度=round(free,2),跨十毫米段数=wide)
if __name__=='__main__':
 for d in (sys.argv[1:] or ['sliced','slicedB']):
  res=[]
  for i,f in enumerate(plates):
   if not (TMP/d/f'{i}.json').exists():continue
   a=check(TMP/d,i);res.append(a);debug(d,i,a['桥接最长空段'][0],a['悬垂最长空段'][0],a['跨十毫米段数'])
   write(TMP/(d+'支持域.json'),res)
