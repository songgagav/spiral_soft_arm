from armmesh58 import *
from printaudit import path_map
from land import tongue
def merge(cfg,i=1):
 import manifold3d as md
 f=R/'迭代_v57/制作/打印盘/03_机械臂模块'/cfg.split('_')[1]/'TPU_01.3mf'
 old=path_map(f)['柔性臂段 01']
 z=read(TMP/'armfit'/cfg/'index.json')[label(1)]['高度']
 turn=75
 b=old.bounds.mean(axis=0)
 s=zrot(tongue(z),turn).translate((b[0],b[1],0.))
 m=mesh(s,'锁销试孔')
 union=tm.boolean.union([old,m],engine='manifold')
 debug(cfg,z,old.bounds,union.is_volume,union.volume-old.volume,union.extents)
 assert union.is_volume and abs(union.volume-old.volume-6.0588)<.22
 q=cq.Shape.importBrep(str(TMP/'armfit'/cfg/(label(i)+'自由.brep')))
 x=standard(union)
 np.savez_compressed(TMP/'armfit'/cfg/f'{i}.npz',v=x.vertices,f=x.faces,vol=q.Volume(1.e-6))
if __name__=='__main__':
 for cfg in CONFIGS:merge(cfg)
