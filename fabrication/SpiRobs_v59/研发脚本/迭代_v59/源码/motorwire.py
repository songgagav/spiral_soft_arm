from cablefit import *
from powerrelief import *
from motorface import *
from functools import lru_cache
def pt610(x,y,z):
 return vector(-19.1,[x,y,z])+OC
@lru_cache(None)
def mat620(i):
 cfg=CONFIGS[1]
 Q={f'v30_C620_controller_{i+1:02d}_envelope':load(cfg,[f'v30_C620_controller_{i+1:02d}_envelope'])[f'v30_C620_controller_{i+1:02d}_envelope']}
 base=root620(Q,i,0,0,0);rot=np.array([root620(Q,i,*x)-base for x in [ex,ey,ez]])
 # The installed controller is in the frame of the former bounding box.
 return turn(-i,base),turn(-i,rot)
def pt620(i,x,y,z):
 t,m=mat620(i)
 return np.array([x,y,z])@m+t
def motorpt(x,y,z):
 return OR+vector(70,np.array([x,y,z])-OR)
N610=vector(-19.1,ex);D610=vector(-19.1,ey);UM=vector(70,-ex)
U7=unit(np.array([.3939,-.91914,0.]));W7=np.cross(ez,U7);O7=OR-107.975*ez
def atgrid(a,q):return interp_grad(a,q-origin)[0]
def errdist(a,paths,r,jump=0,back=0):
 return min(np.min(atgrid(a,q[(arc(q)>jump)&(arc(q)<length(q)-back)])-r) for q in paths)
def choose(q,d0,d1,offsets,a,r,ignore=(3.5,1),twin=False):
 options=[]
 for f in [0,1,-1]:
  w=ribbon(q,d0,d1,f)
  paths=[q+w*t for t in offsets];score=errdist(a,paths,r,*ignore)
  lens=np.array([length(x) for x in paths]);rad=[circrad(x).min() for x in paths]
  score2=min(score,.65)-.28*np.std(lens)+.11*min(min(rad),10.)
  if twin:score2+=float(np.mean(w[:,2]))*.35
  options.append((score2,f,paths,dict(G=round(score,2),L=lens.round(2).tolist(),R=np.round(rad,2).tolist())))
 best=max(options,key=lambda y:y[0])
 return best[2],dict(**best[3],way=best[1])
def probe610(a,i):
 m=motorpt(76,-29.8769,-82.25);end=pt610(-4.99,-35.29,-.63)
 seed=turn(i,[m,[92,-81,-82],[66,-94,-82],[46,-80,-82],[50,-60,-82],[74,-37,-88],end])
 q,meta,_=smooth(a,seed,135.5,4.45,17.,turn(i,UM),turn(i,D610),h=9.,start=7.,end=5.)
 paths,w=choose(q,turn(i,vector(70,ey)),turn(i,N610),[-3.5,0,3.5],a,.90,(3.,2.),True)
 debug('M2006',i,meta,w)
 for y in paths:reserve(a,y,.90)
 z=motorpt(76,-28.55,-84.89);end=pt610(6.175,-27.,1.445)
 seed=turn(i,[z,[90,-80,-90],[59,-93,-96],[49,-82,-98],[59,-58,-99],[84,-31,-95],end])
 h,details,_=smooth(a,seed,133.,lambda s:np.interp(s,[0,10,111,127,133],[.64,2.45,2.45,1.65,1.25]),11.,turn(i,UM),turn(i,D610),h=8.5,start=3.,end=2.,extra=.82)
 flat,info=choose(h,turn(i,vector(70,ey)),turn(i,N610),[-1.65,-.55,.55,1.65],a,.60,(2.,1.))
 debug('4-pin',i,details,info)
 return [('三相',paths,.90,meta,w),('四芯',flat,.60,details,info)]
def probe620(a,i):
 m=motorpt(76,-26.14685,-107.85);end=pt620(i,0,3.4,31.70)
 # Motor tail in OEM STEP ends loose. Plug envelope occupies a 19 mm straight section.
 L=78.6+19.+27.95
 u=unit(motorpt(60,-24.8,-107.85)-m)
 seed=turn(i,[m,[86,-75,-109],[68,-77,-110],[58,-61,-113],[64,-36,-117],[77,-14,-121],[93,1,-124],end])
 rad=lambda s:np.interp(s,[0,7,68,78.,97.,109,L-7,L],[4.6,5.45,5.45,7.05,7.05,5.45,5.45,3.5])
 q,meta,_=smooth(a,seed,L,rad,10.,turn(i,u),ez,h=7.,start=8.,end=9.,stiff=[(79.,97.)],extra=.65,maxiter=450)
 d=turn(i,mat620(i)[1][0])
 paths,w=choose(q,turn(i,vector(70,ey)),d,[-4.,0,4.],a,1.25,(3.,3.))
 debug('M3508',i,meta,w)
 for y in paths:reserve(a,y,1.25)
 reserve(a,q[(arc(q)>78.)&(arc(q)<97.)],6.85)
 from sweptmask import avoid
 b=a.copy();avoid(b,CONFIGS[1],False)
 z=O7+25.*U7;end=pt620(i,0,8.175,26.5)
 seed=turn(i,[z,[121,-58,-101],[102,-74,-96],[72,-68,-97],[63,-57,-101],[76,-31,-109],[81,-5,-113],[86,2,-110],end])
 h,details,_=smooth(b,seed,165.,3.75,8.,turn(i,U7),ez,h=7.,start=4.,end=4.,extra=.82,maxiter=420)
 flat,info=choose(h,turn(i,W7),d,[-3.15,-2.10,-1.05,0,1.05,2.10,3.15],b,.51,(1.,1.))
 debug('7-pin',i,details,info)
 return [('三相',paths,1.25,meta,w),('七芯',flat,.51,details,info)]
def motorstudy(cfg,N=1):
 a=field(cfg);big=cfg==CONFIGS[1];results={}
 for i in range(N):
  if big:debug('root',i,pt620(i,0,6.7,-33.3))
  segs=(probe620 if big else probe610)(a,i)
  for k,paths,r,d,w in segs:
   results[k+str(i+1)]=dict(引线半径=r,中心=d,分支=w,路径=[v.round(5).tolist()for v in paths])
   for x in paths:reserve(a,x,r)
 write(TMP/(cfg+'电机路径初步.json'),results)
if __name__=='__main__':
 for cfg in CONFIGS:motorstudy(cfg,int(sys.argv[1])if len(sys.argv)>1 else 1)
