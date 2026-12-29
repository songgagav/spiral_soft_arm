from entry import *
cfg=CONFIGS[0];r=next(s for s in build(cfg) if s['code']=='B07');k=r['now'][0];u=r['axes'][k]
for rot in range(-18,19,2):
 a=np.deg2rad(rot)
 v,t=mesh(cfg,k);o=np.array([110.,-29.,0.])
 xx=(v-o)@np.array([[np.cos(a),np.sin(a),0.],[-np.sin(a),np.cos(a),0.],[0.,0.,1.]])+o
 options=[]
 for dy in np.arange(0.,.71,.05):
  trans=[0,-dy,0]
  def mm(n):return (xx+trans,t) if n==k else mesh(cfg,n)
  obs=blockages(mm,k,[n for n in r['prev'] if (n=='frame_sector_1_upper' or n.endswith('_01'))],u,.04)
  if not obs:options.append(round(float(dy),3))
 debug(rot,round(xx[:,1].max(),4),options)
