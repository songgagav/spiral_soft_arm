from coiltrial import *
from powerloom import *
def lay(cfg,n=3,choices=None):
 a=basegrid(cfg);big=cfg==CONFIGS[1];result={}
 def save(k,i,r,q,z):
  s=arc(q);m=normrows(q[:,:2])
  p=selfgap(q,r)
  d=atgrid(a,q[s>7.][:-24]).min()-r if not k=='电调电源' or not big else 0.
  debug(k+str(i+1),round(s[-1],2),float(z['minR']),round(d,2),round(p,2),round(m.min(),1),round(m.max(),1))
  result[k+str(i+1)]=dict(r=r,q=q.round(5).tolist(),meta=z)
  if big and k=='电调电源':
   reserve(a,q[s<149],2.);reserve(a,q[s>=149],3.7)
  else:reserve(a,q,r)
 from sweptmask import avoid,keep_driver
 outer=a.copy()
 avoid(a,cfg,True)
 from bends import flex
 for i in range(n):
  for power in [True,False]:
   q,z=flex(a,i,power,*([(8.,12.,5.,0.),(8.,12.,5.,0.),(10.,12.,5.,0.)] if power else [(19.,9.,5.,0.),(9.,9.,7.,0.),(23.,9.,7.,0.)])[i])
   save('母线'if power else 'CAN主控',i,2.70 if power else 1.50,q,z)
   reserve(outer,q,2.70 if power else 1.50)
 a=outer
 lane(a)
 avoid(a,cfg,False)
 keep_driver(a,cfg)
 for i in range(n):
  p,c=choices[i] if choices else (2,7)
  q,z=upper620(a,i) if big else leader(a,i,p)
  save('电调电源',i,3.7 if big else 4.,q,z)
  q,z=upperCAN(a,i,big) if big else leader(a,i,c,False)
  save('CAN电调',i,1.35 if big else 1.20,q,z)
 write(TMP/(cfg+'电源与总线初排.json'),result)
 return result
if __name__=='__main__':
 for cfg in CONFIGS:
  lay(cfg)
  c,w=full_outer(cfg);check_all(cfg,final(cfg),c,w,'外部线束')
