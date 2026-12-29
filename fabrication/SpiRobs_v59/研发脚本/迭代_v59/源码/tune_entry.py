from entry import *
for cfg in CONFIGS:
 m=lambda k:mesh(cfg,k)
 steps={r['code']:r for r in build(cfg)}
 for code in ['B02','B07','A06','E07','J05','J01']:
  r=steps[code];k=r['now'][0];u=r['axes'][k]
  if code=='J05':k=r['now'][1];u=[0,-.6053,-.796]
  if code=='B02':u=[0,-1,0]
  for dx in ([0,.65,.9,1.,1.5,-1.,-2.] if code in ('B07','J01') else [0,16,20,25] if code=='E07' else [0.]):
   trans=np.array([0,0,0] if not dx else [0,-dx,0] if code=='B07' else [0,dx,0] if code=='E07' else [0,0,dx])
   def mm(n):
    x,t=m(n);return (x+trans if n==k else x),t
   obs=blockages(mm,k,r['prev'],u if not dx or code!='E07' else [0,0,1],.054)
   debug(cfg,code,k,dx,[(a['obstacle'],a['d'],a['area'],a['here'],a['there']) for a in obs][:4])
