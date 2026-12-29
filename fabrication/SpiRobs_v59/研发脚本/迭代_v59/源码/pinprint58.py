from windingprint import *
from land import label,modes
def paths(i,f):
 for n,obj in path_map(f).items():
  if i==28:
   if n.startswith('燕尾横孔'):
    x,y,z=obj.bounds.mean(axis=0)
    yield n,'试片',0,(x,y,z),np.array([-4.70,4.70]),True
   continue
  if '柔性臂段' not in n:continue
  m=int(n[-2:])
  d=read(LOG/'腱线逐层试穿.json')[str(i)+'_'+n]
  cfg=d['模型'];dx,dy,dz=d['位置'];a=d['方向']+30
  if m==1:dx,dy=obj.bounds.mean(axis=0)[:2];a=105.
  for idx in modes(cfg):
   if m not in [idx,idx+1]:continue
   z=read(TMP/'armfit'/cfg/'index.json')[label(idx)]['高度']+dz
   if m==idx:yield n,idx,a,(dx,dy,z),np.array([-5.25,7.35]),True
   else:
    t=read(D/'P0复查'/(cfg+'配合圆柱面.json'))['臂销'+str(idx)]['圆柱面'][label(m)]
    for rad,x1,x2,inside,w in t:
     if inside and abs(rad-(1.70 if (i,idx) in [(27,3),(24,4)] else 1.65))<.02:
      yield n,idx,a,(dx,dy,z),np.array([x1+.5,x2-.5]),False
def assess(i,path=dest):
 out={};data=extrusion(np.fromfile(path/f'{i}.gcode',np.uint8))
 for n,idx,a,(x,y,z),iv,island in paths(i,plates[i]):
  key=f'{n}_销{idx}_横段{iv[0]:.1f}'
  q=data[np.abs(data[:,4]-z)<3.5].astype(float)
  for j in [0,2]:q[:,j:j+2]=(q[:,j:j+2]-[x,y])@rot(-a)
  val=radial(q,*iv,0.,z,1.50)
  out[key]=dict(压紧段=island,检查区间=iv.tolist(),成形=val)
  debug(i,key,island,[(k,y['圆边料道余量'],y['疑点线段'])for k,y in val.items()])
 return out
if __name__=='__main__':
 data={}
 for i in [28,26,27,23,24]:
  data[i]=assess(i)
  write(D/'P0复查/锁销横孔试穿.json',data)
