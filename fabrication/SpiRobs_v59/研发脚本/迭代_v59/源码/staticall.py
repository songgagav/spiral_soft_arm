from motorface import *
import itertools,time
def run(cfg):
 P=faced(cfg);B={k:box(s) for k,s in P.items()}
 checks=[(a,b) for a,b in itertools.combinations(P,2) if overlap(B[a],B[b],-1e-5)]
 rec=[];debug(cfg,len(checks));start=time.time()
 for j,(k,n) in enumerate(checks):
  try:
   # Use the CAD bodies, not a tessellated approximation. Volumes below 0.0001 mm^3 are tracked as residuals.
   q=P[k].intersect(P[n]);v=q.Volume()
   rec.append([k,n,round(float(v),8),len(q.Solids())])
   if v>.0001:debug('HIT',k,n,v)
  except Exception as exc:
   rec.append([k,n,None,str(exc)[:120]]);debug('ERR',rec[-1])
  if j%50==0:debug(cfg,j,round(time.time()-start,2));write(TMP/(cfg+'static.json'),rec)
 write(LOG/(cfg+'整机几何初筛.json'),rec)
 debug(cfg,'done',len(rec),'bad',sum(x[2]==None or x[2]>.0001 for x in rec))
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
