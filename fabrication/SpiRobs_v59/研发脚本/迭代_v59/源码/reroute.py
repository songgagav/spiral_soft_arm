from servicefinal import *
from fullwire import *
from access58 import service_probes
from toolwire import alltools
if __name__=='__main__':
 motorstudy(CONFIGS[1],3)
 matching(CONFIGS[1])
 for cfg in CONFIGS:lay(cfg)
 innerlay(CONFIGS[0])
 for cfg in CONFIGS:
  C,W=combine(cfg)
  check_all(cfg,final(cfg),C,W,'总线束')
  service_probes(cfg)
  alltools(cfg)
