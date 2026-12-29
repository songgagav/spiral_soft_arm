from servicewire import *
from cantrial import lane
SEED=[
[[117,-10,-87],[118,5,-100],[117,8,-121],[108,22,-146],[91,61,-159],[75,71,-178],[78,49,-194],[88,6,-187],[95,-32,-165],[103,-28,-136],[104,-6,-135]],
[[117,-9,-84],[115,10,-68],[103,17,-43],[86,6,-32],[80,-15,-37],[79,-28,-59],[89,-9,-70],[92,21,-72],[98,38,-82],[111,29,-100],[118,24,-119],[111,10,-142]],
[[117,-10,-87],[118,5,-100],[117,8,-121],[109,36,-138],[88,68,-156],[67,83,-177],[51,77,-181],[51,66,-154],[78,61,-137],[89,28,-139]],
[[117,-10,-87],[118,5,-100],[117,8,-121],[121,-22,-141],[83,-73,-153],[59,-82,-175],[48,-71,-188],[67,-60,-154],[85,-28,-140],[102,1,-140]],
[[117,-9,-84],[115,10,-72],[101,42,-59],[82,61,-44],[70,54,-48],[68,34,-65],[76,7,-68],[99,6,-81],[115,14,-101],[118,24,-119],[111,10,-142]],
[[118,-8,-92],[118,2,-119],[118,34,-133],[98,51,-150],[72,65,-179],[58,63,-204],[77,50,-215],[98,60,-195],[99,57,-161],[93,39,-136]],
[[117,-11,-90],[119,4,-105],[116,3,-126],[108,-35,-147],[94,-60,-185],[72,-64,-211],[60,-48,-201],[59,-48,-164],[73,-40,-133],[89,0,-135]],
[[117,-11,-90],[119,4,-105],[116,3,-126],[114,-46,-140],[96,-80,-147],[70,-100,-156],[55,-91,-169],[59,-72,-152],[82,-36,-132],[89,0,-135]]]
def leader(a,i,k,power=True):
 start=turn(i,pt610(.13,25,.38) if power else pt610(7.745,25,-2.42))
 seed=np.vstack([start,move30(i,SEED[k]),armside(i,power)])
 q,z,_=smooth(a,seed,289.0 if power else 297.8,4. if power else 1.20,14. if power else 10.,turn(i,D610),-ez,h=9.,start=6. if power else 3.,end=6. if power else 3.,extra=.90,maxiter=720,stay=.00065)
 return q,z
def basegrid(cfg):
 a=field(cfg);connectors,data=loom_motor(cfg)
 for v in data.values():reserve(a,v['p'],v['r'])
 for i in range(3):
  placeplugs(a,i);reservegrip(a,i)
 return a
def demo():
 i=0;cfg=CONFIGS[0];a=basegrid(cfg)
 for k in [True,False]:
  p,z=bottom(a,i,k);reserve(a,p,2.7 if k else 1.5)
 lane(a)
 cands={}
 for k in range(len(SEED)):
  q,z=leader(a,i,k)
  gs=interp_grad(a,q-origin)[0][22:-24].min()-4
  debug('p',k,float(z['minR']),round(gs,2),round(selfgap(q,4.),2),np.round(normrows(q[:,:2]).max(),1))
  if gs>.15 and z['minR']>10.5 and selfgap(q,4.)>0:cands[k]=q
 for k,p in cands.items():
  b=a.copy();reserve(b,p,4.)
  for y in [1,2,3,4,5,6,7]:
   q,z=leader(b,0,y,False);gs=interp_grad(b,q-origin)[0][12:-12].min()-1.2
   debug('c',k,y,float(z['minR']),round(gs,2),round(selfgap(q,1.2),2))
if __name__=='__main__':demo()
