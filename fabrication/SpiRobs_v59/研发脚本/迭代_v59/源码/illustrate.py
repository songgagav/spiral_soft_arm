from entry import mesh,build,read,MDIR,TMP,CONFIGS,debug,Path,np,njit
from PIL import Image,ImageDraw
from functools import lru_cache
import math,sys,time
ALBUM=TMP/'stepbook'
@njit(cache=True)
def fill(x,faces,dist,data,part,cut,worldz,hmin,hmax):
 h,w=dist.shape
 for j in range(len(faces)):
  i0,i1,i2=faces[j,0],faces[j,1],faces[j,2]
  x0,y0,z0=x[i0];x1,y1,z1=x[i1];x2,y2,z2=x[i2]
  if min(z0,z1,z2)>cut:continue
  det=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(det)<1e-9:continue
  xlo=max(0,int(min(x0,x1,x2)));xhi=min(w,int(max(x0,x1,x2))+1)
  ylo=max(0,int(min(y0,y1,y2)));yhi=min(h,int(max(y0,y1,y2))+1)
  if xhi<=xlo or yhi<=ylo:continue
  nx=((y1-y0)*(z2-z0)-(z1-z0)*(y2-y0))/det
  ny=((z1-z0)*(x2-x0)-(x1-x0)*(z2-z0))/det
  nz=1/math.sqrt(nx*nx+ny*ny+1);nx*=nz;ny*=nz
  for iy in range(ylo,yhi):
   for ix in range(xlo,xhi):
    a=((y1-y2)*(ix+.5-x2)+(x2-x1)*(iy+.5-y2))/det
    b=((y2-y0)*(ix+.5-x2)+(x0-x2)*(iy+.5-y2))/det
    if a<0 or b<0 or a+b>1:continue
    d=a*z0+b*z1+(1-a-b)*z2
    if d<=dist[iy,ix] or d>cut:continue
    zz=worldz[i0]*a+worldz[i1]*b+worldz[i2]*(1-a-b)
    if zz<hmin or zz>hmax:continue
    dist[iy,ix]=d;data[iy,ix,0]=nx;data[iy,ix,1]=ny;data[iy,ix,2]=nz;data[iy,ix,3]=part
@njit(cache=True)
def compose(dist,data,pal,bg):
 h,w=dist.shape;res=np.empty((h,w,3),np.uint8)
 for y in range(h):
  for x in range(w):
   z=dist[y,x]
   if z<-9.e6:
    for j in range(3):res[y,x,j]=bg[j]
    continue
   nx=data[y,x,0];ny=data[y,x,1];nz=data[y,x,2];p=int(data[y,x,3])
   direct=max(0.,-.36*nx-.62*ny+.69*nz);rim=max(0.,.68*nx-.22*ny+.69*nz)
   shade=.52+.46*direct+.14*rim+.08*nz;spec=25*direct**22+12*rim**24
   edge=0.;shadow=0.
   for dy,dx in ((0,1),(1,0),(-1,0),(0,-1)):
    i=y+dy;j=x+dx
    if 0<=i<h and 0<=j<w:
     if data[i,j,3]!=p or abs(z-dist[i,j])>6:edge=max(edge,.45)
     elif nx*data[i,j,0]+ny*data[i,j,1]+nz*data[i,j,2]<.81:edge=max(edge,.32)
    for m in (5,13):
     i=y+dy*m;j=x+dx*m
     if 0<=i<h and 0<=j<w and z+1.5*m<dist[i,j]<z+145:shadow+=.036
   for j in range(3):
    c=(pal[p,j]*shade+spec)*(1.-edge-shadow)
    res[y,x,j]=min(255.,max(8.,c+5))
 return res
def unit(a):
 a=np.asarray(a,float);return a/np.linalg.norm(a)
def basis(cam):
 cam=unit(cam);right=unit(np.cross([0.,0.,1.],cam));return np.column_stack([right,np.cross(right,cam),cam])
BG=(245,248,249)
def tint(k,active=False,overall=False):
 if k.startswith('continuous_tendon'):return [(232,60,60),(80,83,229),(12,161,104)][int(k[-2:])-1]
 if active:
  if k.startswith(('pad_','motor_wire_root')) or k.endswith('nuts'):return (245,188,41)
  return (250,133,38)
 if k.startswith(('frame_sector','fixed_cover','fixed_root','motor_plate','root_base')):return (150,188,194) if overall else (162,191,201)
 if k.startswith('arm_module_'):return (52,149,151) if int(k[-2:])%2 else (92,178,169)
 if k.startswith(('fixed_bevel','fixed_wet_spool','fixed_tendon','fixed_shaft','fixed_output_shaft')):return (93,135,170)
 if k.startswith(('v2','v30','removable_motor')):return (77,145,140)
 return (115,144,163)
