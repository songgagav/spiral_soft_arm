from section58 import *
from entry import mesh
s=(D/'源码/section58.py').read_text(encoding='utf-8-sig')
s=s[s.index('def render'):s.index('if __name__')].replace('q=final(c);','').replace("   draw.line([point","   draw.line([point")
s=s[:s.index('  v=q[key]')]+"""  vv,ff=mesh(c,key)
  a=np.deg2rad(-30.);r=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
  b=tm.Trimesh(vertices=vv@r-[0.,0.,z],faces=ff,process=False)
"""+s[s.index('  for pts in tm.'):]
exec(s.replace('schnitt','quick'))
for cfg,i in zip(CONFIGS,[3,4]):render(cfg,i)
