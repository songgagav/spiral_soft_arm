from packdrop import *
def keeppack(a):
 # In the lid's coordinate system the stationary pack moves up during service.
 source=read(TMP/'底盖降落线样.json')
 for k in ['电池支路','采样支路']:
  store=[]
  for n,x in source.items():
   drop,pull=map(int,n.split('_'));q=np.array(x[k]['p'])+drop*ez;store.append(q[q[:,2]<-71.])
  reserve(a,np.vstack(store),x[k]['r'])
  c,d=socket(k);small=[np.arange(-h/2+.5,h/2,.95) for h in d]
  small[-1]=np.arange(-d[-1]/2+.5,d[-1]/2+12,.95)
  reserve(a,c+np.array(np.meshgrid(*small)).reshape(3,-1).T,.6)
def short_board(a,data):
 old=read(R/'复核_v53'/(CONFIGS[0]+'候选路径.json'))
 plans={'保护板至稳压':([-24.17,41.81,-209.16],[-24.17,43.81,-199.16],3.),'PD至电源板':([15.83,-38.19,-214.16],[19.83,-30.19,-209.16],2.),'电源板至UPS':([29.83,-26.19,-208.16],[19.83,-29.19,-196.16],2.50),'UPS至降压':([29.83,20.81,-171.16],[40.83,20.81,-167.16],2.),'降压至主控':([42.83,12.81,-119.16],[41.83,8.81,-115.16],1.5)}
 for k,(start,end,r) in plans.items():
  shift=np.array({'保护板至稳压':[-7.,3.,0.],'PD至电源板':[-2.,2.,1.],'UPS至降压':[.5,-2.,-2.]}.get(k,[0,0,0]))
  start=np.array(start)+shift;end=np.array(end)+shift
  seed=np.array(old[k]['points'])+shift;L=length(seed)
  q,z,_=smooth(a,seed,L,r,min(7.,L*.6),seed[3]-seed[0],seed[-1]-seed[-4],h=3.,extra=.53,dx=.48)
  alt=densify([start,end],.25)
  if atgrid(a,alt).min()>r+.57:q=alt
  g=atgrid(a,q)-r
  debug(k,round(length(q),2),round(g.min(),3),round(circrad(q,1.).min(),2))
  data[k]=dict(p=q,r=r,ports=[None,None],group=k)
  reserve(a,q,r)
def innerlay(cfg,report=True):
 a=room(cfg);keeppack(a)
 data=special(a);short_board(a,data)
 have=endpoints(cfg)
 for k,p in have.items():
  t=vector(ANGLES[int(k[-1])-1],ex)
  reserve(a,densify([p+7.4*t,p+10.*t]),2.7 if k.startswith('母线')else 1.5)
 ends={'母线1':[1,18,-177],'母线2':[-36.5,44.5,-178],'母线3':[1,-17,-175],'CAN主控1':[41.,6.,-102.],'CAN主控2':[41.,2.,-102.],'CAN主控3':[41.,-9.,-106.]}
 for k,x in ends.items():
  power=k.startswith('母线');r=2.7 if power else 1.5;t=vector(ANGLES[int(k[-1])-1],ex)
  p=have[k];routepath=None
  for margin in [.9,.66,.45,.20]:
   routepath=quickpath(a,[p,x],r,margin,window=6)
   if routepath is not None:break
  if routepath is None:debug('blocked',k);continue
  sd=densify(routepath)
  sd=nd.gaussian_filter1d(sd,8.,axis=0,mode='nearest')
  seed=np.vstack([p,sd,routepath[-1]]);u=seed[-1]-seed[-8]
  if normrows(u)<.1:u=ez
  base=length(seed);cand=[]
  for dx in [.0,4.,-3.,9.]:
   L=max(base+dx,normrows(seed[0]-seed[-1])+1.)
   q,z,_=smooth(a,seed,L,r,9. if power else 6.5,-t,u,h=6.,dx=.95,extra=.73,maxiter=470)
   z['minG']=round(atgrid(a,q).min()-r,3)
   cand.append((min(z['minG'],.64)*10+min(z['minR'],11)*.3-abs(L-z['L'])*.7,q,z))
   if z['minG']>.6 and z['minR']>=(8. if power else 5.5):break
  _,q,z=max(cand,key=lambda g:g[0])
  g=atgrid(a,q)
  debug(k,np.round(routepath[-1],1),float(z['L']),float(z['minR']),float(z['minG']),q[g.argmin()].round(1))
  data[k+'内']=dict(p=q,r=r,ports=[None,None],group=k)
  reserve(a,q,r)
 if report:write(TMP/'电路板布线.json',info_wires(data))
 return data
def internal():
 return {k:dict(p=np.array(d['中心线']),r=d['探测半径'],ports=d['两端'],group=d['组'],ribbon=d['排线'])for k,d in read(TMP/'电路板布线.json').items()}
if __name__=='__main__':innerlay(CONFIGS[0])
