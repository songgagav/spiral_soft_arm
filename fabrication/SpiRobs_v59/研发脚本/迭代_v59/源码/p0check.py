from p0wire import *
from model import final
import itertools
def slim(p):
 v=p[-1]-p[0];k=np.clip((p-p[0])@v/max(v@v,1e-9),0,1)
 d=np.linalg.norm(p-p[0]-k[:,None]*v,axis=1);i=d.argmax()
 if d[i]<.04:return p[[0,-1]]
 return np.vstack([slim(p[:i+1])[:-1],slim(p[i:])])
def run(cfg):
 Q=final(cfg);bb={n:box(v) for n,v in Q.items()}
 src=read(P0/(cfg+'路径.json'));wires={};report={};contacts=[]
 for k,item in src.items():
  p=slim(np.array(item['points']));r=item['radius'];w=cq.Wire.makePolygon([V(*o)for o in p]);wires[k]=(w,r)
  b=box(w);gaps={}
  for n,s in Q.items():
   if not overlap(b,bb[n],r+1.):continue
   if k.startswith('M28') and n in ('m28_terminal_assumed','v24_ideal_diode_envelope'):continue
   d=w.distance(s)-r
   if d<1.:gaps[n]=round(d,4)
  report[k]=dict(半径=r,长度=round(w.Length(),2),邻近实体=gaps,路径=p.round(5).tolist())
  debug(cfg,k,{n:v for n,v in gaps.items() if v<.0})
 for k,u in itertools.combinations(wires,2):
  w,r=wires[k];s,h=wires[u]
  if not overlap(box(w),box(s),r+h+1):continue
  gap=w.distance(s)-r-h
  if gap<1:contacts.append([k,u,round(gap,4)])
 debug(cfg,'pairs',[x for x in contacts if x[-1]<0])
 write(P0/(cfg+'线束实体距离.json'),dict(路径=report,近邻线对=contacts))
 cq.exporters.export(cq.Compound.makeCompound([w for w,r in wires.values()]),str(P0/(cfg+'线束候选中心线.step')))
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
