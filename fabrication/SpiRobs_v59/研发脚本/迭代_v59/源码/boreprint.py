from cordprint import *
@njit(cache=True)
def nearby(x,t,s,zv,orig_z):
 # Probe 24 radial directions through the actual 3MF at a path sample.
 rays=np.arange(24)*np.pi/12.;cs=np.cos(rays);sn=np.sin(rays)
 result=np.full((len(s),24),1.e3)
 for f in t:
  h0=min(x[f[0],2],x[f[1],2],x[f[2],2])+orig_z;h1=max(x[f[0],2],x[f[1],2],x[f[2],2])+orig_z
  if h0>zv[-1] or h1<zv[0]:continue
  xl=min(x[f[0],0],x[f[1],0],x[f[2],0])-2;xh=max(x[f[0],0],x[f[1],0],x[f[2],0])+2
  yl=min(x[f[0],1],x[f[1],1],x[f[2],1])-2;yh=max(x[f[0],1],x[f[1],1],x[f[2],1])+2
  for j in range(np.searchsorted(zv,h0),np.searchsorted(zv,h1)):
   cx,cy=s[j];z=zv[j]-orig_z
   if not (xl<=cx<=xh and yl<=cy<=yh):continue
   cnt=0;dx=dy=fx=fy=0.
   for k in range(3):
    a=x[f[k]];b=x[f[k-1]]
    if (a[2]>z)==(b[2]>z):continue
    r=(z-a[2])/(b[2]-a[2])
    px=a[0]+r*(b[0]-a[0])-cx;py=a[1]+r*(b[1]-a[1])-cy
    if cnt==0:dx=px;dy=py
    else:fx=px;fy=py
    cnt+=1
   if cnt!=2:continue
   ax=fx-dx;ay=fy-dy
   for m in range(24):
    den=cs[m]*ay-sn[m]*ax
    if abs(den)<1.e-9:continue
    p=(dx*ay-dy*ax)/den;b=(sn[m]*dx-cs[m]*dy)/den
    if p>=0 and 0.<=b<=1.:result[j,m]=min(result[j,m],p)
 return result
def inspect():
 rows=read(LOG/'腱线逐层试穿.json');result={}
 for i in [28,24,27,23,26]:
  pp=path_map(plates[i]);rise=read(LOG/'全盘挤出路径核对.json')[i]['首层模型高度']-.2
  for k,m in pp.items():
   if i==28 and k not in CONFIGS:continue
   label=str(i)+'_'+k;a=rows[label];v,t=m.vertices,m.faces;cfg=a['模型'];dx,dy,z=a['位置']
   datum=result[label]={}
   for j in [1,2,3]:
    tag=str(j)+'支撑';zs=np.array(sorted(a.get(tag,{}).get('负余量高度',[])),float)
    zs=zs[zs>0]
    if len(zs)==0:continue
    centers=curve(cfg,j)[np.rint(zs*100).astype(int)]@rot(a['方向'])+np.array([dx,dy])
    hits=nearby(v,t,centers,zs,rise-z)
    cover=(hits<1.).sum(axis=1);interior=cover>=22;partial=cover>=8
    datum[tag]=dict(与路径重叠层=len(zs),孔内疑点层=int(sum(interior)),孔口疑点层=int(sum(partial&~interior)),开放区层=int(sum(~partial)),孔内高度=zs[interior].tolist(),最大方向数=int(cover.max()))
   debug(label,[(v['孔内疑点层'],v['孔口疑点层'],v['开放区层']) for v in datum.values()])
 write(LOG/'干涉支撑分区.json',result)
if __name__=='__main__':inspect()
