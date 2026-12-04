import struct, sys, math
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:5] == b"solid" and b"facet" in data[:2000]:
        # ascii
        verts=[]
        for line in data.decode("utf-8", "replace").splitlines():
            line=line.strip()
            if line.startswith("vertex"):
                p=line.split()
                verts.append((float(p[1]),float(p[2]),float(p[3])))
        return verts, "ascii"
    n = struct.unpack("<I", data[80:84])[0]
    verts=[]
    off=84
    for i in range(n):
        vals = struct.unpack("<12f", data[off:off+48])
        verts.append((vals[3],vals[4],vals[5]))
        verts.append((vals[6],vals[7],vals[8]))
        verts.append((vals[9],vals[10],vals[11]))
        off += 50
    return verts, "binary n=%d"%n

for p in [r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL",
          r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/双缆软体臂_原始模型.STL"]:
    v, kind = read_stl(p)
    xs=[q[0] for q in v]; ys=[q[1] for q in v]; zs=[q[2] for q in v]
    print("=== %s" % p.split("/")[-1])
    print("  %s, %d triangles, %d verts" % (kind, len(v)//3, len(v)))
    print("  x: %.3f .. %.3f (len %.3f)" % (min(xs),max(xs),max(xs)-min(xs)))
    print("  y: %.3f .. %.3f (len %.3f)" % (min(ys),max(ys),max(ys)-min(ys)))
    print("  z: %.3f .. %.3f (len %.3f)" % (min(zs),max(zs),max(zs)-min(zs)))
    # distinct x clusters -> the segments
    xs_sorted = sorted(set(round(x,2) for x in xs))
    clusters=[]
    cur=[xs_sorted[0]]
    for x in xs_sorted[1:]:
        if x-cur[-1] < 0.6: cur.append(x)
        else: clusters.append((cur[0],cur[-1])); cur=[x]
    clusters.append((cur[0],cur[-1]))
    print("  the x clusters: %d" % len(clusters))
    for c in clusters[:12]: print("     %.2f .. %.2f" % c)
