import zipfile, sys, re
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/A1_仓库示例打印工程.3mf"
z=zipfile.ZipFile(P)
md=z.read("3D/3dmodel.model").decode("utf-8","replace")
comps=re.findall(r'objectid="(\d+)"[^>]*transform="([^"]+)"', md)
print("the components:", len(comps))
for oid,tr in comps:
    t=[float(v) for v in tr.split()]
    print("  object %3s  translate x=%9.3f y=%7.3f z=%7.3f" % (oid,t[9],t[10],t[11]))