@lru_cache(None)
def meta(cfg):return read(MDIR/cfg/'index.json')
def ab(cfg,names):
 bb=np.array([meta(cfg)[k]['bbox'] for k in names]);return np.array([bb[:,:3].min(axis=0),bb[:,3:].max(axis=0)])
def render(cfg,items,cam,w,h,center,scale,cut=None,active=(),shifts={},window={},overall=False,section=None):
 rot=basis(cam);z=np.full((h,w),-1.e7,np.float32);d=np.zeros((h,w,4),np.float32)
 pal=[BG];co=np.array([w/2,h/2,0.]);cent=np.array(center)
 for k in dict.fromkeys(items):
  isnow=k in active;off=np.array(shifts.get(k,[0.,0.,0.]))
  box=np.reshape(meta(cfg)[k]['bbox'],(2,3));c=box.mean(axis=0)+off-cent
  ext=((box[1]-box[0])*.5)@np.abs(rot)
  if np.any((np.abs(c@rot)-ext)[:2]*scale>[w/2,h/2]):continue
  v,f=mesh(cfg,k);xyz=(v+off-cent)@rot*scale+co
  if section and k in section[0]:
   # Clip on a plane normal to the viewing direction.
   limit=section[1]*scale
  else:limit=1.e7 if isnow or cut is None else cut*scale
  if isnow:xyz[:,2]+=.36
  lo,hi=window.get(k,(-1.e5,1.e5))
  fill(xyz,f,z,d,len(pal),limit,v[:,2],lo,hi)
  pal.append(tint(k,isnow,overall))
 img=Image.fromarray(compose(z,d,np.array(pal,float),np.array(BG)))
 def proj(q):return ((np.asarray(q)-cent)@rot*scale+co)[:2]
 return img,proj
def arrow(img,a,b,width=9):
 a=np.array(a,float);b=np.array(b,float)
 if np.linalg.norm(a-b)<14:return
 vec=unit(b-a);n=np.array([-vec[1],vec[0]])
 draw=ImageDraw.Draw(img)
 for pad,col in [(4,(255,255,255)),(0,(191,58,21))]:
  end=b+vec*pad;tip=end-vec*(width*2.3+2.1*pad);side=n*(width*1.10+pad*1.1)
  draw.line([tuple(a-vec*pad),tuple(tip+vec)],fill=col,width=width+2*pad)
  draw.polygon([tuple(end),tuple(tip+side),tuple(tip-side)],fill=col)
def fit(b,rot,w,h,margin=1.26):
 wh=(b[1]-b[0])@np.abs(rot[:,:2]);return min(w/max(wh[0],.01),h/max(wh[1],.01))/margin
def localview(code,u,second,bench):
 if code=='C00':return [.90,.42,.46] if not second else [-1.,.31,.62]
 if code=='C04':return [.9,.43,.40] if not second else [0.,1.,.01]
 if code=='H09':return [.72,-1.,.38] if not second else [.2,-.32,2.2]
 if code in ('D02','D06','D03','D07','D04','D08'):
  ang=np.deg2rad(120 if code in ['D06','D07','D08'] else 0);a=np.array([1.,-.69])
  a=a@np.array([[np.cos(ang),np.sin(ang)],[-np.sin(ang),np.cos(ang)]])
  return [*a,1.06 if code not in ('D03','D07') else -.63]
 if code.startswith('H') and np.abs(u[2])<.1:return [1.,-.64,.59] if not second else [-.30,1.,.64]
 if bench:return [.84,-1.,.92 if not second else -.88]
 if code in ['B07','B08','B13','B10']:return [1.,-.81,.79] if not second else [.64,-1.,1.15]
 if abs(u[2])>.83:
  if code in ['F09','F10','F11','F12']:return [1.,-.94,1.12] if not second else [-.75,-1.,.88]
  if code in ('A03','A04','A05'):return [-1.,-.67,-.95*np.sign(u[2])]
  if code.startswith('H'):return [.7,-1.,.32 if not second else .81]
  return [1.,-.72,-np.sign(u[2])*(.52 if not second else 1.12)]
 n=unit([-u[1],u[0],0.]);return -.83*u+n*(-1.05 if not second else -.61)+[0,0,.66 if not second else .98]
def add_lines(cfg,r,context,now,detail):
 code=r['code'];wire=[f'continuous_tendon_0{j}' for j in range(1,4)]
 window={}
 if code>='C04' and r['bench']=='主机':
  h=26.
  for k in context+now:
   if k.startswith('arm_module'):h=max(h,meta(cfg)[k]['bbox'][-1]+2)
  if code in ['G02']:h=32.
  if code>='H09':h=1200.
  window={n:(-10,h) for n in wire}
  if detail and code=='H09':
   h=meta(cfg)['arm_module_arm_segment_0'+('4' if cfg==CONFIGS[0] else '5')]['bbox'][5]
   window={n:(h-32,h+2) for n in wire}
  context=list(dict.fromkeys(context+wire))
 return context,window
