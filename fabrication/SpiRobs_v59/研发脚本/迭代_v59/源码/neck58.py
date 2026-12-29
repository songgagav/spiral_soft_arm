from cordprint import *
from sectionprops58 import LENGTH
def check(i,cfg,folder=dest,save=None):
 j=CONFIGS.index(cfg);n=j+4;L=LENGTH[j]
 key=str(i)+'_'+(cfg if i==28 else '柔性臂段 %02d'%n)
 dx,dy,dz=read(LOG/'腱线逐层试穿.json')[key]['位置']
 q=extrusion(np.fromfile(folder/f'{i}.gcode',np.uint8)).astype(float)
 q=q[(q[:,7]!=1)&(q[:,7]!=2)&(q[:,4]>L-42+dz)&(q[:,4]<=L+dz+.15)]
 h=q[:,4]-dz-q[:,5]*.5
 rows=[]
 for z in np.unique(h):
  p=q[h==z];a=p[:,:2]-[dx,dy];v=p[:,2:4]-p[:,:2]
  d=np.linalg.norm(v,axis=1)
  t=(-np.sum(a*v,axis=1)/np.maximum(1.e-12,d*d)).clip(0.,1.)
  rad=np.linalg.norm(a+t[:,None]*v,axis=1)
  net=rad-p[:,6]*.5
  m=rad<1.
  if not np.any(rad<6.):row=[float(z),None,0.,0,0]
  else:row=[round(float(z),5),round(float(np.min(net)),5),round(float(np.sum(d[m]*(p[m,6]-(1.-np.pi/4.)*p[m,5]))),5),int(m.sum()),round(float(np.min(rad)),5)]
  rows.append(row)
 gaps=[(r[0],r[1])for r in rows if r[1]is None or r[1]>.25]
 print(i,cfg,len(rows),'gapCount',len(gaps),gaps[:4],'min approx',sorted(rows,key=lambda r:r[2])[:3],flush=True)
 if save:
  write(save/(str(i)+cfg+'梢端出料核对.json'),dict(字段=['对应臂高','线道边到轴距离','1mm内料道面积估值','近轴线段','最小线道半径'],空缺=gaps,截面=rows))
 return rows
if __name__=='__main__':
 for i,cfg in zip([27,24],CONFIGS):
  check(i,cfg,save=D/'试切复查')
  check(28,cfg,save=D/'试切复查')
