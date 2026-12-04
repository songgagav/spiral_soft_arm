import struct, sys, math
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from collections import defaultdict

def read_stl(path):
    with open(path,"rb") as f: data=f.read()
    n=struct.unpack("<I",data[80:84])[0]; tris=[]; off=84
    for i in range(n):
        v=struct.unpack("<12f",data[off:off+48])
        tris.append(((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11]))); off+=50
    return tris

P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL"
tris=read_stl(P)
verts=set()
for t in tris:
    for q in t: verts.add((round(q[0],4),round(q[1],4),round(q[2],4)))
print("triangles %d, unique verts %d" % (len(tris), len(verts)))

# ---- connected components by shared vertices (welded by exact coords) ----
idx={}
for v in verts: idx[v]=len(idx)
adj=defaultdict(set)
for t in tris:
    a,b,c=(idx[(round(q[0],4),round(q[1],4),round(q[2],4))] for q in t)
    adj[a].add(b); adj[b].add(c); adj[c].add(a)
    adj[a].add(c); adj[b].add(a); adj[c].add(b)
seen=set(); comps=[]
for v in idx:
    if v in seen: continue
    stack=[v]; seen.add(v); comp=[]
    while stack:
        u=stack.pop(); comp.append(u)
        for w in adj[u]:
            if w not in seen: seen.add(w); stack.append(w)
    comps.append(comp)
comps.sort(key=len, reverse=True)
print("connected components: %d" % len(comps))
for c in comps[:12]:
    vs=[list(idx.keys())[i] for i in c[:0]]
print("  sizes:", [len(c) for c in comps[:12]])
