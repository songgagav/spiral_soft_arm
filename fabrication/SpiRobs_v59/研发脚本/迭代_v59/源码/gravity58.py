from transit import *
from entry import mesh,grid
from scipy.ndimage import distance_transform_edt as edt
from scipy.spatial import ConvexHull
def proxy(name,row):
 if '打印件' in row['文件']:return [.30,1.25]
 if 'CNC' in row['文件']:return [1.1,8.0]
 if 'removable_motor'in name:return [1.0,5.]
 if 'screw'in name or 'nut'in name:return [3.,8.]
 return [.4,4.]
def gravity(pts,names,meta):
 vv=np.array([meta[k]for k in names]);L,R=vv[:,3],vv[:,4]
 mid=.5*(L+R)
 x=(mid@vv[:,:3])/mid.sum()
 hull=ConvexHull(np.array(pts)[:,:2])
 # Exact worst mass assignment over independent bounds against each edge in the support polygon.
 worst=[];t=[]
 for a,b,c in hull.equations:
  margins=-(vv[:,0]*a+vv[:,1]*b+c);midgap=margins@mid/mid.sum()
  low=margins.min();high=margins.max()
  for _ in range(38):
   val=(low+high)*.5
   resid=np.sum((margins-val)*np.where(margins>val,L,R))
   if resid<0:high=val
   else:low=val
  worst.append(float(low));t.append(float(midgap))
 return dict(中值重心=x.round(2).tolist(),中值投影边距=round(min(t),3),宽区间最小边距=round(min(worst),3))
def tools(cfg,steps):
 out=[]
 for j,item in enumerate(read(LOG/(cfg+'逐钉工具空间.json'))):
  if item['步骤']not in steps:continue
  v=unit(np.array(item['工具向外']));p=np.array(item['起点'])
  l=item['可选杆长']or item['杆长']
  out.extend([(item['步骤']+str(j)+'握',p+l*v,p+(l+88)*v,22.),(item['步骤']+str(j)+'杆',p,p+l*v,.5*item['批杆直径'])])
 return out
def clearance(pt,r,t):
 lo=pt.copy();lo[2]=-540.
 a=pt-lo;b=t[2]-t[1];w=lo-t[1]
 # Closest points between the finite central axes of a support and driver.
 det=(a@a)*(b@b)-(a@b)**2
 s=np.clip(((a@b)*(b@w)-(a@w)*(b@b))/max(1.e-10,det),0,1)
 for _ in range(4):
  u=np.clip(((w+s*a)@b)/(b@b),0,1)
  s=np.clip(((-w+u*b)@a)/(a@a),0,1)
 return round(float(np.linalg.norm(w+s*a-u*b)-r-t[3]),3)
