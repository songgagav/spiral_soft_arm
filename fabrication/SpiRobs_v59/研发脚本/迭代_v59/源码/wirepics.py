from transit import *
import illustrate as ill
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
red=(243,89,58);blue=(29,129,221);amber=(235,159,28);mint=(2,161,113);charcoal=(76,94,111);grey=(147,174,184);purple=(139,91,209)
def tube(p,r,n=12):
 p=np.array(p,float);d=unit(np.gradient(p,axis=0))
 l=ex if abs(d[0,0])<.95 else ez
 u=[]
 for a in d:
  l=unit(l-a*(l@a));u.append(l)
 u=np.array(u);v=np.cross(d,u)
 theta=np.arange(n)*2*np.pi/n
 pts=p[:,None,:]+r*(np.cos(theta)[None,:,None]*u[:,None,:]+np.sin(theta)[None,:,None]*v[:,None,:])
 b=np.arange((len(p)-1)*n);t=b+1-(b%n==n-1)*n
 faces=np.vstack([np.array([b,t,t+n]).T,np.array([b,t+n,b+n]).T])
 return pts.reshape(-1,3),np.asarray(faces,np.int32)
def raw(q):
 v,t=q.tessellate(.08,.13)
 return np.array([p.toTuple()for p in v]),np.array(t,np.int32)
def pic(tag,things,cam,center=None,field=None,w=1350,h=1090):
 b=ill.basis(cam)
 if center is None:
  q=np.vstack([s[0][0]for s in things])@b
  center=((q.min(0)+q.max(0))*.5)@b.T;xy=np.ptp(q,axis=0)
  sc=.92*min(w/xy[0],h/xy[1])
 else:sc=w/field
 z=np.full((h,w),-1.e7,np.float32);d=np.zeros((h,w,4),np.float32)
 pal=[ill.BG];co=np.array([w/2,h/2,0.]);cent=np.array(center)
 for (v,f),color,off,clip in things:
  xyz=(v+off-cent)@b*sc+co
  ill.fill(xyz,f,z,d,len(pal),1.e7 if clip is None else clip*sc,v[:,2],-1.e5,1.e5)
  pal.append(color)
 img=Image.fromarray(ill.compose(z,d,np.array(pal,float),np.array(ill.BG)))
 path=TMP/('布线'+tag+'.png');img.save(path)
 small=img.copy();small.thumbnail((435,350));small.save(TMP/('小图'+tag+'.png'))
 debug('ok',tag)
def shots(cfg):
 C,W=combine(cfg);up,lo,cu,cl=banks(cfg)
 rows={r['code']:r for r in build(cfg)}
 big=cfg==CONFIGS[1];a='620' if big else '610'
 shapes=[]
 def show(tag,*args,**kwargs):
  pic(tag,shapes,*args,**kwargs);shapes.clear()
 def solid(k,c=grey,off=0.,clip=None):
  shapes.append((ill.mesh(cfg,k)if isinstance(k,str)else raw(k),c,off,clip))
 def wire(v,c,off=0.):shapes.append((tube(v['p'],v['r']),c,off,None))
 def color(k):
  if '相'in k:return amber
  if '通信'in k or '信号'in k or 'CAN'in k or '芯'in k or '反馈'in k:return blue
  if '采样'in k or 'M12'in k:return mint
  return red
 def bench():
  for k in rows['D09']['now']:
   solid(k,grey if k.startswith('motor_plate')else charcoal if k.startswith('removable_motor')else (73,143,139))
 def motor():
  for k,v in cu.items():
   if k.endswith('1')and '通信' not in k:solid(v,blue if '插接' in k and '相'not in k else amber)
  for k,v in up.items():
   if not k.startswith('C')and v['group'].endswith('1'):wire(v,color(k))
 bench();motor();show(a+'相线',[-.78,-1.,-.58], [85.,-34.,-104. if big else -81.],157.)
 bench();motor();show(a+'反馈',[.94,-.56,-.80]if big else [.42,-1.,.72],[98.,-40.,-106. if big else -84.5],110.)
 bench()
 for k,v in cu.items():
  if k.endswith('1')or k.endswith('1上'):solid(v,color(k))
 for k,v in up.items():
  if '1' in k.replace('C610','') and k.startswith('C') and re.search('[123]',k.replace('C610','').replace('C620',''))[0]=='1':wire(v,color(k))
 show(a+'回弯',[1.,.49,-.25],[88.,24.,-125. if big else -132.],211.)
 if big:return
 lid=rows['F13']['now'];panel=rows['F05']['prev']+rows['F05']['now']
 def core(k):
  return charcoal if 'M28' in k or 'M12' in k or 'm28' in k else grey if k.startswith(('pad','v25_bottom')) else (52,139,133)
 for k in panel:solid(k,core(k))
 show('双插座',[.38,-1.,-1.05],[9.,0.,-235.],183.)
 for tag,point,rad,dirs,center in [('大套筒',[40.,0.,-236.],21.,[.42,-.84,.89],[35.,0.,-202.]),('小套筒',[-7.25,0.,-236.],13.,[.62,-.82,1.27],[1.,0.,-198.])]:
  for k in panel:solid(k,core(k))
  x=np.array(point);solid(cyl(x,ez,rad,94.).cut(cyl(x-ez,ez,rad-1.45,96.)),amber)
  show(tag,dirs,center,169.)
 for k in lid:solid(k,core(k))
 for k,v in lo.items():wire(v,color(k))
 for k,v in cl.items():solid(v,color(k))
 show('下束',[.40,-1.,.76],[0.,0.,-173.],263.)
 for k in lid:solid(k,core(k))
 for k,v in lo.items():
  if k.startswith(('母线','CAN主控')):continue
  wire(v,color(k) if k.startswith(('M12','M28'))else purple)
 show('板间',[1.,-.64,.66],[4.,-8.,-184.],194.)
 for k in lid:solid(k,core(k),-52.*ez)
 solid(SHELL,grey,clip=-50.)
 for k,v in read(TMP/'底盖降落线样.json')['52_0'].items():wire(v,color(k))
 for k,v in sockets(52).items():solid(v,color(k))
 show('降盖',[-.25,1.,.04],[0.,22.,-227.],213.)
 for k in lid:solid(k,core(k))
 solid(SHELL,grey)
 for k,v in lo.items():
  if k in ['母线1','CAN主控1']:wire(v,color(k))
 for k,v in C.items():
  if k in ['电源中接1','CAN中接1']:solid(v,color(k))
 for k,v in up.items():
  if k.startswith('C610电源1')or k.startswith('C610通信1'):wire(v,color(k))
 show('外侧',[1.,.51,-.35],[70.,50.,-200.],127.)
 for k in lid:solid(k,core(k),-52.*ez)
 solid(SHELL,grey)
 for k,v in lo.items():
  if k in ['母线1','CAN主控1']:wire(v,color(k),-52.*ez)
 for k,v in cl.items():
  if '1' in k:solid(v,color(k),-52.*ez)
 for k,v in cu.items():
  if '1上' in k:solid(v,color(k))
 for k,v in up.items():
  if k.startswith('C610电源1')or k.startswith('C610通信1'):wire(v,color(k))
 show('开槽',[1.,.51,-.25],[65.,50.,-226.],169.)
if __name__=='__main__':
 for cfg in CONFIGS:shots(cfg)
