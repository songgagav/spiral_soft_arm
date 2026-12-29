from wound58 import *
from illustrate import mesh,basis,fill,compose,Image,ImageDraw,arrow,BG
def triangles(s):
 verts,faces=s.tessellate(.012,.11)
 return np.array([p.toTuple() for p in verts]),np.array(faces,np.int32)
def rope(p,r=.25):
 # Sweep a circular cross section along the neutral-axis samples with parallel transport.
 U=np.gradient(p,axis=0)
 U/=np.linalg.norm(U,axis=1,keepdims=True)
 A=np.cross(U,np.array([0.,1.,0.]))
 A/=np.linalg.norm(A,axis=1,keepdims=True)
 B=np.cross(U,A)
 angle=np.arange(24)*2.*np.pi/24
 X=p[:,None]+r*(np.cos(angle)[None,:,None]*A[:,None]+np.sin(angle)[None,:,None]*B[:,None])
 i=np.arange((len(p)-1)*24);j=(i//24)*24+((i+1)%24)
 F=np.vstack([np.column_stack([i,j,j+24]),np.column_stack([i,j+24,i+24])])
 return X.reshape(-1,3),F.astype(np.int32)
def show(name,view,center,scale,objects,mark):
 R=basis(view);w,h=1250,1030;co=np.array([w/2.,h/2.,0.])
 z=np.full((h,w),-1.e7,np.float32);d=np.zeros((h,w,4),np.float32)
 colors=[BG]
 def xyz(x):return (x-center)@R*scale+co
 for (v,f),c,cut in objects:
  a=xyz(v)
  fill(a,f,z,d,len(colors),1.e7 if cut is None else cut*scale,v[:,2],-1.e5,1.e5)
  colors.append(c)
 image=Image.fromarray(compose(z,d,np.array(colors,float),np.array(BG)))
 def project(p):return xyz(np.array(p))[:2]
 mark(image,project)
 image.save(TMP/('布线'+name+'.png'))
def make():
 cfg=CONFIGS[0];s=mesh(cfg,'fixed_wet_spool_01')
 chord,bend,wrap,lead=points(n=210)
 knot=triangles(cq.Solid.makeSphere(.8,V(*chord[0]),angleDegrees1=-90))
 ball=(knot,(244,156,22),None);drum=(s,(91,137,164),None)
 red=(226,47,40);orange=(226,112,24)
 start=rope(np.vstack([chord,bend[1:],wrap[1:65]]))
 tv,tf=mesh(cfg,'continuous_tendon_01')
 turns=(tv,tf[np.all((tv[tf,0]>86.) & (tv[tf,2]<26.),axis=1)])
 def mark1(img,p):
  end=p(chord[0]);arrow(img,end+[-242,178],end+[-68,48],13)
 show('线结',[-1.,.13,.97],chord[0]+[.15,.68,-.15],101,[drum,ball,(start,red,None)],mark1)
 def mark2(img,p):
  # Looking from the outboard cartridge the increasing cable angle goes counterclockwise.
  a=np.linspace(TH0+.10,math.pi-.22,100)
  arc=np.array([p(T0+[7.65*np.sin(t),0.,7.65*np.cos(t)])for t in a])
  d=ImageDraw.Draw(img)
  for w,c in [(22,(255,255,255)),(14,(190,55,21))]:d.line([tuple(pt)for pt in arc[:-11]],fill=c,width=w)
  arrow(img,arc[-15],arc[-1],17)
  arrow(img,p([109.,0.,2.5]),p([98.,0.,2.5]),15)
 trail=rope(np.vstack([chord,bend[1:],wrap[1:77]]))
 show('卷向',[0.,1.,.0001],T0+[-2.,0.,0.],38,[(s,(128,163,182),-1.2),ball,(trail,red,None),(rope(lead),red,None)],mark2)
 def mark3(img,p):
  a=p(T0+[0,-1.25,-12.9]);b=p(T0+[0,1.42,-12.9]);arrow(img,a,b,12)
 show('并排',[.33,.025,-1.],T0+[0.,0.,-10.1],79,[drum,(turns,red,None)],mark3)
if __name__=='__main__':make()
