from model import *
from land import label
from sectionprops58 import properties,LENGTH,mesh
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
from OCP.ShapeAnalysis import ShapeAnalysis_FreeBounds
from OCP.TopTools import TopTools_HSequenceOfShape
from OCP.TopoDS import TopoDS
def exact(y,z):
 op=BRepAlgoAPI_Section(y.wrapped,gp_Pln(gp_Pnt(0,0,z),gp_Dir(0,0,1)),False)
 op.Approximation(True);op.Build();assert op.IsDone()
 e=TopTools_HSequenceOfShape();w=TopTools_HSequenceOfShape()
 for ed in cq.Shape.cast(op.Shape()).Edges():e.Append(ed.wrapped)
 ShapeAnalysis_FreeBounds.ConnectEdgesToWires_s(e,.0002,False,w)
 rings=[]
 for i in range(1,w.Length()+1):
  wire=cq.Wire(TopoDS.Wire_s(w.Value(i)))
  assert wire.IsClosed()
  f=cq.Face.makeFromWires(wire)
  rings.append((f.Area(),np.round(box(f)[[0,1,3,4]],4).tolist()))
 return sorted(rings,reverse=True)
def compare(c):
 i=CONFIGS.index(c);last=label(4+i)
 obj=final(c)[last];v,f=mesh(c,last);h=.01;L=LENGTH[i];n=int(L/h);z=(np.arange(n)+.5)*h
 p=properties(v,f,h,n);a=abs(p[:,0])
 ii=np.where((z>L-30.)&(a<2.)&(a<np.roll(a,-1))&(a<=np.roll(a,1)))[0]
 order=ii[np.argsort(a[ii])];keep=[];data=[]
 for j in order:
  if len(keep)>=5:break
  if any(abs(j-k)<120 for k in keep):continue
  keep.append(j);r=exact(obj,z[j])
  debug(c,round(z[j],3),round(float(a[j]),5),r[:3])
  data.append(dict(高度=float(z[j]),距端面=L-float(z[j]),网格面积=float(a[j]),解析截面环=r))
 write(D/'运动复查'/(c+'梢段最窄水平截面.json'),data)
if __name__=='__main__':
 for c in CONFIGS:compare(c)
