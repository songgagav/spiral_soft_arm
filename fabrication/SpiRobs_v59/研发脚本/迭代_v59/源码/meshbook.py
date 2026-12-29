from model import *
MDIR=TMP/'manualmesh';MDIR.mkdir(exist_ok=True)
def cache_mesh(cfg):
 Q=final(cfg);d=MDIR/cfg;d.mkdir(exist_ok=True)
 meta={}
 for i,(k,v) in enumerate(Q.items()):
  if i%30==0:debug(cfg,i,k)
  p=d/(k+'.npz')
  import hashlib,io
  buf=io.BytesIO()
  v.exportBrep(buf)
  a=box(v);meta[k]={'形状摘要':hashlib.sha256(buf.getvalue()).hexdigest(),'bbox':a.round(5).tolist(),'vol':round(v.Volume(),5),'count':len(v.Solids())}
  if p.exists() and (d/'index.json').exists() and read(d/'index.json').get(k)==meta[k]:continue
  coarse=k.startswith(('v27_C610','v30_C620','continuous_tendon','arm_module'))
  verts,faces=v.tessellate(.08 if coarse else .035,.20 if coarse else .16)
  x=np.array([s.toTuple() for s in verts],np.float32);f=np.array(faces,np.int32)
  assert len(f)>0 and np.isfinite(x).all(),k
  np.savez_compressed(p,x=x,f=f)
 write(d/'index.json',meta)
 debug(cfg,len(meta))
if __name__=='__main__':
 for cfg in CONFIGS:cache_mesh(cfg)
