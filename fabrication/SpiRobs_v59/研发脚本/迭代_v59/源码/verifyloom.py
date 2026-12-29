from reroute import *
from packcheck import record
from transit import run as motion
if __name__=='__main__':
 if 'reuse' not in sys.argv:
  for cfg in CONFIGS:lay(cfg)
  innerlay(CONFIGS[0])
 for cfg in CONFIGS:
  C,W=combine(cfg)
  check_all(cfg,final(cfg),C,W,'总线束')
  service_probes(cfg)
  alltools(cfg)
  if 'fast'not in sys.argv:motion(cfg)
 if 'fast'not in sys.argv:record()
