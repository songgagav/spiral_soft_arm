from transit import *
def run(cfg):
 P=final(cfg);C,W=combine(cfg)
 obs={**P,**C}
 bbox={k:box(y)for k,y in obs.items()}
 wirebox={k:np.r_[v['p'].min(0)-v['r'],v['p'].max(0)+v['r']]for k,v in W.items()}
 props=read(P0/(cfg+'下罩板卡持与释放.json'));out={}
 def check(shape,skip=None):
  b=box(shape);near={};hits={}
  for n,q in obs.items():
   if n==skip or not overlap(b,bbox[n],5.):continue
   g=shape.distance(q)
   if g<5.:near[n]=round(g,4)
   if g<.001:
    v=shape.intersect(q).Volume()
    if v>1.e-5:hits[n]=round(v,4)
  for n,q in W.items():
   if not overlap(b,wirebox[n],5.):continue
   g=shape.distance(CADwire(q['p']))-q['r']
   if g<5.:near[n]=round(g,4)
   if g<0:hits[n]=round(g,4)
  return dict(阻挡=hits,五毫米以内=near)
 for j in range(6):
  a=-60.+60.*j;key=f'fixed_cover_lower_panel_{j+1:02d}'
  tab=35. if cfg==CONFIGS[0]else 25.
  lip=137.8961524 if cfg==CONFIGS[0]else 147.8961524
  outer=box(zrot(P[key],-a))[4]
  for sign in [-1,1]:
   t=f'下罩板{j+1}侧{sign}';r=out[t]={}
   def test(n,shape,skip=False):
    z=check(zrot(shape,a),key if skip else None);r[n]=z
    if z['阻挡']:debug(cfg,t,n,z['阻挡'])
   h=props[t]['孔口'][0]
   test('原拟内侧捏舌',block(sign*tab+3.,h-3.5,-260.,1.,1.3,29.),True)
   test('外侧对位按入',cyl([sign*tab,outer+.05,-232.],ey,9.,100.))
   for offset in [18.,-16.]:
    x=(tab+offset)*sign
    for w,tag in [(14.,'指端'),(6.,'薄片')]:
     thick=14. if w==14. else 2.
     y=lip-thick-.05
     nm=tag+str(int(offset))
     test(nm+'从底部伸入',block(x-w/2,y,-273.,w,thick,42.))
     test(nm+'随板外退',block(x-w/2,y,-273.,w,thick+25.,42.),True)
     if tag=='指端':
      test(nm+'掌部',block(x-19.,y-20.,-325.,38.,thick+45.,52.),True)
   r['峰值退扣位移']=props[t]['敏感性'][1]['峰值行程']
   r['退出后必要行程']=max(x[0]for x in props[t]['敏感性'][1]['卸下反向行程']if x[1]>0)+.1
   write(P0/(cfg+'下罩板拆装手位.json'),out)
 debug(cfg,len(out),{k:sum(bool(y[k]['阻挡'])for y in out.values())for k,v in r.items()if isinstance(v,dict)})
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
