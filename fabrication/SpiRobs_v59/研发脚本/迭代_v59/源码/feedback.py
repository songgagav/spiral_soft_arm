from motorwire import *
def fbtrial():
 cfg=CONFIGS[1];a=field(cfg)
 source=read(TMP/(cfg+'电机路径初步.json'))
 p=source['三相1'];q=np.array(p['路径']);i=0
 for v in q:reserve(a,v,1.25)
 q=q[1];reserve(a,q[(arc(q)>78.)&(arc(q)<97.)],6.85)
 front=O7+25.*U7;end=pt620(i,0,8.175,26.5)
 seeds=[[[121,-58,-101],[102,-74,-96],[72,-68,-97],[63,-57,-101],[74,-31,-108],[77,-5,-113],[86,2,-110]],
 [[121,-58,-118],[110,-68,-123],[78,-78,-123],[54,-76,-119],[52,-56,-108],[65,-35,-105],[77,-5,-113],[86,2,-110]],
 [[122,-57,-102],[114,-69,-102],[80,-84,-102],[56,-68,-100],[57,-48,-104],[77,-12,-112],[89,2,-110]],
 [[119,-57,-119],[92,-71,-121],[78,-65,-128],[65,-51,-129],[61,-39,-114],[76,-16,-110],[86,2,-112]]]
 res=[]
 for j,ss in enumerate(seeds):
  for L in [145.,165.,185.]:
   h,z,_=smooth(a,[front,*ss,end],L,lambda s:np.interp(s,[0,12,25,L-22,L-7,L],[1.5,2.25,3.45,3.45,2.10,1.15]),8.,U7,ez,h=7.,start=1.,end=3.,extra=.8,maxiter=480)
   paths,w=choose(h,W7,mat620(0)[1][0],[-3.15,-2.1,-1.05,0,1.05,2.1,3.15],a,.51,(1.,1.))
   debug(j,L,*[float(z[k]) for k in ['L','minR','field','sG']],float(w['G']),min(w['R']),w['way'])
   res.append(dict(seed=j,L=L,meta=z,w=w,center=h.round(5).tolist()))
 write(TMP/'7针试排.json',res)
if __name__=='__main__':fbtrial()
