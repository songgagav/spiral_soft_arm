from parts import *
from order import build
from collections import Counter,defaultdict
def gather():
 ref=read(LOG/'独立零件核对.json');out={};total=set()
 for cfg in CONFIGS:
  ledger={};p=final(cfg);ls=listing(cfg,p,ledger);steps=build(cfg)
  seq={k:r['code'] for r in steps if not r['merge'] for k in r['now']}
  assert set(ledger)==set(seq)==set(p)
  dic={k:dict(文件=v,工序=seq[k],数量=int(c))for k,(v,c) in ledger.items()}
  plug=next(k for k,v in ref.items() if v['key']=='external_plug')
  dic['external_plug']=dict(文件=plug,工序='F14',数量=1);out[cfg]=dic
  cnt=Counter()
  for k,v in dic.items():cnt[v['文件']]+=v['数量'];total.add(v['文件'])
  print(cfg,len(dic),'model type',len(cnt),'units',sum(cnt.values()))
  print(' '.join(Path(n).stem+'×'+str(c)for n,c in cnt.items() if c>1))
  print({typ:sum(c for n,c in cnt.items() if typ==Path(n).parent.name)for typ in [F,N,B]})
  assert sum(v for n,v in cnt.items() if 'M3×10' in n)==62
  assert sum(v for n,v in cnt.items() if 'M3×12' in n)==18
 assert set(ref)==total=={str(p.relative_to(FP))for p in FP.rglob('*.step')},(total-set(ref),set(ref)-total)
 write(LOG/'逐件物料映射.json',out)
if __name__=='__main__':gather()
