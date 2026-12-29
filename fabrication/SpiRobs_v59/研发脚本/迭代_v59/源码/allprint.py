import print58
from pinprint58 import *
if __name__=='__main__':
 import traceback
 print58.run('reuse' not in sys.argv)
 report={}
 for i in [28,26,27,23,24]:
  report[i]=assess(i)
  write(D/'P0复查/锁销横孔试穿.json',report)
 from shortpin import extra
 write(D/'P0复查/短臂方母和锁销.json',extra())
 for k,y in report.items():debug('PIN_SUPPORT',k,sum(r['成形'].get('支撑',{}).get('疑点线段',0) for r in y.values()))
