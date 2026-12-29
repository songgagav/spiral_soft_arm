from gear import *
from model import sweepcheck,ez,ey,vector
def evaluate(cfg):
 P=current(cfg);out={}
 for delta in [.06,.08,.10,.12]:
  Q=P.copy()
  for i in range(3):
   for prefix in ['fixed_bevel_input_envelope','M3x8_stop_0']:
    k=prefix+'_%02d'%(i+1)
    Q[k]=P[k].translate((0,0,-delta))
  bb={k:box(y)for k,y in Q.items()}
  rec=out[str(delta)]={}
  for i in range(3):
   for prefix in ['fixed_bevel_input_envelope','M3x8_stop_0']:
    k=prefix+'_%02d'%(i+1)
    rec[k]=sweepcheck(Q[k],{n:x for n,x in Q.items() if n!=k},bb)
  debug(cfg,delta,rec)
  write(LOG/(cfg+'主动轮让位试算.json'),out)
def phase():
 a,b=prep(CONFIGS[0],0);u,v=map(convert,[a,b]);result={}
 for dz in [.05,.08,.10,.12]:
  rows=result[str(dz)]=[]
  for ea,eb,dx,phase in [(0,0,0,0),(.02,.02,0,0),(.02,.02,.02,0),(.02,.02,-.02,0),(.02,.02,0,.05),(.02,.02,0,-.05),(.02,.02,.02,.05),(.02,.02,-.02,-.05),(0,0,0,.15),(0,0,0,-.15)]:
   resp=[];zz=-dz+ea
   for j in range(36):
    ang=j*.4
    x=u.rotate((0.,0.,ang)).translate((0.,0.,zz));y=v.rotate((0.,-ang+phase,0.)).translate((dx,eb,0.))
    resp.append((round(ang,2),round((x^y).volume(),8)))
   peak=max(resp,key=lambda v:v[1]);cnt=sum(a[1]>1.e-5 for a in resp)
   rows.append([ea,eb,dx,phase,peak,cnt])
   debug(dz,ea,eb,dx,phase,peak,cnt)
   write(LOG/'主动轮让位相位试算.json',result)
if __name__=='__main__':
 phase()
 for cfg in CONFIGS:evaluate(cfg)
