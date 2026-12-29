from innertest import *
# Local crop with endpoints in actual CAD coordinates. Cells and can stay fixed. The remaining electrical carrier follows the lid.
OFFSET=np.array([-87.,-159.,28.])
def isfixed(n):
 return n in [TRAY,SHELL,'cabinet_tray_M3x10_screws']or n.startswith('v24_21700')
BMS='v24_bms_envelope'
def socket(which,drop=0.,pull=0.):
 if which=='电池支路':c=[-15.,46.5,-207.];dim=[12.,7.,14.]
 else:c=[10.5,45.5,-207.5];dim=[15.,7.,13.]
 return np.array(c)+ez*(pull-drop),dim
def sockets(drop=0.,pull=0.):
 return {k+'插口':obb(c,ex,ez,*d)for k in ['电池支路','采样支路']for c,d in [socket(k,drop,pull)]}
def datafields(cfg):
 path=TMP/'packmotion_grid262.npz'
 if path.exists():
  with np.load(path)as t:return t['station'],t['lid']
 grids=[np.ones((148,93,262),bool) for _ in range(2)]
 for n,d in read(MDIR/cfg/'index.json').items():
  b=d['bbox']
  if b[4]<12 or b[2]>-22. or not (isfixed(n) or n.startswith(('v24_','v25_','v27_STM','M12','m28','pad_','cabinet_lid'))):continue
  x,f=mesh(cfg,n)
  grid=grids[0] if isfixed(n)else grids[1]
  paint(grid,x+OFFSET-origin,f)
  if n.endswith('_envelope'):
   lo=np.maximum(0,np.ceil(np.array(b[:3])+OFFSET-origin).astype(int))
   hi=np.minimum(grid.shape,np.floor(np.array(b[3:])+OFFSET-origin).astype(int)+1)
   grid[tuple(slice(i,j)for i,j in zip(lo,hi))]=False
 distances=[nd.distance_transform_edt(b).astype('f')for b in grids]
 np.savez_compressed(path,station=distances[0],lid=distances[1])
 return distances
def addpack(a,drop,pull):
 for k in ['电池支路','采样支路']:
  c,d=socket(k,drop,pull)
  small=np.array([np.arange(-h/2.+.70,h/2.,.90) for h in d],dtype=object)
  pts=np.array(np.meshgrid(*small)).reshape(3,-1).T.astype(float)
  reserve(a,c+pts+OFFSET,.70)
def posefield(f,m,drop,pull):
 a=f.copy()
 if drop<1:a=np.minimum(f,m)
 else:a[:,:,:-drop]=np.minimum(f[:,:,:-drop],m[:,:,drop:])
 addpack(a,drop,pull)
 return a
def droptrial(cfg=CONFIGS[0],choices=(0,0),step=4,save=True,other=None,tuning=False):
 f,m=datafields(cfg)
 if other:
  m=m.copy()
  for k,y in other.items():
   p=y['p'];s=p[(p[:,1]>8.)&(p[:,2]<-54.)]
   if len(s)>1:reserve(m,s+OFFSET,y['r'])
 states={}
 for j,(drop,pull)in enumerate([(v,0)for v in range(0,53,step)]+[(52,v)for v in [3,6,9,12]]):
  A=posefield(f,m,drop,pull)
  ds={}
  for n,k in enumerate(['电池支路','采样支路']):
   c,d=socket(k,drop,pull);e=c+ez*d[2]/2
   if n==0:
    start=[-28,30.,-48.];r=3.;L=222.;Rmin=14.
    ways=[[[ -27,45,-55],[14,47,-81],[27,47,-113],[8,46,-139],[-22,46.5,-166]],
          [[-29,46,-60],[12,54,-82],[27,50,-110],[-4,51,-152],[-26,48,-167]],
          [[-28,41,-49],[-8,44,-75],[15,48,-96],[8,47,-130],[-30,46,-161]]]
   else:
    start=[-5.,30.,-50.];r=1.6;L=220.;Rmin=10.
    ways=[[[0,56,-62],[-26,52,-84],[-29,50,-123],[-8,55,-164],[11,47,-178]],
          [[6,41,-59],[24,43,-73],[34,38,-110],[30,46,-140],[2,50,-161]],
          [[-2,45,-44],[12,54,-64],[-20,55,-104],[-18,55,-140],[21,53,-179]]]
   anchor=ways[choices[n]]
   seed=np.array([start,*anchor,e],float)
   if j:
    pre=states[previous][k];before=pre['p']
    seed=before+np.linspace(0,1,len(before))[:,None]*(e-before[-1])
   q,z,ctrl=smooth(A,seed+OFFSET,L,r,Rmin,ey,-ez,h=9.,dx=1.35,end=5.,start=2.,extra=.89,maxiter=550,stay=.015 if j else .003)
   q-=OFFSET
   margin=atgrid(A,q[10:-20]+OFFSET).min()-r
   ds[k]=dict(p=q,r=r,z=z,余量=round(margin,3),自交净距=selfgap(q,r))
   reserve(A,q+OFFSET,r)
  previous=f'{drop}_{pull}';states[previous]=ds
  debug(previous,*[(round(float(v['z']['L']),2),float(v['z']['minR']),float(v['余量']),float(v['自交净距']))for v in ds.values()])
 if save:
  write(TMP/'底盖降落线样.json',{key:{n:{**v,'p':v['p'].round(5).tolist()}for n,v in st.items()}for key,st in states.items()})
 return states
if __name__=='__main__':droptrial()
