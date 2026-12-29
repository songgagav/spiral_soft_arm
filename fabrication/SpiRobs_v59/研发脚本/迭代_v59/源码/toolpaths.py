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
def parse(a):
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
   stats[typ,0]+=1;stats[typ,1]+=d;stats[typ,2]=max(stats[typ,2],d);stats[typ,3]+=ee-e
   b[0]=min(b[0],x,xx);b[1]=min(b[1],y,yy);b[2]=max(b[2],x,xx);b[3]=max(b[3],y,yy);b[4]=max(z,b[4])
   if min(x,xx)<20.25 and min(y,yy)<25.25:
    u=0.;v=1.
    if x<20.25 and xx>20.25:v=min(v,(20.25-x)/(xx-x))
    elif xx<20.25 and x>20.25:u=max(u,(20.25-x)/(xx-x))
    if y<25.25 and yy>25.25:v=min(v,(25.25-y)/(yy-y))
    elif yy<25.25 and y>25.25:u=max(u,(25.25-y)/(yy-y))
    if u<=v:ban+=1
   if min(x,xx,y,yy)<.25 or max(x,xx,y,yy)>255.75 or z>256:side+=1
   if l==1:
    if pt>=120000:raise RuntimeError('first-layer limit')
    first[pt,0]=x;first[pt,1]=y;first[pt,2]=xx;first[pt,3]=yy;first[pt,4]=d;first[pt,5]=typ
    pt+=1
   if typ!=1 and typ!=2:b[5]=min(b[5],z)
  x=xx;y=yy;e=ee
 return l,stats,b,ban,side,first[:pt]
def audit(g,f):
 a=np.fromfile(g,dtype=np.uint8);l,stats,b,ban,side,first=parse(a)
 dt=read(g.with_suffix('.json'));assert dt['code']==0 and dt['plate']==str(f.relative_to(SRC)) and dt['size']==len(a)
 sc=tm.load(f,force='scene');pts=(first[:,:2]+first[:,2:4])*.5
 data=[];dist=[]
 for node in sc.graph.nodes_geometry:
  tr,n=sc.graph[node];m=sc.geometry[n].copy().apply_transform(tr)
  xy=m.center_mass[:2]
  d=np.maximum(0.,np.maximum(m.bounds[0,:2]-pts,pts-m.bounds[1,:2]))
  dist.append(np.linalg.norm(d,axis=1))
  data.append((n,xy))
 ds=np.array(dist)
 contact={}
 for i,(n,xy) in enumerate(data):
  p=first[(np.argmin(ds,axis=0)==i)&(ds[i]<=12.)]
  def margin(p):
   if len(p)<3:return None
   q=np.vstack([p[:,:2],p[:,2:4]])
   try:
    eq=ConvexHull(q).equations;return round(float(-(eq[:,:2]@xy+eq[:,2]).max()),2)
   except:return None
  raw=p[~np.isin(p[:,5],[1,2])]
  contact[n]=dict(首层本体长度=round(raw[:,4].sum(),1),含支撑与裙边长度=round(p[:,4].sum(),1),本体支撑域余量=margin(raw),含辅助首层余量=margin(p))
 r=dict(盘=dt['plate'],层数=l,挤出范围=b[:5].round(3).tolist(),首层模型高度=round(float(b[5]),3),左下区=ban,越界=side,首层线段=len(first),挤出线段=int(sum(stats[:,0])),支撑线段=int(stats[1,0]),最长桥接线段=round(float(stats[3,2]),2),最长悬垂线段=round(float(stats[4,2]),2),耗材米=round(float(sum(stats[:,3])*.001),2),首层=contact)
 debug(dt['idx'],l,ban,side,b[:5].round(2),r['最长桥接线段'],[(n,v['含辅助首层余量']) for n,v in contact.items() if (v['含辅助首层余量'] or 0)<3.0])
 return r
def main():
 res=[]
 for i,f in enumerate(plates):
  g=dest/f'{i}.gcode'
  if g.is_file():
   res.append(audit(g,f));write(LOG/'全盘挤出路径核对.json',res)
 assert len(res)==len(plates)
if __name__=='__main__':main()
