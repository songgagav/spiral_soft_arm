from loom import *
from cabinet import *
USB1='v24_M12_USB_C_outside_flange_proxy';USB2='v24_M12_USB_C_inside_stem_proxy';USBN='M12_inside_locknut_reference'
def opened_lid(P,x=-7.25,y=0.):
 # Mounting thickness at the new connector is the same 12 mm as on the original side boss.
 q=P[LID]
 move=lambda t:t.translate((0.,73.,202.)).rotate((0,0,0),(1,0,0),90).translate((float(x),float(y),-240.))
 boss=cyl([x,y,-237],ez,12.,9.)
 q=q.fuse(boss).cut(cyl([x,y,-241],ez,7.7,22.),cyl([x,y,-228.],ez,13.65,29.)).clean()
 return {LID:q,**{k:move(P[k]) for k in [USB1,USB2,USBN]}}
def trylid():
 cfg=CONFIGS[0];P=before_case(cfg);B={n:box(v)for n,v in P.items()}
 for x,y in [(-7.25,0.),(-7.75,0.)]:
  r=opened_lid(P,x,y);q=r[LID]
  debug(x,y,q.isValid(),len(q.Solids()),q.Volume()-P[LID].Volume())
  J={k:v for k,v in P.items()if k not in r}
  for k,v in r.items():
   debug(k,box(v).round(1).tolist(),sweepcheck(v,J,B),{n:round(v.intersect(s).Volume(),3) for n,s in r.items()if k!=n})
  for t,tool in [('usb',cyl([x,y,-228],ez,13.,165.)),('m28',cyl([40.,0.,-236.],ez,21.,180.)),('usb外',cyl([x,y,-316.],ez,15.,76.))]:
   u={LID:q}
   if t=='m28':u.update({k:r[k] for k in [USB1,USB2,USBN]})
   else:u.update({k:P[k]for k in ['v25_M28_panel_socket_assembly','m28_locknut_assumed']})
   debug(t,sweepcheck(tool,u))
def checkslots():
 cfg=CONFIGS[0];a=field(cfg)
 for i in range(3):
  scores=[]
  for t in range(120*i+3,120*i+57,2):
   d=[]
   for z in [-212,-202,-192,-182]:
    p=np.array([vector(t,[u,v,z])for u in np.arange(40.,58.,1.) for v in [-5.,0.,5.]])
    d.append(atgrid(a,p).min())
   scores.append([t,*np.round(d,1)])
  debug(i,[v for v in scores if max(v[1:])>=4.])
if __name__=='__main__':checkslots();trylid()
