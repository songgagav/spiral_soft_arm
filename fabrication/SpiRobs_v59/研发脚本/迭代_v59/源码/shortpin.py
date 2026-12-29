from pinprint58 import *
def extra(path=dest):
 out={};i=27;data=extrusion(np.fromfile(path/f'{i}.gcode',np.uint8))
 for m,intervals in [(2,[('舌芯',-5.5,7.3,1.5)]),(3,[('销头侧',8.6,33.05,1.50),('螺母侧',-23.1,-6.7,1.50),('方母导孔',-30.08,-25.9,math.sqrt(8))])]:
  n='柔性臂段 %02d'%m;d=read(LOG/'腱线逐层试穿.json')[str(i)+'_'+n];x,y,dz=d['位置'];a=d['方向']+30
  z0=read(MDIR/CONFIGS[0]/'index.json')['arm_dovetail_lock_02']['bbox'];z=(z0[2]+z0[5])*.5+dz
  q=data[np.abs(data[:,4]-z)<4.].astype(float)
  for j in [0,2]:q[:,j:j+2]=(q[:,j:j+2]-[x,y])@rot(-a)
  for name,lo,hi,r in intervals:
   v=radial(q,lo,hi,0.,z,r)
   out[name]=dict(起止=[lo,hi],检具半径=r,值=v)
   debug(path.name,name,[(k,y['矩形料道余量'],y['圆边料道余量'],y['疑点线段'])for k,y in v.items()])
  if m==3:
   # A 4 mm square nut enters along +X through its counterbore. Any swept edge must clear body and supports.
   for side in [2.,1.9,1.85]:
    idx=(np.abs(q[:,4]-q[:,5]/2-z)<side+q[:,5]/2-1.e-6)&(q[:,[0,2]].min(1)<-23.50)&(q[:,[0,2]].max(1)>-30.08)
    s=q[idx];res={}
    # Clip extrusions to the approach interval, and use their actual line width in XY.
    x1=s[:,0];dx=s[:,2]-x1
    t0=np.where(np.abs(dx)>1e-7,(-30.08-x1)/np.where(dx==0,1.,dx),0.)
    t1=np.where(np.abs(dx)>1e-7,(-23.5-x1)/np.where(dx==0,1.,dx),1.)
    y0=s[:,1];dy=s[:,3]-y0;y1=y0+dy*np.minimum(t0,t1).clip(0,1);y2=y0+dy*np.maximum(t0,t1).clip(0,1)
    g=np.maximum(0.,np.maximum(np.minimum(y1,y2),-np.maximum(y1,y2)))-.5*s[:,6]-side
    for t,mask in [('本体',s[:,7]!=1),('支撑',s[:,7]==1)]:
     ids=np.where(mask)[0]
     if len(ids):
      v=ids[np.argmin(g[ids])]
      res[t]=dict(近似余量=round(float(g[v]),4),入侵处数=int(np.sum(g[ids]<0)),位置=s[v].round(4).tolist())
    debug('方母',side*2,res);out['方母'+str(side*2)]=res
 write(path/'短臂方母和锁销.json',out)
 return out
if __name__=='__main__':
 extra(TMP/'锁孔新方案_27_0')
 extra(TMP/'销孔复切_27_070_000_000')
