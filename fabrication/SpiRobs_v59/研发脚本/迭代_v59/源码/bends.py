from servicefinal import *
from sweptmask import avoid,keep_driver
def gripgap(q,r,i,power):
 a=100.;table={}
 for strong in [True,False]:
  for sign in [1,-1]:
   for dz in [-8.,-14.] if strong else [-8.]:
    k,l=gripline(i,strong,sign,dz,6.7);n=l-k
    t=((q-k)@n)/(n@n)
    side=np.linalg.norm(q-k-t[:,None]*n,axis=1)-6.7
    ax=np.maximum(-t,t-1)*np.linalg.norm(n)
    g=(np.hypot(np.maximum(side,0.),np.maximum(ax,0.))+np.minimum(np.maximum(side,ax),0.)).min()-r
    a=min(a,g);table[(strong,sign,dz)]=round(float(g),2)
 return a,min(table,key=table.get)
def flex(a,i,power,off,R,h,style):
 c=lidside(i,power);u=vector(ANGLES[i],ex)
 local=[52.,3.,-211.5] if power else [52.,-3.4,(-218.0 if i==1 else -210.5)]
 start=vector(ANGLES[i],local)
 seed=[start,vector(ANGLES[i],[75.,local[1],local[2]]),c-ez*(14.+style),c]
 L=np.linalg.norm(seed[0]-c)+off
 r=2.7 if power else 1.5
 q,z,_=smooth(a,seed,L,r,R,u,ez,h=h,end=5.,extra=.85,guide=[(15.,start+15*u,.72),(20.,start+20*u,.65)],dx=.88,maxiter=425)
 return q,z
def trials(cfg):
 a=basegrid(cfg);avoid(a,cfg,True);best={}
 for i in range(3):
  for power in [True,False]:
   r=2.7 if power else 1.5;t=('母线'if power else 'CAN主控')+str(i+1);cand=[]
   for off in ([6.,8.,10.,12.] if power else [7.,9.,11.,14.,16.,19.,23.]):
    for h in [5.,7.]:
     for style in [0.,7.]:
      q,z=flex(a,i,power,off,12. if power else 9.,h,style)
      g,b=gripgap(q,r,i,power);wall=round(float(atgrid(a,q[arc(q)<length(q)-6.]).min()-r),3)
      rc=z['minR'];score=10.*min(.65,wall)+6.*min(.6,g)+min(rc,14.)*.4
      if selfgap(q,r)<0:score-=10
      cand.append((score,off,h,style,q,z,g,b,wall))
      if min(wall,g)>.55 and rc>10.5:break
   for _,o,h,y,q,z,g,b,w in sorted(cand,key=lambda u:-u[0])[:3]:
    debug(t,o,h,y,z['minR'],w,round(g,2),b)
   _,o,h,y,q,z,g,b,w=max(cand,key=lambda u:u[0])
   best[t]=dict(r=r,q=q.round(5).tolist(),meta=z,参数=[o,h,y])
   reserve(a,q,r)
 write(TMP/'下插头优选.json',best)
if __name__=='__main__':trials(CONFIGS[0])
