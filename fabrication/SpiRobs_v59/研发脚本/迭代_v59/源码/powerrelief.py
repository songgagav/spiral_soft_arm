from escplate import *
from p0wire import *
def root620(Q,i,x,y,z):
 return np.array(clip_to(cq.Vertex.makeVertex(x,y,z),True,i,Q).toTuple())
def lead_arc(Q,i,R=13.,ux=-.62,rise=8.):
 b=root620(Q,i,0,6.7,-33.3)
 U=turn(i,[ux,math.sqrt(1-ux*ux),0])
 theta=np.linspace(0,math.pi,73)[:,None]
 return np.vstack([b,b+ez*(rise+R*np.sin(theta))+R*(1-np.cos(theta))*U])
def chamfer(i,depth=6.5):
 # Rounded ramp, open at the lower edge. Dimension is measured on either side of the inside corner.
 tool=block(84.,1.,-40.,7.+depth,3.7+depth,18.)
 edge=[e for e in tool.Edges() if (e.Center().x>91 and e.Center().y>5) or (e.Center().z> -21 and (e.Center().x>91 or e.Center().y>5))]
 return rotated(tool.fillet(depth-.25,edge),i)
def check():
 cfg=CONFIGS[1];p=before_relief(cfg);Q=legacy_final(cfg);B={k:box(s) for k,s in p.items()}
 records={}
 for i in range(3):
  n=f'frame_sector_{i+1}_upper'
  q=lead_arc(Q,i);w=cq.Wire.makePolygon([V(*x)for x in q])
  o=rotated(cyl(turn(-i,q[0]),ez,2.,8.),i)
  g={k:round(w.distance(s)-2.,4)for k,s in p.items() if overlap(box(w),B[k],3.5)}
  debug(i,turn(-i,q[[0,-1]]).round(3),g)
  rec=records[n]={'线根':q[0].tolist(),'原8毫米直出线侵入mm3':o.intersect(p[n]).Volume(),'原间距':g,'样本':{}}
  for a in [2.5,3.,3.5,4.0]:
   f=p[n];s=f.cut(chamfer(i,a))
   row=dict(原体积=f.Volume(),切除=f.Volume()-s.Volume(),有效=s.isValid(),实体数=len(s.Solids()),直段余量=o.distance(s),弯段余量=w.distance(s)-2.,最近桥螺钉=chamfer(i,a).distance(p['core_bridge_M3x10_screws']))
   rec['样本'][a]=row
   debug(i,a,[round(v,4) for v in row.values()])
 write(P0/'C620出线让位试算.json',records)
if __name__=='__main__':check()