def contact(cfg):
 Q=final(cfg);boxs={n:box(y) for n,y in Q.items()};rows=build(cfg);idx={r['code']:r for r in rows}
 C,W=combine(cfg);up,lo,cu,cl=banks(cfg)
 ledger=read(LOG/'逐件物料映射.json')[cfg]
 meta={}
 for k,y in Q.items():
  d=proxy(k,ledger[k]);v=y.Volume()/1000.
  meta[k]=[*y.Center().toTuple(),v*d[0],v*d[1]]
 out=dict(说明='按每组实体的体积与形心计算，密度上下界为敏感性输入。只考虑静止竖直重力。未计入操作外力或柔臂失稳。',中心及质量区间=meta)
 pads=[]
 for i in [1,2,3]:
  k='frame_sector_%d_lower'%i;y=Q[k]
  feet=[np.array(f.Center().toTuple()) for f in y.Faces()if f.geomType()=='PLANE'and abs(f.normalAt().z)>.99 and abs(f.Center().z-boxs[k][2])<.02 and f.Area()>25.]
  assert len(feet)==4
  pads.extend(feet)
  debug(cfg,k,gravity(feet,[k],meta))
 support=out['外架']={}
 out['外架托点']=[q.round(4).tolist()for q in pads]
 dlist=tools(cfg,[row['code']for row in rows if row['bench']=='主机'])
 pairs=[]
 for j,pt in enumerate(pads):
  rod=cyl(pt-.005*ez,-ez,3.,310.)
  hit=sweepcheck(rod,Q,boxs)
  neck=cyl(pt,ez,3.,.1)
  cover=neck.intersect(Q[f'frame_sector_{j//4+1}_lower']).Volume()/(np.pi*.9)
  clrt=min((clearance(pt,3.,t),t[0])for t in dlist)
  pairs.append(dict(支点=j+1,覆盖率=round(cover,4),工具最近=clrt,重叠=hit))
 out['外架托点检查']=pairs
 debug(cfg,'外架',len(pads),min(x['覆盖率']for x in pairs),min(x['工具最近']for x in pairs),[v['重叠']for v in pairs if v['重叠']])
 for row in rows:
  if row['bench']=='主机':
   support[row['code']]=gravity(pads,row['prev']+row['now'],meta)
 debug(cfg,min(o['宽区间最小边距']for o in support.values()))
 write(P0/(cfg+'竖直托持.json'),out)
 def select(code,names,z,num,center,rr,mind,maxd,actions,grip=0):
  u=idx[code];ts=tools(cfg,actions);g=np.zeros((1200,1200),bool)
  for name in names:
   v,f=mesh(cfg,name)
   p=v.copy();p[:,:2]=p[:,:2]*4+600;h=grid(p,f,1200,1200,-1.)
   g|=np.abs(h+z)<.02
  gap=edt(g)/4.;pos=np.concatenate([np.array([p[:2]]) for p in pads])
  cls=[];inner=np.array(center);start=30. if num==3 else 0.
  for angle in range(0,360//num,3):
   for rho in np.arange(mind,maxd+.1,2.):
    xy=[inner+rho*np.array([np.cos(np.deg2rad(angle+i*360/num)),np.sin(np.deg2rad(angle+i*360/num))]) for i in range(num)]
    pts=[np.r_[p,z]for p in xy]
    amin=min(gap[tuple((np.rint(q[::-1]*4)+600).astype(int))]for q in xy)
    if amin<rr+.18:continue
    if min(np.linalg.norm(pos-q,axis=1).min()for q in xy)<rr+4:continue
    # For the lift, tool access is required while it still supports the work.
    tf=min([clearance(q,rr,t)for q in pts for t in ts] or [100.])
    if tf<.5:continue
    cg=gravity(pts,u['now'],meta)['宽区间最小边距']
    score=min(amin-rr,4.)+min(tf,10.)*.16+rho*.03+min(cg,8.)*.75
    cls.append((score,angle,rho,pts,tf))
  debug(cfg,code,'候选',len(cls))
  trials=0
  for score,ang,rho,pts,tf in sorted(cls,reverse=True,key=lambda r:r[0]):
   if trials>150:break
   trials+=1;contacts=[];coll={}
   for x in pts:
    p=cyl(x-.01*ez,-ez,rr,z+539.9)
    ov=sweepcheck(p,{k:Q[k]for k in u['prev']+u['now']},boxs)
    if ov:coll.update(ov);break
    h=cyl(x,ez,rr,.1)
    ratio=sum(h.intersect(Q[k]).Volume()for k in names if overlap(box(h),boxs[k]))/(np.pi*rr*rr*.10)
    if ratio<.96:coll['接触过小']=ratio;break
    contacts.append(round(ratio,5))
    if code in ['D12','E06','F13']:
     pl,wi=(C,W)if code=='F13'else (cu,up)
     b=box(p)
     for k,v in pl.items():
      if overlap(b,box(v),.3)and p.distance(v)<.30:coll[k]=True
     for k,v in wi.items():
      q=v['p'];a=v['r']
      if overlap(b,np.r_[q.min(0),q.max(0)],a+.3)and p.distance(CADwire(q))<a+.3:coll[k]=True
     if coll:break
   if coll:continue
   dat=gravity(pts,u['now'],meta)
   dat.update(底托直径=2*rr,托点=[p.round(3).tolist() for p in pts],接触比例=contacts,批杆和手柄余量=tf,工具检查=actions,角度=int(ang),半径=float(rho))
   out[code]=dat;debug(cfg,code,dat)
   write(P0/(cfg+'竖直托持.json'),out);return
  debug(cfg,'NO SUPPORT',code,trials)
 for d in (5.,4.,3.5):
  select('D12',['motor_plate_split_1','motor_plate_split_2'],boxs['motor_plate_split_2'][2],4,[0,0],d,82.,108.,['D11','D13'])
  if out.get('D12',{}).get('宽区间最小边距',-1.)>0:break
 select('E04',['v24_4S_cell_carrier'],-100.,4,[-18.5,0.],3.,9.,23.,['E05'])
 select('E06',['v24_central_electronics_canister'],-230.,3,[0,0],2.5,62.,71.,['E07'])
 select('F13',['v25_bottom_lid_with_M28_recess'],-240.,4,[0,0],5.,46.,63.,['F14'])
 select('A11',['fixed_root_receiver_revised'],-8.,3,[0,0],4.5,24.,72.,['A12'])
if __name__=='__main__':
 for cfg in CONFIGS:contact(cfg)
