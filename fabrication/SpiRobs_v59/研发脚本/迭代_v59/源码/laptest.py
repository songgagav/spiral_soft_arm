from model import *
def bench(cfg,P,right):
 return {n:s for n,s in P.items() if n=='motor_plate_split_'+('2' if right else '1') or n.startswith(('motor_wire_root_','motor_face_screws','removable_motor_','v30_C620','v27_C610')) and (('_01' in n)==right)}
def run(cfg):
 P=final(cfg);left=bench(cfg,P,False);right=bench(cfg,P,True)
 b={k:box(s) for k,s in left.items()}
 debug(cfg,[(k,round(b[k][3],3)) for k in b])
 tests={};steps=np.unique(np.r_[[50,40,30,25,20,16,14,12],np.arange(11.,0,-.5),[.25,.10,.05,.01,0.]])[::-1]
 for dx in steps:
  for name,v in right.items():
   q=v.translate((dx,0,0));h=sweepcheck(q,left,b)
   if h:debug(name,dx,h)
   tests[name+f'横向{dx:.2f}']=h
 fixed={**left,**right};bf={n:box(s) for n,s in fixed.items()}
 for j,nut in enumerate(P['motor_lap_nuts'].Solids()):
  c=np.array(nut.Center().toTuple());o=c-1.2*ez
  for tag,t in [('上方螺母',cyl(o,ez,3.18,110)),('上方套筒',cyl(o,ez,4.5,120)),('螺母侧手柄',cyl(o+120*ez,ez,22.,60.)),('下垫片',cyl(o-6*ez,-ez,3.5,40)),('下螺钉',cyl(o-6.5*ez,-ez,2.75,103)),('下批杆',cyl(o-9.5*ez,-ez,1.75,100)),('螺钉侧手柄',cyl(o-109.5*ez,-ez,22.,60.))]:
   h=sweepcheck(t,fixed,bf);tests[f'搭接{j+1}{tag}']=h
   if h:debug(j,tag,h)
 debug(cfg,len(tests),sum(bool(t) for t in tests.values()))
 write(LOG/(cfg+'电机板搭接.json'),tests)
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
