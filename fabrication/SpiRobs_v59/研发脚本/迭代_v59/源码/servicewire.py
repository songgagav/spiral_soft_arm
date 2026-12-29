from case58 import *
def move30(i,t):
 return turn(i,np.asarray(t)@np.array([[.8660254037844386,.5,0],[-.5,.8660254037844386,0],[0,0,1]]))
def un30(i,q):
 return turn(-i,np.asarray(q))@np.array([[.8660254037844386,-.5,0],[.5,.8660254037844386,0],[0,0,1]])
def coupling(i,power):
 center=[87.,15.,-174.] if power else [91.,-14.,-174.]
 size=[13.1,10.8,30.] if power else [7.,6.,18.]
 return move30(i,center),size
def face(i,power):
 return vector(120*i+30+(-16 if power else 16),ex)
def boxproxy(i,power):
 c,sz=coupling(i,power);return obb(c,face(i,power),ez,*sz)
def gripline(i,power,side,z,r=6.7):
 c,d=coupling(i,power);u=face(i,power);t=np.cross(ez,u)
 o=c+(d[1]/2.+r+.3)*side*t+z*ez
 return o-(d[0]/2+2)*u,o+75*u
def reservegrip(a,i,r=6.7):
 for power in [True,False]:
  _,d=coupling(i,power)
  for side in [-1,1]:
   for z in [-d[2]/4,d[2]/4,0.]:
    p0,p1=gripline(i,power,side,z,r)
    reserve(a,densify([p0,p1]),r)
def armside(i,power):
 c,size=coupling(i,power);return c+ez*size[2]/2
def lidside(i,power):
 c,size=coupling(i,power);return c-ez*size[2]/2
def placeplugs(a,i):
 for power in [False,True]:
  c,z=coupling(i,power)
  # Keep closed sections solid on the clearance grid, including their interiors.
  x,y,h=[np.arange(-t/2.+1,t/2.,.90)for t in z]
  u=face(i,power);k=np.array(np.meshgrid(x,y,h)).reshape(3,-1).T@np.stack([u,np.cross(ez,u),ez])+c
  reserve(a,k,1.)
def selfgap(q,r,minlen=20.):
 t=cKDTree(q);d,ind=t.query(q, min(150,len(q)))
 s=arc(q);d[np.abs(s[ind]-s[:,None])<minlen]=1e6
 return np.round(d.min()-2*r,2)
def upper620(a,i,trial=0):
 start=pt620(i,0,6.7,-33.3);axis=np.array([-.62,math.sqrt(1-.62**2),0])
 th=np.linspace(0,math.pi,100)[:,None]
 o=turn(i,start)
 hook=np.vstack([o,turn(i,start+ez*(8.+13.*np.sin(th))+13.*(1-np.cos(th))*axis)])
 p=hook[-1];end=armside(i,True)
 seed=np.vstack([p,move30(i,[[79,-16,-53],[98,8,-76],[114,26,-94],[118,24,-122],[114,18,-141]]),end])
 q,z,_=smooth(a,seed,222.4-length(hook),lambda s:np.interp(s,[0.,100.,110.,180.],[2.,2.,3.7,3.7]),12.,-ez,-ez,h=9.,end=5.5,extra=.88,maxiter=560)
 y=np.vstack([densify(hook,.30)[:-1],q]);return y,z
def upper610(a,i,trial=0):
 start=turn(i,pt610(.13,25,.38));end=armside(i,True)
 seed=np.vstack([start,move30(i,[[117,-10,-87],[118,5,-100],[117,8,-121],[108,22,-146],[91,61,-159],[75,71,-178],[78,49,-194],[88,6,-187],[95,-32,-165],[103,-28,-136],[104,-6,-135]]),end])
 q,z,_=smooth(a,seed,289.0,4.,14.,turn(i,D610),-ez,h=10.,start=6.,end=6.,extra=.90,maxiter=650)
 return q,z
def upperCAN(a,i,big):
 if big:
  from cantrial import canarc
  return canarc(a,i,205.,0)
 else:
  start=turn(i,pt610(7.745,25,-2.42));u=turn(i,D610);L=297.8
  mid=[[118,-20,-91],[119,-8,-107],[116,-6,-129],[97,-30,-154],[87,-56,-175],[83,-50,-194],[80,-10,-201],[81,32,-190],[90,44,-170],[103,20,-132],[104,-4,-143]]
 end=armside(i,False)
 seed=np.vstack([start,move30(i,mid),end])
 q,z,_=smooth(a,seed,L,1.35 if big else 1.16,9.,u,-ez,h=8.,start=3.,end=3.,extra=.9,maxiter=530)
 return q,z
def bottom(a,i,power):
 c=lidside(i,power);u=vector(ANGLES[i],ex)
 local=[52.,3.,-211.5] if power else [52.,-3.4,(-218.0 if i==1 else -210.5)]
 start=vector(ANGLES[i],local)
 seed=[start,vector(ANGLES[i],[75.,local[1],local[2]]),c-ez*14,c]
 L=np.linalg.norm(seed[0]-c)+8.
 r=2.7 if power else 1.5
 q,z,_=smooth(a,seed,L,r,10. if power else 7.,u,ez,h=6.,end=5.,extra=.81,guide=[(15.,start+15*u,.72),(20.,start+20*u,.65)])
 return q,z
def trial(cfg,N=1):
 a=field(cfg);big=cfg==CONFIGS[1];connectors,data=loom_motor(cfg)
 for v in data.values():reserve(a,v['p'],v['r'])
 record={}
 for i in range(N):
  placeplugs(a,i)
  reservegrip(a,i)
  from cantrial import lane
  a0=a.copy();lane(a)
  for k,func,r in [('电调电源',lambda:(upper620 if big else upper610)(a,i),3.7 if big else 4.),('CAN电调',lambda:upperCAN(a,i,big),1.35 if big else 1.16),('母线',lambda:bottom(a,i,True),2.7),('CAN主控',lambda:bottom(a,i,False),1.5)]:
   if k=='母线':
    a=a0
   q,z=func();dd=un30(i,q);s=arc(q);m=round(np.max(normrows(dd[:,:2])),2)
   debug(k,i,*[float(z[t])for t in ['L','minR','sR','field','sG','minspeed']],selfgap(q,r),m,'peak',dd[np.argmin(abs(s-z['sG']))].round(1))
   record[k+str(i+1)]=dict(r=r,q=q.round(5).tolist(),meta=z)
   if k=='电调电源' and big:
    reserve(a,q[s<149.],2.);reserve(a,q[s>=149.],3.7)
   else:reserve(a,q,r)
   if k=='电调电源':
    if big:reserve(a0,q[s<149.],2.);reserve(a0,q[s>=149.],3.7)
    else:reserve(a0,q,r)
   elif k=='CAN电调':reserve(a0,q,r)
 write(TMP/(cfg+'电源与总线初排.json'),record)
if __name__=='__main__':
 for cfg in CONFIGS:trial(cfg,int(sys.argv[1])if len(sys.argv)>1 else 1)
