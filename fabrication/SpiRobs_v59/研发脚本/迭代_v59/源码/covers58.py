from cylinderfit import *
from entry import mesh
def covers(cfg):
 P=final(cfg);nom=35. if cfg==CONFIGS[0]else 25.;res={}
 def station(panel,t,xc,axis):
  x=np.array([v.toTuple() for v in panel.tessellate(.012,.045)[0]])
  m=(np.abs(x[:,0]-xc)<3.02)&(np.abs(x[:,2]+232.)<3.01)
  y0=x[m,1].min()+2.70
  matches=[v for v in t if v[3] and abs(v[0]-2.68)<.02]
  assert matches
  radius,ini,end,_,_=matches[0];ini=float(ini);end=float(end)
  root=min(v.Center().y for v in panel.Vertices() if abs(v.Center().x-xc-.60)<.01 and v.Center().y>end and abs(v.Center().z+232.)<2.3)
  L=root-y0
  m&=(x[:,1]<ini+.1)&((x[:,0]-xc)**2+(x[:,2]+232.)**2<2.951**2)
  X=np.abs(x[m,0]-xc);Y=x[m,1];Z=x[m,2]+232
  a=(root-Y)/L;f=np.where(a<1.,a*a*(3-a)/2.,1.+1.5*(a-1))
  trial=[]
  for error in [-.10,0.,.10]:
   curve=[]
   for offset in np.arange(0.,9.01,.025):
    y=Y+offset
    # 0.94 mm lead and the relief on the inner side of the cylindrical throat.
    mouth=np.where(y<ini,np.minimum(3.15,2.68+(ini-y)*.47),np.maximum(2.68,3.20+(y-end-.94)*.5))
    bore=np.where((y>ini-1.)&(y<end+.94),mouth+error,4.)
    inner=np.maximum(0.,X-np.sqrt(np.maximum(0.,bore**2-Z**2)))
    defl=(inner/np.maximum(f,1e-3)).max()
    gap=2*np.min(X-defl*f)
    curve.append([round(float(offset),3),round(float(defl),5),round(float(gap),4)])
   maxd=max(curve,key=lambda q:q[1]);d=maxd[1]
   trial.append(dict(单边半径偏差=error,峰值内收=d,峰值行程=maxd[0],最窄开口=min(t[2]for t in curve),入座残余=curve[0][1],表面应变估算=round(1.5*1.70*d/L**2,6),卸下反向行程=curve[::4]))
  return dict(孔径=2*radius,孔口=[ini,end],悬臂长=round(L,4),钩宽=1.70,敏感性=trial)
 for i in range(6):
  panel=zrot(P[f'fixed_cover_lower_panel_{i+1:02d}'],60.-60*i)
  frames=[zrot(P[f'frame_sector_{j}_lower'],60.-60.*i)for j in [1,2,3]]
  for sign in [-1,1]:
   xc=nom*sign
   facts=[t for q in frames for t in radial_facts(q,[xc,0.,-232.],ey,1.7)if t[1]>0]
   row=station(panel,facts,xc,i)
   res[f'下罩板{i+1}侧{sign}']=row
   debug(cfg,i,sign,row['悬臂长'],[(d['峰值内收'],d['最窄开口'],d['表面应变估算'])for d in row['敏感性']])
 write(D/'P0复查'/(cfg+'下罩板卡持与释放.json'),res)
if __name__=='__main__':
 for cfg in CONFIGS:covers(cfg)
