from lidroute import *
def combine(cfg):
 C,W=full_outer(cfg)
 W2=internal()
 for k,d in W2.items():
  if k.endswith('内'):
   key=k[:-1];w=W[key];a=np.array(d['p'])[::-1];b=w['p']
   assert np.linalg.norm(a[-1]-b[0])<.01
   w['p']=np.vstack([a[:-1],b])
  else:W[k]=d
 C.update(sockets())
 states=read(TMP/'底盖降落线样.json')
 for k,v in states['0_0'].items():
  W[k]=dict(p=np.array(v['p']),r=v['r'],group=k,ports=[None,k+'插口'])
 return C,W
if __name__=='__main__':
 innerlay(CONFIGS[0])
 for cfg in CONFIGS:
  C,W=combine(cfg)
  check_all(cfg,final(cfg),C,W,'总线束')
