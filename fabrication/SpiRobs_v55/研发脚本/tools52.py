from cache52 import *
from render52 import clip_triangles, raster
from PIL import Image,ImageDraw,ImageFont
cfg='M2006_544mm';P=load(cfg)
audit=json.loads((W/(cfg+'_plan43.json')).read_text(encoding='utf8'))
row=next(r for r in audit if r['title']=='锁住轴封载架');d=row['details'][0];n=d['name'];s=P[n].Solids()[0];u=np.array(d['axis'])
bit,handle,grip=proxy(s,u,'tool');parts=[(s,(244,142,54)),(bit,(110,87,190)),(handle,(110,87,190)),(grip,(109,171,208))]
bb=box(cq.Compound.makeCompound([x for x,c in parts]));lo=bb[:3]-8;hi=bb[3:]+8
cam=np.array([1.,-1.,1.1]);cam/=np.linalg.norm(cam);right=np.cross([0,0,1],cam);right/=np.linalg.norm(right);basis=np.array([right,np.cross(cam,right),cam]).T
center=np.array(s.Center().toTuple());planes=[(np.eye(3)[j],hi[j]) for j in range(3)]+[(-np.eye(3)[j],-lo[j]) for j in range(3)]+[(cam,float(center@cam)+3)]
def tess(s):
 v,f=s.tessellate(.18);return np.array([p.toTuple() for p in v])[np.array(f)]
bg=[]
for on in [n for r in audit if r['number']<=9 or r['number'] in (27,28) for n in r['parts'] if n in P]:
 if not intersects(box(P[on]),np.r_[lo,hi]):continue
 t=clip_triangles(tess(P[on]),planes)
 if len(t):bg.append((t,(96,156,160)))
objs=[(tess(o),c) for o,c in parts[:-1]];gripmesh=tess(grip);allts=np.concatenate([t@basis for t,c in bg+objs]+[gripmesh@basis]);mn=allts[:,:,:2].min(axis=(0,1));mx=allts[:,:,:2].max(axis=(0,1));w,h=820,540
scale=min((w-40)/(mx[0]-mn[0]),(h-40)/(mx[1]-mn[1]));xy=[];depth=[];cols=[]
for t,col in bg+objs:
 nrm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ln=np.linalg.norm(nrm,axis=1);ok=ln>1e-9;t=t[ok];nrm=nrm[ok]/ln[ok,None];q=t@basis
 shade=.48+.52*np.abs(nrm@np.array([-.3,-.4,.866]));cols.append(np.clip(shade[:,None]*np.array(col),0,255).astype('uint8'))
 p=(q[:,:,:2]-(mn+mx)/2)*scale;p[:,:,0]+=w/2;p[:,:,1]=h/2-p[:,:,1];xy.append(p);depth.append(q[:,:,2])
im=Image.fromarray(raster(np.concatenate(xy),np.concatenate(depth),np.concatenate(cols),w,h))
from scipy.spatial import ConvexHull
q=(gripmesh.reshape((-1,3))@basis)[:,:2];q=(q-(mn+mx)/2)*scale;q[:,0]+=w/2;q[:,1]=h/2-q[:,1]
hull=ConvexHull(q);poly=[tuple(p) for p in q[hull.vertices]]
overlay=Image.new('RGBA',im.size);d=ImageDraw.Draw(overlay);d.polygon(poly,fill=(109,171,208,45),outline=(62,126,170,220),width=3)
im=Image.alpha_composite(im.convert('RGBA'),overlay).convert('RGB')
im.save(R/'assembly_arm_base_review/manual_v52/工具包络示例.png')

