from cache52 import *
import trimesh
D=R/'试配_v52';Vdir=D/'复核';Vdir.mkdir(exist_ok=True)
ref=trimesh.load(next(Path('参考文件/OpenSpiRobs').rglob('三缆*.STL')))
ref.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,1,0]));ref.apply_translation([0,0,-ref.bounds[0,2]])
def sections(m):
 from scipy.signal import find_peaks
 from trimesh.intersections import mesh_multiplane
 z=np.arange(m.bounds[0,2]+.125,m.bounds[1,2],.25)
 # horizontal section area via oriented triangulation
 v=m.triangles;lo=v[:,:,2].min(1);hi=v[:,:,2].max(1);x=[]
 for h in z:
  idx=(lo<h)&(hi>h);t=v[idx];a,b=np.where((t[:,:,2]<h)!=(np.roll(t[:,:,2],-1,axis=1)<h));p=t[a,b];q=t[a,(b+1)%3];r=p+(q-p)*((h-p[:,2])/(q[:,2]-p[:,2]))[:,None];sg=np.sign(q[:,2]-p[:,2]);area=abs(np.sum(sg[::2]*(r[::2,0]*r[1::2,1]-r[1::2,0]*r[::2,1]))*.5)
  x.append(area)
 return np.c_[z,x]
a=sections(ref);np.savetxt(Vdir/'三缆参考截面.csv',a,delimiter=',',header='z_mm,area_mm2')
for cfg in ['M2006_544mm','M3508_1000mm']:
 P=load(cfg);data=[];holes=[]
 for n,s in sorted(P.items()):
  if not n.startswith('arm_module_arm_segment'):continue
  v,f=s.tessellate(.05,.14);m=trimesh.Trimesh([p.toTuple() for p in v],f);a=sections(m);data.extend([[*t,int(n[-1])] for t in a])
  for face in s.Faces():
   if face.geomType()=='CYLINDER' and abs(face._geomAdaptor().Cylinder().Radius()-.4)<.001:
    holes.append([n,round(face.Center().z,4),round(face.Center().x,4),round(face.Center().y,4)])
  for j in ['01','02','03']:
   print(cfg,n,j,hit_volume(s,P['continuous_tendon_'+j]),flush=True)
 np.savetxt(Vdir/(cfg+'截面.csv'),data,delimiter=',',header='z_mm,area_mm2,segment')
 (Vdir/(cfg+'孔位.json')).write_text(json.dumps(holes))
