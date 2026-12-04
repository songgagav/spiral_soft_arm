import zipfile, sys, re
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/A1_仓库示例打印工程.3mf"
z=zipfile.ZipFile(P)
txt=z.read("3D/Objects/object_1.model").decode("utf-8","replace")
# split by object
parts=re.split(r'(<object id="\d+"[^>]*>)', txt)
objs={}
for i in range(1,len(parts),2):
    head=parts[i]; body=parts[i+1]
    oid=int(re.search(r'id="(\d+)"',head).group(1))
    objs[oid]=body
print("the objects:", sorted(objs))
for oid in sorted(objs):
    body=objs[oid]
    vs=re.findall(r'<vertex x="([-\d.eE+]+)" y="([-\d.eE+]+)" z="([-\d.eE+]+)"', body)
    if not vs:
        print("  obj %2d: no vertices (len %d)" % (oid, len(body))); continue
    A=np.array([[float(a),float(b),float(c)] for a,b,c in vs])
    print("  obj %2d: %6d verts  x %9.3f..%9.3f  y %9.3f..%9.3f  z %9.3f..%9.3f"
          % (oid, len(A), A[:,0].min(),A[:,0].max(),A[:,1].min(),A[:,1].max(),A[:,2].min(),A[:,2].max()))
