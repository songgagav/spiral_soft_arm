from cordprint import *
from sectionprops58 import LENGTH
def sample(i,cfg,folder,directory):
 ix=CONFIGS.index(cfg);L=LENGTH[ix]
 key=str(i)+'_'+(cfg if i==28 else '柔性臂段 %02d'%(ix+4))
 dx,dy,dz=read(directory/'验证/腱线逐层试穿.json')[key]['位置']
 q=extrusion(np.fromfile(folder/f'{i}.gcode',np.uint8)).astype(float)
 q=q[(q[:,7]!=1)&(q[:,7]!=2)&(q[:,4]>=L-44.6+dz)&(q[:,4]<=L-1.+dz)&(np.hypot(q[:,0]-dx,q[:,1]-dy)<6.)]
 planes=np.unique(np.round(q[:,4],3))
 gaps=np.diff(planes)
 missing=[]
 for idx in np.flatnonzero(gaps>.205):
  missing.extend(np.arange(planes[idx]+.2,planes[idx+1]-.01,.20).round(4).tolist())
 counts=[];rows=[]
 for z in planes:
  p=q[abs(q[:,4]-z)<.002];a=p[:,:2]-[dx,dy];v=p[:,2:4]-p[:,:2]
  d=np.linalg.norm(v,axis=1);t=(-np.sum(a*v,axis=1)/np.maximum(1.e-12,d*d)).clip(0.,1.)
  rad=np.linalg.norm(a+t[:,None]*v,axis=1);net=rad-p[:,6]*.5
  m=rad<1.;diam=float(np.max(np.hypot(a[:,0],a[:,1])+p[:,6]*.5)*2.)
  counts.append(len(p))
  rows.append([round(z-dz-.1,5),len(p),round(float(np.min(net)),5),int(m.sum()),round(diam,5)])
 rec=dict(最细处核对='逐层按物体中心 6 mm 内的本体挤出线段起点计数，剔除支撑和裙边。不推定实际层间结合。',盘=plates[i].name,本体高度层数=len(planes),最大层间距=round(float(max(gaps)),5),缺层=[round(x-dz-.1,5)for x in missing],最少本体线段=min(counts),截面最小包络直径=min(x[-1]for x in rows),字段=['臂高','本体线段','轴线边距','近轴线段','外包络直径'],逐层=rows)
 debug(cfg,i,directory.name,rec['最大层间距'],rec['缺层'],min(counts),rec['截面最小包络直径'])
 return rec
if __name__=='__main__':
 result={}
 for cfg,i in zip(CONFIGS,[27,24]):
  for j in [i,28]:
   prev=R/'迭代_v58'
   r0=sample(j,cfg,prev/'临时/slicedG',prev)
   r1=sample(j,cfg,dest,D)
   result[cfg+'_'+str(j)]=dict(旧=r0,新=r1)
   assert not r1['缺层'] and r1['最大层间距']<=.201 and r1['本体高度层数']>=216
 write(D/'P0复查/梢段与试片逐层出料.json',result)
