from servicewire import *
def lane(a):
 x,y=np.indices(a.shape[:2]);b=np.hypot(x+origin[0],y+origin[1])-72.2
 np.minimum(a,b[:,:,None],out=a)
def canarc(a,i,L=225.,param=0):
 start=turn(i,pt620(i,8.025,8.175,-26.6))
 u=turn(i,unit(np.array([-.925,.38,0.])))
 th=np.linspace(0,math.pi,72)[:,None];R=7.5
 hook=np.vstack([start,start+(4.+R*np.sin(th))*ez+R*(1.-np.cos(th))*u])
 target=armside(i,False)
 options=[[[77,4,-69],[86,24,-82],[105,55,-108],[112,51,-123],[119,33,-148],[108,24,-165],[99,34,-149]],
  [[77,6,-60],[80,24,-69],[96,46,-61],[106,64,-77],[115,60,-111],[109,40,-136]],
  [[76,19,-71],[75,53,-67],[89,70,-62],[107,57,-82],[114,47,-114],[109,34,-147]],
  [[76,9,-71],[80,33,-98],[91,60,-100],[97,73,-112],[106,56,-118],[123,45,-130],[115,34,-143]]]
 seed=np.vstack([hook[-1],turn(i,options[param]),target])
 q,z,_=smooth(a,seed,L-length(hook),1.35,8.6,-ez,-ez,h=7.,end=3.5,extra=.95,maxiter=660)
 y=np.vstack([densify(hook,.31)[:-1],q])
 return y,z
if __name__=='__main__':
 a=field(CONFIGS[1]);lane(a);placeplugs(a,0);d=read(TMP/(CONFIGS[1]+'电源与总线初排.json'));x=np.array(d['电调电源1']['q'])
 reserve(a,x[arc(x)<145],2.);reserve(a,x[arc(x)>=145],3.7)
 for k in range(4):
  for L in [205.,235.,275.]:
   q,z=canarc(a,0,L,k)
   s=arc(q);g=atgrid(a,q);g[s>L-4.0]=1.e3
   debug(k,L,float(z['minR']),float(z['field']),selfgap(q,1.35),round(g.min(),3),q[g.argmin()].round(2),normrows(q[:,:2]).max())
