from model import *
from PIL import Image,ImageDraw,ImageFont
import trimesh as tm
def plot(cfg):
 P=final(cfg);m=3;OX=160;OY=390
 im=Image.new('RGB',(m*530,3*500),'white');d=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
 phases=[-30,-40,-50,-60,-76,-83,-95,-104,-108]
 for j,z in enumerate(phases):
  l=j%3*530;k=j//3*500
  d.text((l+5,k+5),str(z),font=font,fill='#12191B')
  for a in range(0,141,10):
   x=l+20+a*3.5;d.line((x,k+24,x,k+477),'#CCCCCC');d.text((x,k+477),str(a),font=font,fill='#606060')
  for a in range(-70,51,10):
   y=k+212-a*3.5;d.line((l+20,y,l+510,y),'#CCCCCC');d.text((l,y),str(a),font=font,fill='#606060')
 for n,v in P.items():
  if not overlap(box(v),np.array([0,-75,-110,140,54,-30])):continue
  col=('#DD5529' if n.startswith('frame_') else '#2289A0' if n.startswith('motor_plate') else '#AC1875' if n.startswith('removable_motor') else '#5027A9' if n.startswith('motor_wire') else '#28AD31' if n.startswith('v27_C61') or n.startswith('v30_C6') else '#303941')
  pts,fac=v.tessellate(.1,.16)
  g=tm.Trimesh(np.array([q.toTuple() for q in pts]),fac,process=False)
  for j,z in enumerate(phases):
   edges=tm.intersections.mesh_plane(g,[0,0,1],[0,0,z+.01])
   for edge in edges:
    if np.min(edge[:,0])<0 or np.max(edge[:,0])>140 or np.min(edge[:,1])<-73 or np.max(edge[:,1])>53:continue
    d.line([(j%3*530+20+a*3.5,j//3*500+212-b*3.5) for a,b,c in edge],fill=col,width=2)
 im.save(TMP/(cfg+'_section.png'))
if __name__=='__main__':
 for c in CONFIGS:plot(c)
