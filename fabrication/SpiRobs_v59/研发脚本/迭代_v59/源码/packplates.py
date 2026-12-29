from parts import *
import trimesh as tm,math,shutil,itertools
from scipy.spatial import ConvexHull,cKDTree
from scipy.spatial.transform import Rotation
PREFIX=OUT/'打印盘'
CACHE=TMP/'partsmesh';CACHE.mkdir(exist_ok=True)
def mesh(s,name):
 v,f=s.tessellate(.025,.08);m=tm.Trimesh(np.array([p.toTuple() for p in v]),f)
 m.update_faces(m.nondegenerate_faces(height=1e-7));m.remove_unreferenced_vertices()
 if not m.is_volume:
  debug('bad mesh',name,m.is_watertight,m.is_winding_consistent)
  if name=='臂根上压环':
   sc=tm.load(BASE/'打印盘'/'01_通用'/'刚性_03.3mf',force='scene')
   m=next(iter(sc.geometry.values())).copy()
  else:
   m.fill_holes()
 if not m.is_volume:raise RuntimeError(name+' not watertight')
 assert abs(m.volume/s.Volume()-1)<.007,(name,m.volume,s.Volume())
 return m
def standard(m):return m.apply_translation(-m.bounds[0])
def turned(m,x=0,y=0,z=0,az=0):
 q=m.copy()
 mat=np.eye(4)
 mat[:3,:3]=Rotation.from_euler('xyz',[x,y,z],degrees=True).as_matrix()@Rotation.from_euler('z',az,degrees=True).as_matrix()
 q.apply_transform(mat)
 return standard(q)
def margin(m):
 p=m.vertices[m.vertices[:,2]<m.bounds[0,2]+.2001,:2]
 try:
  g=ConvexHull(p).equations;v=-(g[:,:2]@m.center_mass[:2]+g[:,2]).max()
  return float(round(v,3))
 except:return -999
class Plate:
 def __init__(self,folder,title):
  self.path=PREFIX/folder/(title+'.3mf');self.parts={}
 def put(self,name,m,x,y):
  q=standard(m.copy());q.apply_translation([x,y,0]);self.parts[name]=q
  return self
 def export(self):
  sc=tm.Scene()
  for n,v in self.parts.items():
   sc.add_geometry(v,geom_name=n,node_name=n)
   if margin(v)<1.95:debug('margin',self.path.stem,n,margin(v))
  if sc.bounds[0,:2].min()<5. or sc.bounds[1,:2].max()>251.:debug('bounds',self.path.stem,sc.bounds.round(2))
  self.path.parent.mkdir(exist_ok=True,parents=True)
  sc.export(str(self.path));return self.path
def gather(cfg):
 p=final(cfg);items=listing(cfg,p);out={}
 for name,(k,i,v) in items.items():
  if F not in name or '机械臂模块' in name:continue
  if cfg==CONFIGS[1] and '通用' in name:continue
  n=Path(name).stem
  key=(cfg[:5] if '通用' not in name else 'common')+'_'+n
  path=CACHE/(key+'.npz')
  import hashlib,io
  buf=io.BytesIO()
  v.exportBrep(buf)
  stamp=hashlib.sha256(buf.getvalue()).hexdigest()
  if path.exists():
   with np.load(path) as f:
    if 'stamp' in f and str(f['stamp'])==stamp and abs(float(f['vol'])-v.Volume())<1e-5:
     out[n]=tm.Trimesh(f['v'],f['f'],process=False);continue
  q=mesh(v,n);out[n]=q
  np.savez_compressed(path,v=q.vertices,f=q.faces,vol=v.Volume(),stamp=stamp)
 return out
def common(G):
 names=set()
 def add(p,n,xx,yy,**kw):
  names.add(n);m=turned(G[n],**kw);p.put(n,m,xx,yy)
 p=Plate(C,'通用_01_防护件与绕线件')
 add(p,'臂根六边形防护件',43,10,x=180,z=-15)
 for i in range(3):
  add(p,f'光筒线盘 {i+1:02d}',132+i*39,218,az=-120*i,x=90)
  add(p,f'固定导向块 {i+1:02d}',22+i*36,224,az=-120*i,y=-90)
 p.export()
 p=Plate(C,'通用_02_适配环与电芯架')
 add(p,'臂根下适配环',8,34)
 add(p,'4S 电芯支架',198,44)
 p.export()
 p=Plate(C,'通用_03_压环与检修盖')
 add(p,'臂根上压环',8,33)
 for i in range(3):add(p,f'主动轮检修盖 {i+1:02d}',201,24+i*73)
 p.export()
 p=Plate(C,'通用_04_接收座');add(p,'臂根接收座',39,39);p.export()
 p=Plate(C,'通用_05_底盖与载架')
 add(p,'底盖与电气载架一体件',53,53)
 p.export()
 p=Plate(C,'通用_06_一体电气仓')
 add(p,'一体电气仓',53,53,x=180)
 p.export()
 return names
