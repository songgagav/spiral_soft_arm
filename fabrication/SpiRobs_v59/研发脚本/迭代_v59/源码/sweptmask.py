from p0grid import *
def mask(cfg,inward=True):
 f=TMP/f'{cfg}_仓体扫掠_{int(inward)}.npy'
 if f.exists():return np.load(f)
 a=np.ones((323,323,238),bool)
 for k in ['v24_central_electronics_canister','v24_4S_cell_carrier','cabinet_tray_M3x10_screws']:
  x,t=mesh(cfg,k);paint(a,x-origin,t)
 g=nd.distance_transform_edt(a).astype('f')
 if inward:g=np.minimum.accumulate(g,axis=2)
 else:g=np.minimum.accumulate(g[:,:,::-1],axis=2)[:,:,::-1]
 np.save(f,g);return g
def avoid(a,cfg,inward):
 np.minimum(a,mask(cfg,inward),out=a)
def keep_driver(a,cfg,rad=5.25):
 top=read(MDIR/cfg/'index.json')['motor_lap_washers']['bbox'][5]
 x,y,z=np.indices((41,28,151))
 for sy in [-96.,96.]:
  axisx=5.;p=np.array([round(axisx-origin[0])-20,round(sy-origin[1])-14,0],int)
  q=np.maximum(0.,np.sqrt((x-20.)**2+(y-14.)**2+np.maximum(z-(top+1.-origin[2]),0.)**2)-rad)
  t=a[p[0]:p[0]+41,p[1]:p[1]+28,:151]
  np.minimum(t,q,out=t)
if __name__=='__main__':
 from transit import *
 cfg=CONFIGS[1];u,l,_,_=banks(cfg)
 for book,inside in [(l,True),(u,False)]:
  a=mask(cfg,inside)
  for n,d in book.items():
   q=d['p'];g=atgrid(a,q)-d['r'];p=q[g.argmin()]
   if g.min()<.80:print(n,round(g.min(),2),p.round(1),np.linalg.norm(p[:2]).round(1))
