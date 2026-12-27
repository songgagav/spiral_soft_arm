from pathlib import Path
import numpy as np,ast
from PIL import Image,ImageDraw,ImageFont
from numba import njit
R=Path.cwd();cache=R/'assembly_arm_base_review/manual_v52/M2006_544mm'
src=R/'assembly_arm_base_review/render_v29.py';tree=ast.parse(src.read_text(encoding='utf8'))
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='raster')
exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),'exec'))
cam=np.array([1.,-1.,1.1]);cam/=np.linalg.norm(cam);right=np.cross([0,0,1],cam);right/=np.linalg.norm(right);basis=np.array([right,np.cross(cam,right),cam]).T
def draw(base):
 ts=[];cs=[]
 for p in cache.glob('*.npz'):
  n=p.stem
  if base and n.startswith(('arm_module_arm_segment','arm_dovetail','continuous_tendon','tip_tendon_exit')):continue
  with np.load(p) as z:v=z['v'];f=z['f']
  t=v[f];normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(normal,axis=1);ok=l>1e-9
  t=t[ok];normal=normal[ok]/l[ok,None]
  col=(67,105,202) if n.startswith(('continuous_tendon','tip_tendon_exit')) else (99,161,164) if not n.startswith('arm_') else (225,143,67)
  shade=.48+.52*np.abs(normal@np.array([-.3,-.4,.866]));ts.append(t@basis);cs.append(np.clip(shade[:,None]*np.array(col),0,255).astype('uint8'))
 t=np.concatenate(ts);col=np.concatenate(cs);lo=t[:,:,:2].min(axis=(0,1));hi=t[:,:,:2].max(axis=(0,1));w,h=820,540
 scale=min((w-35)/(hi[0]-lo[0]),(h-35)/(hi[1]-lo[1]));xy=(t[:,:,:2]-(lo+hi)/2)*scale;xy[:,:,0]+=w/2;xy[:,:,1]=h/2-xy[:,:,1]
 return Image.fromarray(raster(xy.copy(),t[:,:,2].copy(),col,w,h))
im=Image.new('RGB',(1660,592),(247,249,250));im.paste(draw(False),(0,48));im.paste(draw(True),(840,48));d=ImageDraw.Draw(im);font=ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',24)
d.text((20,9),'M2006 / 544 mm 整机',font=font,fill='#18374a');d.text((860,9),'基座局部',font=font,fill='#18374a');d.line((829,0,829,590),fill='#a8b9c1',width=2)
im.save(R/'assembly_arm_base_review/manual_v52/整机总览.png')