def module(cfg,G):
 m=cfg[:5];big=m=='M3508';folder=E/m
 used=set()
 def add(p,n,xx,yy,**kw):
  assert n not in used,n
  used.add(n);q=turned(G[n],**kw)
  p.put(n,q,xx,yy)
 for i in range(1,4):
  p=Plate(folder,f'{m}_0{i}_扇区{i}')
  for s,xx in [('上',15 if big else 38),('下',143 if big else 148)]:
   n=f'{m} 扇区{i} '+s
   rot=9 if big else 0
   q=turned(G[n],az=-120*(i-1)+rot)
   if i==1:debug('sector',m,s,q.extents,margin(q))
   add(p,n,xx,(256-q.extents[1])/2,az=-120*(i-1)+rot)
  p.export()
 p=Plate(folder,m+'_04_端面电机左板')
 add(p,m+' 端面电机左板',29 if big else 54,18 if big else 9,az=45 if big else 0);p.export()
 p=Plate(folder,m+'_05_端面电机右板与轴承盖')
 add(p,m+' 端面电机右板',36,18)
 for i in range(3):add(p,'内侧轴承端盖 %02d'%(i+1),194,37+71*i,az=-120*i,x=90)
 p.export()
 p=Plate(folder,m+'_06_下罩板六件')
 for i in range(6):
  n=f'下罩板 {i+1:02d}';add(p,n,38 if big else 45,17+i*40,az=60-i*60,x=180)
 p.export()
 for idx in [0,1]:
  p=Plate(folder,m+('_07_上罩板单号与侧桥片' if idx==0 else '_08_上罩板双号与上桥片'))
  for i,angle in enumerate([60,180,300]):
   add(p,f'上罩板 {1+2*i+idx:02d}',39 if big else 45,(9.5+68.7*i if big and idx==0 else 16+i*62),az=60-60*idx-120*i)
   if idx==0:add(p,f'{m} 侧桥片 {angle}',45+67*i,216 if big else 208,az=180-angle,y=-90)
   else:add(p,f'{m} 上桥片 {angle}',51+67*i,207,az=180-angle)
  p.export()
 return used
def build():
 for cfg in CONFIGS:
  g=gather(cfg);covered=set()
  if cfg==CONFIGS[0]:covered|=common(g)
  covered|=module(cfg,g)
  debug('covered',cfg,len(covered),'missing',set(g)-covered)
  assert set(g)==covered
 def scene(f):
  sc=tm.load(f,force='scene')
  return {n:sc.geometry[n].copy().apply_transform(tr) for tr,n in (sc.graph[node] for node in sc.graph.nodes_geometry)}
 for arm in ['544mm','1000mm']:
  root=BASE/'打印盘'/A3/arm
  items={}
  for f in root.glob('*.3mf'):
   for n,q in scene(f).items():
    j=int(n[-2:]) if '柔性臂段' in n else (5 if arm=='1000mm' else 4)
    items[j]=q
  assert len(items)==(5 if arm=='1000mm' else 4)
  from armmesh58 import armset
  armset(CONFIGS[0 if arm=='544mm' else 1],items)
  folder=A3/arm
  p=Plate(folder,'TPU_01')
  if arm=='1000mm':
   p.put('柔性臂段 01',items[1],8,39)
   p.put('柔性臂段 04',items[4],198,36)
  else:
   p.put('柔性臂段 01',items[1],38,38)
  p.export()
  p=Plate(folder,'TPU_02')
  p.put('柔性臂段 02',items[2],35,32)
  p.put('柔性臂段 03',items[3],155,34)
  p.put('柔性臂段 %02d'%len(items),items[len(items)],113,164)
  p.export()
  lock=next((BASE/'打印盘').glob(arm+'*横放*.3mf'))
  shutil.copyfile(lock,PREFIX/folder/lock.name)
 for f in (BASE/'首件试片').glob('*.3mf'):
  p=Plate(Path('../首件试片'),f.stem)
  for n,v in scene(f).items():
   x,y=v.bounds[0,:2]
   if '卡爪' in n:v=turned(v,x=90)
   if n=='C610':
    from escplate import placed
    mod=final(CONFIGS[0])['motor_plate_split_2']
    tile=mod.intersect(placed(block(-15,-27,-29,30,57,37),0)).fuse(placed(block(-15,-27,-27.5,30,57,2.),0))
    assert tile.isValid() and len(tile.Solids())==1
    v=turned(mesh(tile,n),az=19.1)
   if n=='C620':
    from escfit import clip_to
    pp=legacy_final(CONFIGS[1]);mod=final(CONFIGS[1])['motor_plate_split_2']
    fn=lambda q:clip_to(q,True,0,pp)
    tile=mod.intersect(fn(block(-15.4,-5.,-29,30.8,19.,60.))).fuse(fn(block(-16,-5.6,26.25,32.,20.6,3.).cut(block(-7.5,-.85,26.,15.,17.,4.))))
    debug('C620 test',box(tile),tile.isValid(),len(tile.Solids()))
    assert tile.isValid() and len(tile.Solids())==1
    v=turned(mesh(tile,n),az=-92.230803)
    x=103
   p.put(n,v,x,y)
  if '刚性' in f.stem:
   a=final(CONFIGS[0])
   p.put('光筒线盘 试配备件',turned(mesh(a['fixed_wet_spool_01'],'盘'),x=90),132,218)
   p.put('固定导向块 试配备件',turned(mesh(a['fixed_tendon_guide_01'],'导向'),y=-90),22,224)
   holder=a['frame_sector_1_upper'].intersect(cyl([110,-29,-38],ez,12.47,24.3))
   assert len(holder.Solids())==1 and holder.isValid()
   p.put('输入轴承座试片',mesh(holder,'试座'),185,121)
  elif 'TPU' in f.stem:
   from land import label
   cfg=CONFIGS[0]
   z=read(TMP/'armfit'/cfg/'index.json')[label(1)]['高度']
   v=cq.Shape.importBrep(str(TMP/'armfit'/cfg/(label(1)+'自由.brep')))
   u=v.intersect(zrot(block(-4.8,-3.,z-3.,9.60,6.,6.),30.))
   assert len(u.Solids())==1 and u.isValid()
   p.put('燕尾横孔止退试片',turned(mesh(u,'试孔'),az=-30.),170.,90.)
  p.export()
if __name__=='__main__':build()
