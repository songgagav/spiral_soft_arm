from fullwire import *
from order import build
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.gp import gp_Vec
def wiresweep(q,move):
 q=slim(q)
 shapes=[]
 for a,b in zip(q,q[1:]):
  if np.linalg.norm(np.cross(b-a,move))<1e-6:
   v=np.array([a,b,a+move,b+move]);t=v@move
   obj=cq.Edge.makeLine(V(*v[t.argmin()]),V(*v[t.argmax()]))
  else:
   obj=cq.Shape.cast(BRepPrimAPI_MakePrism(cq.Edge.makeLine(V(*a),V(*b)).wrapped,gp_Vec(*move)).Shape())
  shapes.append(obj)
 return cq.Compound.makeCompound(shapes)
def boxsweep(shape,move):
 # Project a box into the plane perpendicular to travel, then extend its footprint for the full stroke.
 from scipy.spatial import ConvexHull
 u=unit(move);x=ez if abs(u[2])<.5 else ex
 y=np.cross(u,x);x=np.cross(y,u)
 p=np.array([v.toTuple()for v in shape.Vertices()]);xy=np.column_stack((p@x,p@y))
 lo=(p@u).min();hi=(p@u).max()+np.linalg.norm(move)
 h=xy[ConvexHull(xy).vertices]
 return cq.Workplane(cq.Plane(origin=V(*(u*lo)),xDir=V(*x),normal=V(*u))).polyline(h.tolist()).close().extrude(float(hi-lo)).val()
def banks(cfg):
 C,W=combine(cfg);pl,wl=full_outer(cfg)
 upper={k:v for k,v in wl.items()if not k.startswith(('母线','CAN主控'))}
 lower={k:v for k,v in W.items()if k not in upper and not k.startswith(('电池支路','采样支路'))}
 cp={};cl={}
 for k,v in pl.items():
  if '中接'in k:
   i=int(k[-1])-1;power=k.startswith('电源')
   c,d=coupling(i,power);u=face(i,power)
   for sign,to in [(1,cp),(-1,cl)]:
    to[k+('上'if sign==1 else '下')]=obb(c+sign*ez*d[2]*.25,u,ez,d[0],d[1],d[2]*.5)
  else:cp[k]=v
 return upper,lower,cp,cl
def calc(Q,still,moving,wi,ci,ws=None,cs=None):
 obstacles={**{k:Q[k] for k in still},**(cs or {})}
 extra={n:(CADwire(t['p']),t['r'])for n,t in (ws or {}).items()}
 bs={n:box(s)for n,s in obstacles.items()}
 be={n:box(w)for n,(w,r)in extra.items()}
 out={};minr=100.;cnt=0
 for k,d in {**wi,**ci}.items():
  issues={};near={};along={}
  if k in wi:
   shape=wiresweep(d['p'],moving);r=d['r']
  else:
   shape=boxsweep(d,moving);r=0.
  b=box(shape)
  for n,s in obstacles.items():
   if not overlap(b,bs[n],r+2.):continue
   cnt+=1
   gap=shape.distance(s)-r
   if gap<2.:near[n]=round(gap,4)
   if gap<-.001:issues[n]=round(gap,4)
   if r==0. and gap<.00001:
    vol=shape.intersect(s).Volume()
    if vol>1e-4:issues[n]='重合体积 %.5f'%vol
  for n,(s,t)in extra.items():
   if not overlap(b,be[n],r+t+2.):continue
   cnt+=1
   gap=shape.distance(s)-r-t
   if gap<2.:near[n]=round(gap,4)
   if gap<-.001:issues[n]=round(gap,4)
  out[k]=dict(近邻=near,疑点=issues)
  if issues:debug('HIT',k,issues)
  if near:minr=min(minr,min(near.values()))
 debug('probes',len(out),'pairs',cnt,'min',minr,'hits',sum(bool(r['疑点'])for r in out.values()))
 return dict(行程=moving.tolist(),探针=out,候选对=cnt)
def run(cfg):
 Q=final(cfg);seq={r['code']:r for r in build(cfg)}
 upper,lower,cp,cl=banks(cfg)
 def one(k):return re.search('[1-3]',k.replace('C610','').replace('C620',''))[0]=='1'
 def grp(w,right):return {k:v for k,v in w.items()if one(v['group'] if isinstance(v,dict)else k)==right}
 out={}
 def test(stage,*args):
  debug(cfg,stage);out[stage]=calc(Q,*args)
  write(P0/(cfg+'装入与抽出连续扫掠.json'),out)
 test('D09',seq['D09']['prev'],300.*ex,grp(upper,True),grp(cp,True),grp(upper,False),grp(cp,False))
 test('D12',seq['D12']['prev'],-240.*ez,upper,cp)
 test('E06',seq['E06']['now'],310.*ez,upper,cp)
 test('F13下半随盖',seq['F13']['prev'],-285.*ez,lower,cl,upper,cp)
 test('F13上半固定',seq['F13']['now'],285.*ez,upper,cp)
 for code in ['D10','D11','D13','D14','E07','F14']+[f'J{j:02d}'for j in range(1,14)]:
  row=seq[code];w,c=(upper,cp) if code[0]in'DE'else ({**upper,**lower},{**cp,**cl})
  for i,d in enumerate(set(tuple(v)for v in row['axes'].values())):
   keys=[k for k in row['now']if tuple(row['axes'][k])==d]
   ofs=np.array(d)*165.
   keysbox=[box(Q[n])for n in keys]
   def relevant(b,r):return any(overlap(np.r_[np.minimum(b[:3],b[:3]+ofs),np.maximum(b[3:],b[3:]+ofs)],t,r+2.) for t in keysbox)
   subw={k:v for k,v in w.items() if relevant(np.r_[v['p'].min(0),v['p'].max(0)],v['r'])}
   subc={k:v for k,v in c.items() if relevant(box(v),0.)}
   test(code+f'_{i+1}',keys,ofs,subw,subc)
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
