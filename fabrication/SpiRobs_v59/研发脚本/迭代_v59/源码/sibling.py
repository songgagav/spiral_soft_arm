from entry import *
def run(cfg):
 out={};flow={}
 for r in build(cfg):
  code=r['code']
  # A merged bench moves as one unit. Fasteners belonging to the same ordered group follow one another.
  if r['merge'] or len(r['now'])<2 or r['mode']=='tendon':continue
  groups=[[k]for k in r['now']]
  if code in ['D03','D07']:
   groups=[[k for k in r['now']if k.endswith(n)] for n in ['01','02','03']]
   groups=[v for v in groups if v]
  if code.startswith('F') and code!='F02':groups=[r['now']]
  if code=='F02':groups=[r['now']]
  if code in ['D11']:groups=[r['now']]
  prior=[];q=out[code]={};flow[code]=groups
  for g in groups:
   for k in g:
    def view(n):
     p,t=mesh(cfg,n)
     if n==k and code=='B07':
      ang=math.radians(120*(int(n[-2:])-1));p=p+np.array([.50*math.sin(ang),-.50*math.cos(ang),0.])
     return p,t
    q[k]=blockages(view,k,prior,r['axes'][k],.055)
    if q[k]:debug(cfg,code,k,[(v['obstacle'],v['area'],v['d'])for v in q[k]])
   prior.extend(g)
  assert set(prior)==set(r['now']),(code,prior,r['now'])
 write(D/'P0复查'/(cfg+'同工序分件进场.json'),dict(子组=flow,投影=out))
 debug(cfg,len(out),sum(len(m)for m in out.values()))
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
