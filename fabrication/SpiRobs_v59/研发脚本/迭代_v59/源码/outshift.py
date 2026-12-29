from gear import *
from model import sweepcheck,ez,ey,vector,block
FAMILIES=('fixed_bevel_output_envelope','M3x8_stop_1','output_shaft_inner_sleeve')
def shift(P,delta):
 Q=P.copy()
 for i in range(3):
  k=FAMILIES[2]+'_%02d'%(i+1)
  Q[k]=P[k].cut(rotated(block(96.,-53.875-delta,2.,28.,2.,24.),i)).clean()
  for x in FAMILIES[:2]:
   k=x+'_%02d'%(i+1);Q[k]=P[k].translate(tuple(vector(i*120.,-delta*ey)))
 return Q
def trial(cfg,delta):
 P=current(cfg);Q=shift(P,delta);bb={n:box(s)for n,s in Q.items()}
 rec={};idx=1
 for i in range(3):
  for label in FAMILIES:
   k=label+'_%02d'%(i+1);v=Q[k]
   assert v.isValid()and len(v.Solids())==1
   rec[k]=sweepcheck(v,{n:s for n,s in Q.items()if n!=k},bb)
   if rec[k]:debug('HIT',cfg,k,rec[k])
 write(LOG/(cfg+'从动轮定位试算.json'),rec);debug(cfg,delta,sum(bool(d) for d in rec.values()))
def phase():
 a,b=prep(CONFIGS[0],0);u,v=map(convert,[a,b])
 for shift in [.125,.075]:
  stats=[]
  samples=[(0,0,0,0),(.02,.02,0,0),(.02,.02,.02,0),(.02,.02,-.02,0),(.02,.02,.02,-.05),(.02,.02,-.02,.05),(.02,.02,0,.05),(.02,.02,0,-.05)]
  samples.extend((0,0,0,h*d)for d in [.10,.15,.20,.25,.30]for h in [1,-1])
  for ea,eb,dx,phase in samples:
   resp=[]
   for j in range(36):
    ang=j*.4;aa=u.rotate((0.,0.,ang)).translate((0.,0.,ea));bb=v.rotate((0.,-ang+phase,0.)).translate((dx,eb-shift,0.))
    resp.append((round(ang,2),round((aa^bb).volume(),8)))
   peak=max(resp,key=lambda v:v[1]);cnt=sum(a1[1]>1.e-5 for a1 in resp)
   row=[ea,eb,dx,phase,peak,cnt];stats.append(row);debug(shift,row)
   write(LOG/('从动轮偏差'+str(shift)+'.json'),stats)
if __name__=='__main__':
 for cfg in CONFIGS:trial(cfg,.125)
 phase()
