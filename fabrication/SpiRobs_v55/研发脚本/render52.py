from cache52 import *
from PIL import Image,ImageDraw,ImageFont
from numba import njit
import ast
import shutil
OUT=R/'assembly_arm_base_review/manual_v52';OUT.mkdir(exist_ok=True)
src=R/'assembly_arm_base_review/render_v29.py'
tree=ast.parse(src.read_text(encoding='utf8'))
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='raster')
exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),'exec'))
FONT=ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',24)
def mesh(s):
 v,f=s.tessellate(.22);return np.array([p.toTuple() for p in v]),np.array(f)
def clip_triangles(t,planes):
 # Clip crossing triangles exactly, so cutaway views have no long spikes.
 for normal,limit in planes:
  if not len(t):break
  d=t@normal-limit;inside=d<=1e-8;whole=inside.all(axis=1);cross=inside.any(axis=1)&~whole
  extra=[]
  for tri,ds in zip(t[cross],d[cross]):
   poly=[]
   for j in range(3):
    a,b=tri[j-1],tri[j];da,db=ds[j-1],ds[j]
    if (da<=0)!=(db<=0):poly.append(a+(b-a)*da/(da-db))
    if db<=0:poly.append(b)
   for j in range(1,len(poly)-1):extra.append([poly[0],poly[j],poly[j+1]])
  t=np.concatenate([t[whole],np.array(extra).reshape((-1,3,3))])
 return t
