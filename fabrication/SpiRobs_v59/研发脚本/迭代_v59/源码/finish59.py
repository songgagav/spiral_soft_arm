from print58 import *
from pinprint58 import assess as pinverify
from shortpin import extra
from printedfit import main as press
if __name__=='__main__':
 s=read(LOG/'按对象支撑设置.json')
 for i in [27,24,28]:s[plates[i].name+str(i)]=addprops(i)
 write(LOG/'按对象支撑设置.json',s)
 run(False)
 report={i:pinverify(i)for i in [28,26,27,23,24]}
 for i,v in report.items():
  assert not any(r['成形'].get('支撑',{}).get('疑点线段',0)for r in v.values()),i
 write(D/'P0复查/锁销横孔试穿.json',report)
 write(D/'P0复查/短臂方母和锁销.json',extra())
 out=press()
 for k,v in out.items():
  assert sum(not item['止退段']for item in v['各段'])>=2,k
  debug(k,v['侧孔最差相位间隙'])