def overall(cfg,r,path):
 w,h=750,590
 items=r['prev']+r['now'];items,window=add_lines(cfg,r,items,r['now'],False)
 bb=ab(cfg,[k for k in items if not k.startswith('continuous_tendon')]);cam=[.93,-1.,.65 if r['code'][0] not in 'HJ' else .22]
 if r['code'] in ('D12','D13','E06','F13','F14'):cam=[.9,-1.,-.77]
 sc=fit(bb,basis(cam),w,h,1.02)
 img,_=render(cfg,items,cam,w,h,bb.mean(axis=0),sc,active=r['now'],window=window,overall=True)
 img.save(path)
def detail(cfg,r,second,path):
 w,h=1100,900;code=r['code'];now=r['show'];prev=list(r['prev'])
 du=code.startswith('J') and int(code[1:])>1 and int(code[1:])%2==1
 if du:
  now=[r['now'][int(second)]]
  if second:prev.append(r['now'][0])
 prev,window=add_lines(cfg,r,prev,now,True)
 u=np.array(r['axes'].get(now[0],[0.,0.,-1.]))
 bench=r['mode']=='bench'
 if code in ['C04','H09']:
  if code=='C04':bb=ab(cfg,['fixed_wet_spool_01'])
  else:
   bb=ab(cfg,['arm_module_arm_segment_0'+('4' if cfg==CONFIGS[0] else '5')]);bb[0]=[-10,-10,bb[1,2]-22];bb[1,:2]=10
 else:bb=ab(cfg,now)
 size=max(bb[1]-bb[0]);ctr=bb.mean(axis=0)
 cam=localview(code,u,second,bench);rot=basis(cam)
 if code in ['C04','H09']:
  span=0.;shifts={};full=bb;center=ctr;cut=.01*size if second else .5*size
  if code=='C04':
   cut=None if not second else 0.
   prev=['fixed_wet_spool_01','fixed_spool_drive_pin_01','fixed_output_shaft_01']
  if code=='H09':
   last='arm_module_arm_segment_0'+('4' if cfg==CONFIGS[0] else '5')
   bb[0]=[-5,-5,bb[1,2]-10];bb[1,:2]=5
   center=bb.mean(axis=0);full=bb.copy();cut=0. if second else None
   prev=[last]
   window={k:(bb[0,2],1200) for k in [last]+now};cut=None
 elif bench:
  shifts={};full=bb;center=ctr;cut=None
 else:
  along=np.dot(bb[1]-bb[0],np.abs(u))
  span=max(6.,min(136.,.54*size+.46*along))
  if code in ('A06','F05','F06','F07','F08'):span=10. if code=='A06' else 18.
  if du:span=9.0
  if second and not du:span=0.
  delta=-u*span
  shifts={n:delta for n in now}
  full=np.array([np.minimum(bb[0],bb[0]+delta),np.maximum(bb[1],bb[1]+delta)])
  center=full.mean(axis=0)
  cut=np.dot(ctr-center,rot[:,2])+.018*size
 if code in ['G03','G05','G07','H01','H03','H05','H07'] and second:
  base=bb[0,2];s=max(bb[1,:2]-bb[0,:2]);full=np.array([[-.55*s,-.55*s,base-.31*s],[.55*s,.55*s,base+.47*s]])
  center=full.mean(axis=0);cut=.02*s
 if code in ('E06','F13','D12') and second:cut=0
 sc=fit(full,rot,w,h,1.14 if bench else (1.74 if size<15 else 1.25))
 if du:sc*=.76
 if code=='C00':
  sc=fit(bb,rot,w,h,1.04)
 if code in ['A03','A04','A05','A07','A08','A09','A10','A11','A12','B01','B14','B15','B16','B17','C02','C09','C10','D01','D02','D03','D04','D05','D06','D07','D08','D09','D10','D11','D12','D13','E05','F04','F05','E06','E07','F02','F03','F06','F07','F08','F09','F10','F11','F12','F13','F14','G01','G02','G03','G04','G05','G06','G07','G08'] or code.startswith('J'):cut=None
 if code in ['H01','H03','H05','H07']:cut=None
 if code in ['B15','B17','C10','D04','D08']:
  prefs={'B15':['inner_bearing_cap','fixed_bearing_inner','fixed_output_shaft_0'],'B17':['input_gear_service_cap','frame_sector_1_upper'],'C10':['output_cartridge_cage','fixed_output_shaft_0','fixed_bearing_outer'],'D04':['motor_plate_split','removable_motor'],'D08':['motor_plate_split','removable_motor']}
  if code!='B17':prev=[k for k in prev if k.startswith(tuple(prefs[code]))]
 if code=='B13' and second:cut=-1.5
 if code=='C02':cut=.09*size
 if code in ['D12','E06','F13'] and not second:cut=.05*size
 if code=='A06':cut=.22*size
 if code in ['G05','G07']:cam=[1.,-.72,1.35]
 if code in ['G02','G04','G06']:cam=[1.6,.45,1.24]
 if code in ['E07','F14','A12','D10','D11','D13','G08'] and second:
  x,ff=mesh(cfg,now[0]);pts=x[x[:,0]>x[:,0].max()-8]
  p=x[np.argmax(x[:,0])];centers=x[np.linalg.norm(x-p,axis=1)<14, :]
  center=(centers.max(axis=0)+centers.min(axis=0))*.5
  sc=min(w,h)/42.;cam=[1.,.35,-1.15*np.sign(u[2])]
 if code.startswith('J') and du:
  if not second or abs(u[2])<.9:
   cam=-1.1*u+np.array([-.72*u[1],.72*u[0],.68])
  else:
   cam=np.r_[np.array(bb.mean(axis=0)[:2])/95,2.]
  cut=None
 if code in ('H02','H04','H06','H08','H03N') and not second:cut=None
 if code in ('D02','D06') and second:
  prev=[k for k in prev if k.startswith('motor_plate')]
 if code in ('G03','H01','H03','H05','H07') and not second:sc*=.96
 if code=='C04' and not second:prev=['fixed_wet_spool_01','fixed_spool_drive_pin_01']
 if code in ('F02','F04') and second:cam=[1.,.35,-1.35]
 if code in ('B02','B11','B05','B06','C06','C07','C08') and second:cut=.26*size
 if code=='A12' and second:
  cam=[-.65,.2,-1.9];cut=8.
 if code=='G08' and second:
  cam=[.48,-.36,2.2];cut=7.
 if code=='G02' and second:
  cam=[.9,.6,1.8];cut=4.
 if du and second and abs(u[2])>.9:
  cam=[-.43,.46,1.15];cut=6.;sc*=1.22
 if du and second and abs(u[2])<.9:
  cut=6.;sc*=1.22
 if code=='C04':
  if second:sc*=.84
  window={'continuous_tendon_01':(0.,27.)}
 img,proj=render(cfg,[k for k in prev if k not in now]+now,cam,w,h,center,sc,cut=cut,active=now,shifts=shifts,window=window)
 if code=='C00':
  a=np.array([110.,-1.20,19.55])
  if second:
   q=proj(a+[-7.35,0.,0.]);arrow(img,q+[-160,-115],q,13)
  else:
   q=proj(a+[7.35,0.,0.]);arrow(img,q+[-135,-155],q,13)
 if code=='C04' and second:
  arrow(img,proj([107.,0.,2.5]),proj([94.2,0.,2.5]),11)
 if not bench and code not in ('C04','H09') and span>0:
  hook=ctr.copy()
  if code in ('A03','A05','A06','A08','A12','B04','B13','B15','B17','C10','D04','D08','D10','D11','D13','E05','E07','F14','G08'):
   xx,tt=mesh(cfg,now[0]);mid=np.array([w*.5,h*.5])
   chosen=xx[np.argmin(np.sum((xx-ctr)**2,axis=1))]
   near=xx[np.linalg.norm(xx-chosen,axis=1)<10.]
   if len(near):hook=(near.min(axis=0)+near.max(axis=0))*.5
  a=proj(hook-u*span);b=proj(hook);v=unit(b-a)
  reach=min(np.linalg.norm(a-b)*.72,240.)
  if reach<72.:reach=82.
  if np.all(b>[16.,16.]) and np.all(b<[w-16.,h-16.]):
   arrow(img,b-v*reach,b,12)
 img.save(path)
def page(cfg,r,force=False):
 folder=ALBUM/cfg;folder.mkdir(exist_ok=True,parents=True)
 for tag in ['1','2','3']:
  p=folder/(r['code']+'_'+tag+'.png')
  if p.exists() and not force and p.stat().st_mtime>max(Path(__file__).stat().st_mtime,(TMP/'manualmesh'/cfg/'index.json').stat().st_mtime):continue
  if tag=='3':overall(cfg,r,p)
  else:detail(cfg,r,tag=='2',p)
def run():
 for cfg in CONFIGS:
  start=time.time();ls=build(cfg)
  for i,r in enumerate(ls):
   if len(sys.argv)>1:
    if r['code'] not in sys.argv[1:]:continue
   elif cfg==CONFIGS[1] and r['code'][0] not in ['D','H','J','A']:continue
   page(cfg,r,len(sys.argv)>1)
   debug(cfg,i,r['code'],round(time.time()-start,2))
if __name__=='__main__':run()
