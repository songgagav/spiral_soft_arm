from matchlength import *
from p0check import slim
from itertools import combinations
def obb(c,x,z,w,h,l):
 c=np.array(c);z=unit(np.array(z));x=unit(np.array(x)-z*(np.array(x)@z))
 return cq.Workplane(cq.Plane(origin=V(*c),xDir=V(*x),normal=V(*z))).box(w,h,l).val()
def loom_motor(cfg):
 data=read(TMP/(cfg+'电机路径配长.json'))
 connectors={};wires={}
 big=cfg==CONFIGS[1]
 for i in range(3):
  j=str(i+1);drv=('v30_C620' if big else 'v27_C610')+f'_controller_0{j}_envelope'
  motor='motor_wire_root_0'+j
  fb=('七芯'if big else '四芯')+j;ps='三相插接'+j;fs='反馈插接'+j;fm='电机数据插接'+j
  if big:
   m=data['插合区'+j]
   connectors[ps]=obb(m['位置'],m['宽向'],m['轴向'],*m['尺寸'])
   connectors[fs]=rotated(obb(pt620(i,0,8.175,23.5),mat620(i)[1][0],-ez,11.4,3.66,6.),i)
   connectors[fm]=rotated(obb(O7+23*U7,W7,U7,12.,4.2,4.),i)
   keys=[('电机三相'+j,[motor,ps]),('电调三相'+j,[ps,drv]),(fb,[fm,fs])]
  else:
   connectors[ps]=placed(block(-11.14,-35.29,-3.28,12.30,10.45,5.30),i)
   connectors[fs]=placed(block(3.075,-27.,-.55,6.2,6.11,4.),i)
   keys=[('三相'+j,[motor,ps]),(fb,[motor,fs])]
  for k,ports in keys:
   d=data[k]
   for idx,t in enumerate(d['路径']):
    wires[k+'-'+str(idx+1)]=dict(r=d['引线半径'],p=np.array(t),ports=ports,group=k,ribbon=k==fb)
 return connectors,wires
def CADwire(q):return cq.Wire.makePolygon([V(*v)for v in slim(q)])
def endtrim(q,r,front,back):
 s=arc(q);left=r+.17 if front else 0.;right=s[-1]-r-.17 if back else s[-1]
 if left>=right:return CADwire(q[len(q)//3:len(q)*2//3+1])
 return CADwire(sample(q,np.r_[left,s[(s>left)&(s<right)],right]))
def info_wires(wires):
 return {k:dict(探测半径=q['r'],两端=q.get('ports',[None,None]),中心线=np.round(q['p'],4).tolist(),组=q['group'],排线=q.get('ribbon',False))for k,q in wires.items()}
def check_all(cfg,P,connectors,wires,tag):
 pts={**P,**connectors}
 B={n:box(v)for n,v in pts.items()};bank={};wiredata={};hits={};adj=[];near={}
 seen=set()
 for k,v in connectors.items():
  seen.add(k)
  clashes=sweepcheck(v,{n:s for n,s in pts.items() if n not in seen},B)
  if clashes:debug('plug',k,clashes)
  hits[k]=clashes
  near[k]={n:round(v.distance(s),3) for n,s in pts.items() if n!=k and overlap(B[k],B[n],2.) and v.distance(s)<2}
 for k,d in wires.items():
  r=d['r'];q=d['p'];w=CADwire(q);b=box(w);bank[k]=(w,b,r)
  bad={};gap={};term=d['ports'];intended={}
  for n,s in pts.items():
   if not overlap(b,B[n],r+1.5):continue
   if n in term:
    front=n==term[0];back=n==term[1]
    p=endtrim(q,r,front,back)
    intended[n]=dict(端点距离=round(cq.Vertex.makeVertex(*q[0 if front else -1]).distance(s),4),去端余量=round(p.distance(s)-r,4))
   else:p=w
   t=p.distance(s)-r
   if t<1.5:gap[n]=round(t,4)
   if t<-.001:bad[n]=round(t,4)
  wiredata[k]=dict(长度=round(length(q),3),半径=r,近邻=gap,接头=intended,穿透=bad,两毫米弦最小半径=round(float(circrad(q,2.).min()),3))
  if bad:debug(k,bad)
 for k,u in combinations(wires,2):
  if wires[k]['group']==wires[u]['group'] and wires[k].get('ribbon'):continue
  v,b,r=bank[k];w,c,t=bank[u]
  if not overlap(b,c,r+t+1.5):continue
  # Reject distant pairs first. Chord pitch under 0.5 mm on the source curves.
  test=cKDTree(wires[k]['p']).query(wires[u]['p'])[0].min()
  if test>r+t+2.5 and max(np.max(np.diff(arc(wires[n]['p'])))for n in [k,u])<.8:continue
  gap=v.distance(w)-r-t
  if gap<1.5:adj.append([k,u,round(gap,4)])
  if gap<-.001:debug('cross',k,u,round(gap,4))
 data=dict(插接件重叠=hits,端子近邻=near,线束=wiredata,相邻线对=adj)
 write(P0/(cfg+tag+'实体复核.json'),data)
 write(P0/(cfg+tag+'路径.json'),info_wires(wires))
 cq.exporters.export(cq.Compound.makeCompound([v for v,_,_ in bank.values()]+list(connectors.values())),str(P0/(cfg+tag+'中心线与接头.step')))
 debug(cfg,len(hits),len(wires),'issues',sum(bool(h)for h in hits.values()),sum(bool(h['穿透'])for h in wiredata.values()),sum(y[-1]<-.001 for y in adj))
 return data
if __name__=='__main__':
 for cfg in CONFIGS:
  P=final(cfg);C,W=loom_motor(cfg)
  check_all(cfg,P,C,W,'电机线束')