def run(cfg,variant=False):
 P=load(cfg);P['v25_bottom_lid_with_M28_recess']=cq.Shape.importBrep(str(R/'试配_v52/lid.brep'));cache=OUT/cfg;cache.mkdir(exist_ok=True);meshcache=R/'assembly_arm_base_review/manual_v52'/cfg;meshcache.mkdir(exist_ok=True);M={}
 auditfile=W/(cfg+'_plan43.json')
 audit={r['number']:r for r in json.loads(auditfile.read_text(encoding='utf8'))} if auditfile.exists() else {}
 olddir=R/'assembly_arm_base_review/manual_v31c'/cfg
 oldindex={r['title']:r['number'] for r in json.loads((olddir/'目录.json').read_text(encoding='utf8'))} if (olddir/'目录.json').exists() else {}
 changed={'放置电气仓','安装电芯支架','装入四个电芯','电芯组件入仓','安装 M12 接口','安装 M28 前装母座','安装主控板','安装底盖板卡','合上电气底盖','电机与电气组件入座','安装径向接口套'}
 for n,s in P.items():
  path=meshcache/(n+'.npz')
  if path.exists():
   with np.load(path) as f:M[n]=(f['v'],f['f'])
  else:
   v,f=mesh(s);M[n]=(v,f);np.savez_compressed(path,v=v,f=f)
 rows=[];base=set();motor=set();elec=set();lid=set();gear=set()
 for i,r in audit.items():
  names=[n for n in r['parts'] if n in P];context=base
  if 10<=i<=19:context=elec
  if i in (14,15,17,18):
   lid.add('v25_bottom_lid_with_M28_recess');context=lid
  if i==19:names+=audit[14]['parts']+audit[15]['parts']+['pad_'+str(j) for j in range(1,9)]
  if 20<=i<=26:context=motor
  if i==48:names+=['pad_'+str(j) for j in range(1,9)]
  if i==36:names+=sorted(n for n in P if n.startswith('M3x8_stop'))
  if i==45:context={n for n in P if n.startswith('output_cartridge_cage')}
  if i==27:context={n for n in P if n.startswith('drive_seal_carrier')}
  if i==28:names+=audit[27]['parts']
  rows.append((r,names,sorted(context-set(names)),lambda n:np.array([0.,0.,1.])))
  context.update(names)
 for i,(step,names,context,axis) in enumerate(rows,1):
  if not names or i in (21,22,23):continue
  if variant and step['scope'] not in ('臂体','电机台架','集成','传动','基座集成') and not step['title'].startswith(('基座','合装中央','放入中央','装桥接','固定桥臂','固定半箍','合上基座','安装上桥','安装侧桥')):continue
  target=cache/(f'{i:02d}.png');stamp=cache/(f'{i:02d}.axes.json')
  chosen={d['name']:d['axis'] for d in audit.get(i,{}).get('details',[]) if 'axis' in d}
  if i==26:chosen={n:[0,0,1] for n in names}
  sig=json.dumps(chosen,sort_keys=True)
  if target.exists() and stamp.exists() and stamp.read_text(encoding='utf8')==sig:continue
  oi=oldindex.get(step['title'])
  if False and step['title'] not in changed:
   oldimg=olddir/(f'{oi:02d}.png');oldstamp=olddir/(f'{oi:02d}.axes.json')
   if False and oldimg.exists() and oldstamp.exists() and oldstamp.read_text(encoding='utf8')==sig:
    shutil.copy2(oldimg,target);stamp.write_text(sig,encoding='utf8');continue
  scope=step['scope'];items=[];offsets={}
  if len(names)>1 and scope not in ('集成','电气合装','电芯合装','穿线') and step['title'] not in ('基座下扇区上工装','合装中央壳与下框'):
   first=box(P[names[0]]);center=(first[:3]+first[3:])/2
   nearby=[n for n in names if np.linalg.norm((box(P[n])[:3]+box(P[n])[3:])/2-center)<25]
   names=nearby or names[:1]
  for n in names:
   u=np.array(chosen[n],float) if n in chosen else scene_axis(n,P,axis,scope);b=box(P[n]);extent=max(b[3:]-b[:3]);dist=45 if scope in ('集成','电气合装','电芯合装') else min(25,max(8,extent*.15))
   offsets[n]=-u*dist
  focus=names
  if scope=='穿线':
   focus=[n for n in P if n.startswith('fixed_wet_spool' if '绕线' in step['title'] else 'arm_module_arm_segment_')]
   if '梢端' in step['title']:focus=[max(focus,key=lambda n:box(P[n])[5])]
  bb=np.array([box(P[n]) for n in focus]);lo=bb[:,:3].min(axis=0);hi=bb[:,3:].max(axis=0)
  pad=max(8.,min(22.,float(np.max(hi-lo))*.08));cliplo=lo-pad;cliphi=hi+pad
  cam=np.array([1.,-1.,1.1]);
  if scope in ('集成','电气合装','电芯合装'):cam=np.array([1.,-1.,-.9])
  cam/=np.linalg.norm(cam)
  planes=[(np.eye(3)[j],cliphi[j]) for j in range(3)]+[(-np.eye(3)[j],-cliplo[j]) for j in range(3)]
  planes.append((cam,float(((lo+hi)/2)@cam)+max(2.,float(np.max(hi-lo))*.12)))
  def triangles(n,delta=None,clip=False):
   v,f=M[n];t=v[f]
   if clip:
    t=clip_triangles(t,planes)
   if delta is not None:t=t+delta
   return t
  bg=[triangles(n,clip=True) for n in context if n in M and intersects(box(P[n]),np.r_[cliplo,cliphi])]
  bg=[(t,(96,156,160)) for t in bg if len(t)]
  now=[(triangles(n,clip=scope=='穿线'),(244,142,54) if not n.startswith(('continuous_tendon','tip_tendon_exit')) else (62,99,208)) for n in names]
  before=[(triangles(n,offsets[n]),(244,142,54)) for n in names]
  if scope=='穿线':before=[]
  if step['title']=='装桥接半箍':
   before=[]
   for piece in P[names[0]].Solids():
    v,f=mesh(piece);before.append((v[f]+np.sign(piece.Center().y)*np.array([-10,17.3205,0]),(244,142,54)))
  right=np.cross([0,0,1],cam);right/=np.linalg.norm(right);up=np.cross(cam,right);basis=np.array([right,up,cam]).T
  allts=[t@basis for t,c in bg+now+before if len(t)]
  if not allts:continue
  mn=np.min([t[:,:,:2].min(axis=(0,1)) for t in allts],axis=0);mx=np.max([t[:,:,:2].max(axis=(0,1)) for t in allts],axis=0)
  w,h=820,540;scale=min((w-45)/max(1,mx[0]-mn[0]),(h-45)/max(1,mx[1]-mn[1]))
  def paint(items):
   xy=[];depth=[];cols=[]
   for t,color in items:
    if not len(t):continue
    normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(normals,axis=1);ok=l>1e-9
    t=t[ok];normals=normals[ok]/l[ok,None];q=t@basis
    shade=.48+.52*np.abs(normals@np.array([-.3,-.4,.866]));cols.append(np.clip(shade[:,None]*np.array(color),0,255).astype('uint8'))
    p=(q[:,:,:2]-(mn+mx)/2)*scale;p[:,:,0]+=w/2;p[:,:,1]=h/2-p[:,:,1];xy.append(p);depth.append(q[:,:,2])
   return Image.fromarray(raster(np.concatenate(xy),np.concatenate(depth),np.concatenate(cols),w,h))
  im=Image.new('RGB',(1660,592),(247,249,250));d=ImageDraw.Draw(im)
  im.paste(paint(bg+before),(0,48));im.paste(paint(bg+now),(840,48));d.text((20,9),'起始位置示意 · 局部剖视',font=FONT,fill='#18374a');d.text((860,9),'到位位置 · 局部剖视',font=FONT,fill='#18374a')
  d.line((829,0,829,590),fill='#a8b9c1',width=2);im.save(target);stamp.write_text(sig,encoding='utf8')
  if i%10==0:print(cfg,'图',i,'/',len(rows),flush=True)
 (cache/'目录.json').write_text(json.dumps([{'number':i,'title':s['title'],'scope':s['scope'],'names':n} for i,(s,n,c,a) in enumerate(rows,1)],ensure_ascii=False,indent=2),encoding='utf8')
 print(cfg,'图完成',flush=True)
if __name__=='__main__':
 for cfg in sys.argv[1:] or ['M2006_544mm','M3508_1000mm']:run(cfg,cfg!='M2006_544mm')
