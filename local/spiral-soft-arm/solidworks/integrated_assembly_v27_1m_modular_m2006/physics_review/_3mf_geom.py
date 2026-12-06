import zipfile, sys, re
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/A1_仓库示例打印工程.3mf"
z=zipfile.ZipFile(P)
data=z.read("3D/Objects/object_1.model")
print("the size: %.1f MB" % (len(data)/1e6))
txt=data.decode("utf-8","replace")
# count the objects
ids=re.findall(r'<object id="(\d+)"', txt)
print("the objects in object_1.model:", len(ids), ids[:40])
# sample the vertices
vs=re.findall(r'<vertex x="([-\d.eE+]+)" y="([-\d.eE+]+)" z="([-\d.eE+]+)"', txt[:2000000])
print("the sampled vertices:", len(vs))
