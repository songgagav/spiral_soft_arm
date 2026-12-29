from model import *
from land import label
import trimesh as tm
from PIL import Image,ImageDraw
def render(c,idx,folder=None):
 q=final(c);j=label(idx);m=label(idx+1);p='arm_dovetail_lock_%02d'%idx
 z=read(TMP/'armfit'/c/'index.json')[j]['高度']
 w=960;h=818;ratio=23;img=Image.new('RGB',(w,h),'#f7f7f5');draw=ImageDraw.Draw(img)
 def point(x,y):return (w/2+x*ratio,h/2-y*ratio)
 for x in range(-19,20):
  draw.line((point(x,17),point(x,-17)),fill='#bcc4c6'if x%5==0 else '#e0e1de')
  draw.line((point(-19,x),point(19,x)),fill='#bcc4c6'if x%5==0 else '#e0e1de')
  draw.text(point(x-.28,-17.5),str(x),fill='#495161')
 for key,color in [(m,'#12525f'),(j,'#e27d21'),(p,'#cb2f46')]+[('continuous_tendon_%02d'%i,'#3e3ab9') for i in [1,2,3]]:
  v=q[key]
  if key==m and folder:v=cq.Shape.importBrep(str(folder/(str(27 if idx==3 else 24)+'.brep')))
  a=zrot(v,-30.).translate((0.,0.,-z));vv,ff=a.tessellate(.02,.1)
  b=tm.Trimesh(vertices=np.array([s.toTuple()for s in vv]),faces=np.array(ff),process=False)
  for pts in tm.intersections.mesh_plane(b,[0.,0.,1.],[0.,0.,.001]):
   draw.line([point(*pt[:2]) for pt in pts],width=2 if key==p else 3,fill=color)
 img.save(TMP/('schnitt'+str(idx)+('x'if folder else '')+'.png'))
if __name__=='__main__':
 for cfg,i in zip(CONFIGS,[3,4]):render(cfg,i)
