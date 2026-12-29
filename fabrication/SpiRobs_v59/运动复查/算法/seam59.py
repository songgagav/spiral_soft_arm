from coupling59 import *
from geom import TMP,cq,V,debug
from model import final
import trimesh as tm, manifold3d as md
def cut(c):
 j=CFG.index(c)
 origins=[[136.15238050564,276.57975145877,397.442507727025],[180.933643395,362.06766183504,572.55157621286,783.76879550728]][j]
 Q=final(c)
 out=[]
 for i,z in enumerate(origins):
  slab=cq.Solid.makeBox(120,120,60,V(-60,-60,z-30))
  for n in (i+1,i+2):
   q=Q[f'arm_module_arm_segment_{n:02d}'].intersect(slab).translate((0.,0.,-z))
   x,y=q.tessellate(.008,.045)
   m=tm.Trimesh([v.toTuple() for v in x],y)
   m.update_faces(m.nondegenerate_faces(height=1e-7)); m.remove_unreferenced_vertices()
   if not m.is_volume:m.fill_holes()
   debug(c,i,n,len(y),m.is_volume,round(m.volume/q.Volume(),6))
   assert m.is_volume and abs(m.volume/q.Volume()-1)<.0015
   np.savez_compressed(TMP/f'seam{j}_{i}_{n}.npz',v=m.vertices,f=m.faces,z=z)
def parts(c):
 p=[]
 for i in range(3+CFG.index(c)):
  pair=[]
  for n in (i+1,i+2):
   with np.load(TMP/f'seam{CFG.index(c)}_{i}_{n}.npz') as x:
    m=md.Manifold(md.Mesh64(x['v'].astype('d'),x['f'].astype('uint64')))
    assert m.volume()>0
    pair.append(m)
  p.append(pair)
 return p
def overlaps(p,r,q,frame):
 out=[]
 for i,(a,b) in enumerate(p):
  M=r[frame,i]@r[frame,i+1].T
  x=q[frame,i+1]-q[frame,i]-r[frame,i,2]*(q[0,i+1,2]-q[0,i,2])
  m=b.transform(np.column_stack([M,r[frame,i]@x]))
  out.append(max(0.,(a^m).volume()))
 return out
if __name__=='__main__':
 for c in CFG:
  if '--short' in sys.argv and c!=CFG[0] or '--long' in sys.argv and c!=CFG[1]:continue
  if '--make' in sys.argv:cut(c)
  m=parts(c)
  if '--make' in sys.argv:
   a,b,rr,qq,*_=pose(*load(c,'DA',True,True)[::2])
   for z in [0,25,50,75,100]:debug(z,np.round(overlaps(m,rr,qq,z),3))
   continue
  for k in CMD:
   _,_,rr,qq,*_=pose(*load(c,k,True,'--dev' in sys.argv)[::2])
   table=np.array([overlaps(m,rr,qq,f) for f in range(101)])
   debug(c,k,table.max(axis=0).round(3))
   if '--dev' not in sys.argv:
    dest=D/'接口相交'/c
    dest.mkdir(exist_ok=True,parents=True)
    np.savetxt(dest/(k+'.csv'),np.column_stack([T,table]),delimiter=',',header='time_s,'+','.join('J%d_mm3'%(v+1) for v in range(len(m))),comments='',fmt='%.10g')

